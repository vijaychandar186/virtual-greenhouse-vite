import json
import secrets
import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash

from ..lib.db import fetch_one, fetch_all, execute, execute_lastrowid

bp = Blueprint('spa_api', __name__)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _auth_required():
    """Return a 401 JSON response tuple if not logged in, else None."""
    if not session.get('loggedin'):
        return jsonify({'error': 'Unauthorized'}), 401
    return None


def _parse_schema_fields(fields_json):
    fields = json.loads(fields_json or '[]')
    result = []
    for f in fields:
        if isinstance(f, str):
            result.append({'name': f, 'type': 'number', 'unit': ''})
        else:
            result.append({
                'name': f.get('name', ''),
                'type': f.get('type', 'number'),
                'unit': f.get('unit', ''),
            })
    return result


def _verify_password(stored_password: str, provided_password: str) -> bool:
    if stored_password.startswith('pbkdf2:') or stored_password.startswith('scrypt:'):
        return check_password_hash(stored_password, provided_password)
    return stored_password == provided_password


# ── AUTH ENDPOINTS ─────────────────────────────────────────────────────────────

@bp.route('/api/spa/login', methods=['POST'])
def spa_login():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'ok': False, 'error': 'Username and password are required.'}), 400

    try:
        account = fetch_one('SELECT * FROM users WHERE username = ?', (username,))
        if account and _verify_password(account['password'], password):
            session['loggedin'] = True
            session['userid'] = account['userid']
            session['username'] = account['username']
            return jsonify({'ok': True, 'user': {'userid': account['userid'], 'username': account['username']}})
        return jsonify({'ok': False, 'error': 'Incorrect username or password.'}), 401
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/logout', methods=['POST'])
def spa_logout():
    session.clear()
    return jsonify({'ok': True})


@bp.route('/api/spa/register', methods=['POST'])
def spa_register():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    email = data.get('email', '').strip()

    if not username or not password or not email:
        return jsonify({'ok': False, 'error': 'Username, password, and email are required.'}), 400

    if not re.match(r'[^@]+@[^@]+\.[^@]+', email):
        return jsonify({'ok': False, 'error': 'Invalid email address.'}), 400

    if not re.match(r'[A-Za-z0-9]+', username):
        return jsonify({'ok': False, 'error': 'Username must contain only characters and numbers.'}), 400

    try:
        account = fetch_one('SELECT * FROM users WHERE username = ?', (username,))
        if account:
            return jsonify({'ok': False, 'error': 'Account already exists.'}), 409

        hashed_password = generate_password_hash(password)
        api_key = secrets.token_hex(32)
        execute(
            'INSERT INTO users (username, password, email, api_key) VALUES (?, ?, ?, ?)',
            (username, hashed_password, email, api_key),
        )
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/session', methods=['GET'])
def spa_session():
    if session.get('loggedin'):
        return jsonify({'user': {'userid': session.get('userid'), 'username': session.get('username')}})
    return jsonify({'user': None}), 401


# ── DASHBOARD ENDPOINT ─────────────────────────────────────────────────────────

@bp.route('/api/spa/dashboard', methods=['GET'])
def spa_dashboard():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        greenhouses = fetch_all(
            'SELECT id, greenhouse_name FROM greenhouses WHERE userid = ? ORDER BY id',
            (userid,),
        ) if userid else []

        schemas_count_row = fetch_one(
            """
            SELECT COUNT(*) as cnt FROM sensor_schemas ss
            JOIN greenhouses g ON g.id = ss.greenhouse_id
            WHERE g.userid = ?
            """,
            (userid,),
        )
        schemas_count = schemas_count_row['cnt'] if schemas_count_row else 0

        total_readings_row = fetch_one(
            """
            SELECT COUNT(*) as cnt FROM sensor_readings_custom
            WHERE greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)
            """,
            (userid,),
        )
        total_readings = total_readings_row['cnt'] if total_readings_row else 0

        total_devices_row = fetch_one(
            """
            SELECT COUNT(*) as cnt FROM sensor_devices
            WHERE greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)
            """,
            (userid,),
        )
        total_devices = total_devices_row['cnt'] if total_devices_row else 0

        unacked_alerts = fetch_all(
            """
            SELECT a.id, a.field_name, a.value, a.triggered_at,
                   r.message, r.operator, r.threshold, g.greenhouse_name
            FROM notification_alerts a
            LEFT JOIN notification_rules r ON r.id = a.rule_id
            LEFT JOIN greenhouses g ON g.id = a.greenhouse_id
            WHERE a.acknowledged = 0
              AND (a.greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)
                   OR a.greenhouse_id IS NULL)
            ORDER BY a.triggered_at DESC
            LIMIT 10
            """,
            (userid,),
        )

        # Latest reading per greenhouse
        for gh in greenhouses:
            latest = fetch_one(
                """
                SELECT r.data_json, r.recorded_at, r.device_id, s.name as schema_name
                FROM sensor_readings_custom r
                LEFT JOIN sensor_schemas s ON s.id = r.schema_id
                WHERE r.greenhouse_id = ?
                ORDER BY r.recorded_at DESC, r.id DESC
                LIMIT 1
                """,
                (gh['id'],),
            )
            if latest and latest.get('data_json'):
                latest['data'] = json.loads(latest.pop('data_json'))
            elif latest:
                latest.pop('data_json', None)
            gh['latest'] = latest

        return jsonify({
            'greenhouses_count': len(greenhouses),
            'schemas_count': schemas_count,
            'total_readings': total_readings,
            'total_devices': total_devices,
            'needs_greenhouse': len(greenhouses) == 0,
            'unacked_alerts': unacked_alerts,
            'greenhouses': greenhouses,
        })
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


# ── GREENHOUSES ENDPOINTS ──────────────────────────────────────────────────────

@bp.route('/api/spa/greenhouses', methods=['GET'])
def spa_greenhouses_list():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        rows = fetch_all(
            'SELECT id AS greenhouse_id, greenhouse_name, location, description FROM greenhouses WHERE userid = ? ORDER BY id',
            (userid,),
        ) if userid else []

        for gh in rows:
            sensor_cnt = fetch_one(
                'SELECT COUNT(*) as cnt FROM sensor_schemas WHERE greenhouse_id = ?',
                (gh['greenhouse_id'],),
            )
            gh['sensor_count'] = sensor_cnt['cnt'] if sensor_cnt else 0

            reading_cnt = fetch_one(
                'SELECT COUNT(*) as cnt FROM sensor_readings_custom WHERE greenhouse_id = ?',
                (gh['greenhouse_id'],),
            )
            gh['reading_count'] = reading_cnt['cnt'] if reading_cnt else 0

            latest = fetch_one(
                """
                SELECT r.data_json, r.recorded_at, r.device_id, s.name as schema_name
                FROM sensor_readings_custom r
                LEFT JOIN sensor_schemas s ON s.id = r.schema_id
                WHERE r.greenhouse_id = ?
                ORDER BY r.recorded_at DESC, r.id DESC
                LIMIT 1
                """,
                (gh['greenhouse_id'],),
            )
            if latest and latest.get('data_json'):
                latest['data'] = json.loads(latest.pop('data_json'))
            elif latest:
                latest.pop('data_json', None)
            gh['latest'] = latest

            devices = fetch_all(
                'SELECT device_id FROM sensor_devices WHERE greenhouse_id = ? ORDER BY last_seen_at DESC',
                (gh['greenhouse_id'],),
            )
            gh['devices'] = [d['device_id'] for d in devices]

        return jsonify(rows)
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


@bp.route('/api/spa/greenhouses/<int:gh_id>', methods=['GET'])
def spa_greenhouse_detail(gh_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        gh = fetch_one(
            'SELECT id AS greenhouse_id, greenhouse_name, location, description FROM greenhouses WHERE id = ? AND userid = ?',
            (gh_id, userid),
        )
        if not gh:
            return jsonify({'error': 'Greenhouse not found.'}), 404

        sensors_raw = fetch_all(
            'SELECT id, name, description, fields_json, created_at FROM sensor_schemas WHERE greenhouse_id = ? ORDER BY name',
            (gh_id,),
        )
        sensors = []
        for s in sensors_raw:
            fields = _parse_schema_fields(s.get('fields_json', '[]'))
            sensors.append({
                'schema_id': s['id'],
                'schema_name': s['name'],
                'description': s.get('description', ''),
                'fields': fields,
                'field_count': len(fields),
            })

        devices = fetch_all(
            'SELECT id, device_id, label, location, last_seen_at, notes FROM sensor_devices WHERE greenhouse_id = ? ORDER BY last_seen_at DESC',
            (gh_id,),
        )

        readings = fetch_all(
            """
            SELECT r.id, r.recorded_at, r.device_id, r.data_json, s.name as schema_name
            FROM sensor_readings_custom r
            LEFT JOIN sensor_schemas s ON s.id = r.schema_id
            WHERE r.greenhouse_id = ?
            ORDER BY r.recorded_at DESC, r.id DESC
            LIMIT 20
            """,
            (gh_id,),
        )
        for r in readings:
            r['data'] = json.loads(r.pop('data_json') or '{}')

        rules = fetch_all(
            """
            SELECT nr.id, nr.field_name, nr.operator, nr.threshold, nr.message, nr.enabled,
                   nr.greenhouse_id, nr.schema_id, s.name as schema_name
            FROM notification_rules nr
            LEFT JOIN sensor_schemas s ON s.id = nr.schema_id
            WHERE nr.greenhouse_id = ?
            ORDER BY nr.id DESC
            """,
            (gh_id,),
        )

        return jsonify({
            'gh': gh,
            'sensors': sensors,
            'devices': devices,
            'recent_readings': readings,
            'rules': rules,
        })
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


@bp.route('/api/spa/greenhouses', methods=['POST'])
def spa_create_greenhouse():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')
    data = request.get_json(silent=True) or {}
    greenhouse_name = data.get('greenhouse_name', '').strip()
    location = data.get('location', '').strip()
    description = data.get('description', '').strip()

    if not greenhouse_name or not location:
        return jsonify({'ok': False, 'error': 'Name and location are required.'}), 400

    try:
        new_id = execute_lastrowid(
            """
            INSERT INTO greenhouses
                (location, greenhouse_name, description, sensors, length, width, userid)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (location, greenhouse_name, description, 'custom', '', '', userid),
        )
        return jsonify({'ok': True, 'greenhouse_id': new_id})
    except Exception:
        return jsonify({'ok': False, 'error': 'Failed to create greenhouse.'}), 500


@bp.route('/api/spa/greenhouses/<int:gh_id>', methods=['PUT'])
def spa_update_greenhouse(gh_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')
    data = request.get_json(silent=True) or {}
    greenhouse_name = data.get('greenhouse_name', '').strip()
    location = data.get('location', '').strip()
    description = data.get('description', '').strip()

    if not greenhouse_name or not location:
        return jsonify({'ok': False, 'error': 'Name and location are required.'}), 400

    try:
        gh = fetch_one(
            'SELECT id FROM greenhouses WHERE id = ? AND userid = ?',
            (gh_id, userid),
        )
        if not gh:
            return jsonify({'ok': False, 'error': 'Greenhouse not found.'}), 404

        execute(
            """
            UPDATE greenhouses
            SET greenhouse_name = ?, location = ?, description = ?
            WHERE id = ? AND userid = ?
            """,
            (greenhouse_name, location, description, gh_id, userid),
        )
        return jsonify({'ok': True, 'greenhouse_id': gh_id})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/greenhouses/<int:gh_id>', methods=['DELETE'])
def spa_delete_greenhouse(gh_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        gh = fetch_one(
            'SELECT id FROM greenhouses WHERE id = ? AND userid = ?',
            (gh_id, userid),
        )
        if not gh:
            return jsonify({'ok': False, 'error': 'Greenhouse not found.'}), 404

        execute(
            'DELETE FROM notification_rules WHERE greenhouse_id = ? AND greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)',
            (gh_id, userid),
        )
        execute(
            'DELETE FROM sensor_devices WHERE greenhouse_id = ? AND greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)',
            (gh_id, userid),
        )
        execute(
            'DELETE FROM sensor_readings_custom WHERE greenhouse_id = ? AND greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)',
            (gh_id, userid),
        )
        execute(
            'DELETE FROM sensor_schemas WHERE greenhouse_id = ? AND greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)',
            (gh_id, userid),
        )
        execute('DELETE FROM greenhouses WHERE id = ? AND userid = ?', (gh_id, userid))
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/greenhouses/<int:gh_id>/sensors', methods=['POST'])
def spa_create_greenhouse_sensor(gh_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')
    data = request.get_json(silent=True) or {}
    name = (data.get('schema_name') or data.get('name', '')).strip()
    description = data.get('description', '').strip()
    fields_raw = data.get('fields', data.get('fields_json', '[]'))

    if not name:
        return jsonify({'ok': False, 'error': 'Sensor name is required.'}), 400

    try:
        gh = fetch_one('SELECT id FROM greenhouses WHERE id = ? AND userid = ?', (gh_id, userid))
        if not gh:
            return jsonify({'ok': False, 'error': 'Greenhouse not found.'}), 404

        if isinstance(fields_raw, str):
            try:
                fields = json.loads(fields_raw)
            except Exception:
                fields = []
        else:
            fields = fields_raw

        created_at = datetime.now(timezone.utc).isoformat()
        existing = fetch_one(
            'SELECT id FROM sensor_schemas WHERE greenhouse_id = ? AND name = ?',
            (gh_id, name),
        )
        if existing:
            execute(
                'UPDATE sensor_schemas SET description = ?, fields_json = ? WHERE id = ?',
                (description, json.dumps(fields), existing['id']),
            )
            return jsonify({'ok': True, 'schema_id': existing['id']})
        else:
            new_id = execute_lastrowid(
                'INSERT INTO sensor_schemas (greenhouse_id, name, description, fields_json, created_at) VALUES (?, ?, ?, ?, ?)',
                (gh_id, name, description, json.dumps(fields), created_at),
            )
            return jsonify({'ok': True, 'schema_id': new_id})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/greenhouses/<int:gh_id>/sensors/<int:schema_id>', methods=['DELETE'])
def spa_delete_greenhouse_sensor(gh_id, schema_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        gh = fetch_one('SELECT id FROM greenhouses WHERE id = ? AND userid = ?', (gh_id, userid))
        if not gh:
            return jsonify({'ok': False, 'error': 'Greenhouse not found.'}), 404

        execute('DELETE FROM sensor_schemas WHERE id = ? AND greenhouse_id = ?', (schema_id, gh_id))
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


# ── CHARTS ENDPOINTS ───────────────────────────────────────────────────────────

@bp.route('/api/spa/overview', methods=['GET'])
def spa_overview():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        charts = fetch_all(
            """
            SELECT c.id AS chart_id, c.chart_name, c.chart_type, c.field_name AS field, c.color,
                   c.greenhouse_id, c.schema_id, s.name as schema_name,
                   g.greenhouse_name
            FROM dashboard_charts c
            LEFT JOIN sensor_schemas s ON s.id = c.schema_id
            LEFT JOIN greenhouses g ON g.id = c.greenhouse_id
            WHERE c.userid = ?
            ORDER BY c.position, c.id
            """,
            (userid,),
        ) if userid else []

        schemas_raw = fetch_all(
            """
            SELECT ss.id, ss.name, ss.fields_json
            FROM sensor_schemas ss
            JOIN greenhouses g ON g.id = ss.greenhouse_id
            WHERE g.userid = ?
            ORDER BY g.greenhouse_name, ss.name
            """,
            (userid,),
        ) if userid else []
        schemas = []
        for s in schemas_raw:
            schemas.append({
                'schema_id': s['id'],
                'schema_name': s['name'],
                'fields': _parse_schema_fields(s.get('fields_json', '[]')),
            })

        greenhouses = fetch_all(
            'SELECT id AS greenhouse_id, greenhouse_name FROM greenhouses WHERE userid = ? ORDER BY id',
            (userid,),
        ) if userid else []

        return jsonify({'charts': charts, 'schemas': schemas, 'greenhouses': greenhouses})
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


@bp.route('/api/spa/charts', methods=['POST'])
def spa_create_chart():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')
    data = request.get_json(silent=True) or {}
    schema_id = data.get('schema_id') or None
    field_name = data.get('field', '').strip()
    greenhouse_id = data.get('greenhouse_id') or None
    chart_type = data.get('chart_type', 'line')
    chart_name = data.get('chart_name', '').strip()
    color = data.get('color', '#22c55e')

    if not field_name:
        return jsonify({'ok': False, 'error': 'Field name is required.'}), 400

    if not chart_name:
        chart_name = field_name.replace('_', ' ').title()

    try:
        created_at = datetime.now(timezone.utc).isoformat()
        new_id = execute_lastrowid(
            """
            INSERT INTO dashboard_charts
                (userid, greenhouse_id, chart_name, chart_type, schema_id, field_name, color, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (userid, greenhouse_id, chart_name, chart_type, schema_id, field_name, color, created_at),
        )
        chart = fetch_one(
            """
            SELECT c.id AS chart_id, c.chart_name, c.chart_type, c.field_name AS field, c.color,
                   c.greenhouse_id, c.schema_id, s.name as schema_name, g.greenhouse_name
            FROM dashboard_charts c
            LEFT JOIN sensor_schemas s ON s.id = c.schema_id
            LEFT JOIN greenhouses g ON g.id = c.greenhouse_id
            WHERE c.id = ?
            """,
            (new_id,),
        )
        return jsonify(chart)
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/charts/<int:chart_id>', methods=['PUT'])
def spa_update_chart(chart_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')
    data = request.get_json(silent=True) or {}
    schema_id = data.get('schema_id') or None
    field_name = data.get('field', '').strip()
    greenhouse_id = data.get('greenhouse_id') or None
    chart_type = data.get('chart_type', 'line')
    chart_name = data.get('chart_name', '').strip()
    color = data.get('color', '#22c55e')

    if not field_name:
        return jsonify({'ok': False, 'error': 'Field name is required.'}), 400

    if not chart_name:
        chart_name = field_name.replace('_', ' ').title()

    try:
        execute(
            """
            UPDATE dashboard_charts
            SET chart_name = ?, chart_type = ?, schema_id = ?, field_name = ?, greenhouse_id = ?, color = ?
            WHERE id = ? AND userid = ?
            """,
            (chart_name, chart_type, schema_id, field_name, greenhouse_id, color, chart_id, userid),
        )
        chart = fetch_one(
            """
            SELECT c.id AS chart_id, c.chart_name, c.chart_type, c.field_name AS field, c.color,
                   c.greenhouse_id, c.schema_id, s.name as schema_name, g.greenhouse_name
            FROM dashboard_charts c
            LEFT JOIN sensor_schemas s ON s.id = c.schema_id
            LEFT JOIN greenhouses g ON g.id = c.greenhouse_id
            WHERE c.id = ? AND c.userid = ?
            """,
            (chart_id, userid),
        )
        return jsonify(chart)
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/charts/<int:chart_id>', methods=['DELETE'])
def spa_delete_chart(chart_id):
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        execute(
            'DELETE FROM dashboard_charts WHERE id = ? AND userid = ?',
            (chart_id, userid),
        )
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


# ── NOTIFICATIONS ENDPOINTS ────────────────────────────────────────────────────

@bp.route('/api/spa/notifications', methods=['GET'])
def spa_notifications():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        rules = fetch_all(
            """
            SELECT nr.id AS rule_id, nr.field_name AS field, nr.operator AS condition,
                   nr.threshold, nr.message, nr.enabled,
                   nr.created_at, nr.greenhouse_id, nr.schema_id,
                   g.greenhouse_name, s.name as schema_name
            FROM notification_rules nr
            LEFT JOIN greenhouses g ON g.id = nr.greenhouse_id
            LEFT JOIN sensor_schemas s ON s.id = nr.schema_id
            WHERE nr.greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)
               OR nr.greenhouse_id IS NULL
            ORDER BY nr.id DESC
            """,
            (userid,),
        )

        greenhouses = fetch_all(
            'SELECT id AS greenhouse_id, greenhouse_name FROM greenhouses WHERE userid = ? ORDER BY id',
            (userid,),
        ) if userid else []

        schemas_raw = fetch_all(
            """
            SELECT ss.id, ss.name, ss.fields_json
            FROM sensor_schemas ss
            JOIN greenhouses g ON g.id = ss.greenhouse_id
            WHERE g.userid = ?
            ORDER BY g.greenhouse_name, ss.name
            """,
            (userid,),
        ) if userid else []
        schemas = []
        for s in schemas_raw:
            schemas.append({
                'schema_id': s['id'],
                'schema_name': s['name'],
                'fields': _parse_schema_fields(s.get('fields_json', '[]')),
            })

        recent_alerts = fetch_all(
            """
            SELECT a.id AS alert_id, a.field_name AS field, a.value, a.triggered_at, a.acknowledged,
                   r.message, r.operator AS condition, r.threshold,
                   g.greenhouse_name
            FROM notification_alerts a
            LEFT JOIN notification_rules r ON r.id = a.rule_id
            LEFT JOIN greenhouses g ON g.id = a.greenhouse_id
            WHERE a.greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?)
               OR a.greenhouse_id IS NULL
            ORDER BY a.triggered_at DESC
            LIMIT 30
            """,
            (userid,),
        )

        return jsonify({
            'rules': rules,
            'recent_alerts': recent_alerts,
            'greenhouses': greenhouses,
            'schemas': schemas,
        })
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


@bp.route('/api/spa/notifications/rules', methods=['POST'])
def spa_create_notification_rule():
    err = _auth_required()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    greenhouse_id = data.get('greenhouse_id') or None
    schema_id = data.get('schema_id') or None
    field_name = data.get('field', '').strip()
    operator = data.get('condition', '>').strip()
    threshold_raw = data.get('threshold', 0)
    message = data.get('message', '').strip()

    if not field_name:
        return jsonify({'ok': False, 'error': 'Field name is required.'}), 400

    try:
        threshold = float(threshold_raw)
    except (TypeError, ValueError):
        return jsonify({'ok': False, 'error': 'Threshold must be a number.'}), 400

    try:
        created_at = datetime.now(timezone.utc).isoformat()
        new_id = execute_lastrowid(
            """
            INSERT INTO notification_rules
                (greenhouse_id, schema_id, field_name, operator, threshold, message, enabled, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (greenhouse_id, schema_id, field_name, operator, threshold, message, created_at),
        )
        rule = fetch_one(
            """
            SELECT nr.id AS rule_id, nr.field_name AS field, nr.operator AS condition,
                   nr.threshold, nr.message, nr.enabled, nr.greenhouse_id, nr.schema_id,
                   g.greenhouse_name, s.name as schema_name
            FROM notification_rules nr
            LEFT JOIN greenhouses g ON g.id = nr.greenhouse_id
            LEFT JOIN sensor_schemas s ON s.id = nr.schema_id
            WHERE nr.id = ?
            """,
            (new_id,),
        )
        return jsonify(rule)
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/notifications/rules/<int:rule_id>', methods=['PUT'])
def spa_update_notification_rule(rule_id):
    err = _auth_required()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    greenhouse_id = data.get('greenhouse_id') or None
    schema_id = data.get('schema_id') or None
    field_name = data.get('field', '').strip()
    operator = data.get('condition', '>').strip()
    threshold_raw = data.get('threshold', 0)
    message = data.get('message', '').strip()
    enabled = data.get('enabled')

    if not field_name:
        return jsonify({'ok': False, 'error': 'Field name is required.'}), 400

    try:
        threshold = float(threshold_raw)
    except (TypeError, ValueError):
        return jsonify({'ok': False, 'error': 'Threshold must be a number.'}), 400

    try:
        rule = fetch_one('SELECT id, enabled FROM notification_rules WHERE id = ?', (rule_id,))
        if not rule:
            return jsonify({'ok': False, 'error': 'Rule not found.'}), 404

        new_enabled = rule['enabled'] if enabled is None else (1 if enabled else 0)
        execute(
            """
            UPDATE notification_rules
            SET greenhouse_id = ?, schema_id = ?, field_name = ?, operator = ?, threshold = ?, message = ?, enabled = ?
            WHERE id = ?
            """,
            (greenhouse_id, schema_id, field_name, operator, threshold, message, new_enabled, rule_id),
        )
        updated = fetch_one(
            """
            SELECT nr.id AS rule_id, nr.field_name AS field, nr.operator AS condition,
                   nr.threshold, nr.message, nr.enabled, nr.greenhouse_id, nr.schema_id,
                   g.greenhouse_name, s.name as schema_name
            FROM notification_rules nr
            LEFT JOIN greenhouses g ON g.id = nr.greenhouse_id
            LEFT JOIN sensor_schemas s ON s.id = nr.schema_id
            WHERE nr.id = ?
            """,
            (rule_id,),
        )
        return jsonify(updated)
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/notifications/rules/<int:rule_id>/toggle', methods=['POST'])
def spa_toggle_notification_rule(rule_id):
    err = _auth_required()
    if err:
        return err

    try:
        rule = fetch_one('SELECT id, enabled FROM notification_rules WHERE id = ?', (rule_id,))
        if not rule:
            return jsonify({'ok': False, 'error': 'Rule not found.'}), 404

        new_state = 0 if rule['enabled'] else 1
        execute(
            'UPDATE notification_rules SET enabled = ? WHERE id = ?',
            (new_state, rule_id),
        )
        return jsonify({'ok': True, 'enabled': bool(new_state)})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/notifications/rules/<int:rule_id>', methods=['DELETE'])
def spa_delete_notification_rule(rule_id):
    err = _auth_required()
    if err:
        return err

    try:
        execute('DELETE FROM notification_rules WHERE id = ?', (rule_id,))
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/notifications/alerts/<int:alert_id>/ack', methods=['POST'])
def spa_ack_alert(alert_id):
    err = _auth_required()
    if err:
        return err

    try:
        execute('UPDATE notification_alerts SET acknowledged = 1 WHERE id = ?', (alert_id,))
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


# ── SCHEMAS ENDPOINTS (global) ─────────────────────────────────────────────────

@bp.route('/api/spa/schemas', methods=['GET'])
def spa_schemas_list():
    err = _auth_required()
    if err:
        return err

    try:
        schema_list = fetch_all(
            'SELECT id AS schema_id, name AS schema_name, description, fields_json, created_at FROM sensor_schemas WHERE greenhouse_id IS NULL ORDER BY name'
        )
        for s in schema_list:
            fields = _parse_schema_fields(s.get('fields_json', '[]'))
            s['fields'] = fields
            s['field_count'] = len(fields)
            s.pop('fields_json', None)

        return jsonify(schema_list)
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


@bp.route('/api/spa/schemas', methods=['POST'])
def spa_create_schema():
    err = _auth_required()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    name = (data.get('schema_name') or data.get('name', '')).strip()
    description = data.get('description', '').strip()
    fields_raw = data.get('fields', data.get('fields_json', '[]'))

    if not name:
        return jsonify({'ok': False, 'error': 'Schema name is required.'}), 400

    if isinstance(fields_raw, str):
        try:
            fields = json.loads(fields_raw)
        except Exception:
            fields = []
    else:
        fields = fields_raw

    try:
        created_at = datetime.now(timezone.utc).isoformat()
        existing = fetch_one(
            'SELECT id FROM sensor_schemas WHERE name = ? AND greenhouse_id IS NULL',
            (name,),
        )
        if existing:
            execute(
                'UPDATE sensor_schemas SET description = ?, fields_json = ? WHERE id = ?',
                (description, json.dumps(fields), existing['id']),
            )
            return jsonify({'ok': True, 'schema_id': existing['id']})
        else:
            new_id = execute_lastrowid(
                'INSERT INTO sensor_schemas (greenhouse_id, name, description, fields_json, created_at) VALUES (NULL, ?, ?, ?, ?)',
                (name, description, json.dumps(fields), created_at),
            )
            return jsonify({'ok': True, 'schema_id': new_id})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/schemas/<int:schema_id>', methods=['PUT'])
def spa_update_schema(schema_id):
    err = _auth_required()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    name = (data.get('schema_name') or data.get('name', '')).strip()
    description = data.get('description', '').strip()
    fields_raw = data.get('fields', data.get('fields_json', '[]'))

    if not name:
        return jsonify({'ok': False, 'error': 'Schema name is required.'}), 400

    if isinstance(fields_raw, str):
        try:
            fields = json.loads(fields_raw)
        except Exception:
            fields = []
    else:
        fields = fields_raw

    try:
        execute(
            'UPDATE sensor_schemas SET name = ?, description = ?, fields_json = ? WHERE id = ?',
            (name, description, json.dumps(fields), schema_id),
        )
        return jsonify({'ok': True, 'schema_id': schema_id})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


@bp.route('/api/spa/schemas/<int:schema_id>', methods=['DELETE'])
def spa_delete_schema(schema_id):
    err = _auth_required()
    if err:
        return err

    try:
        execute('DELETE FROM sensor_schemas WHERE id = ?', (schema_id,))
        return jsonify({'ok': True})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500


# ── SETTINGS ENDPOINTS ─────────────────────────────────────────────────────────

@bp.route('/api/spa/settings', methods=['GET'])
def spa_settings():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        user = fetch_one(
            'SELECT userid, username, email, api_key FROM users WHERE userid = ?',
            (userid,),
        )
        if not user:
            return jsonify({'error': 'User not found.'}), 404

        return jsonify({
            'userid': user['userid'],
            'username': user['username'],
            'email': user['email'],
            'api_key': user['api_key'],
        })
    except Exception:
        return jsonify({'error': 'Database error.'}), 500


# ── FRONTEND-FRIENDLY URL ALIASES ──────────────────────────────────────────────
# The frontend uses /api/spa/rules/* — wire to the notification rule handlers.

@bp.route('/api/spa/rules', methods=['POST'])
def spa_rules_create_alias():
    return spa_create_notification_rule()


@bp.route('/api/spa/rules/<int:rule_id>', methods=['PUT'])
def spa_rules_update_alias(rule_id):
    return spa_update_notification_rule(rule_id)


@bp.route('/api/spa/rules/<int:rule_id>', methods=['DELETE'])
def spa_rules_delete_alias(rule_id):
    return spa_delete_notification_rule(rule_id)


@bp.route('/api/spa/alerts/<int:alert_id>/ack', methods=['POST'])
def spa_alerts_ack_alias(alert_id):
    return spa_ack_alert(alert_id)


@bp.route('/api/spa/rotate-key', methods=['POST'])
def spa_rotate_api_key():
    err = _auth_required()
    if err:
        return err

    userid = session.get('userid')

    try:
        new_key = secrets.token_hex(32)
        execute('UPDATE users SET api_key = ? WHERE userid = ?', (new_key, userid))
        return jsonify({'ok': True, 'api_key': new_key})
    except Exception:
        return jsonify({'ok': False, 'error': 'Database error.'}), 500

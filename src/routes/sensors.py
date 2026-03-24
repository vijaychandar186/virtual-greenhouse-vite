import json
from flask import Blueprint, jsonify, request, session
from ..lib.db import fetch_all
from ..lib.auth_utils import login_required

bp = Blueprint('sensors', __name__)


@bp.route('/sensor_status/data')
@login_required
def sensor_status_data():
    """JSON endpoint consumed by the Vue DataPage via the Vite proxy."""
    userid = session.get('userid')
    greenhouse_id = request.args.get('greenhouse_id', type=int)

    conditions = []
    params: list = []
    if greenhouse_id:
        conditions.append("r.greenhouse_id = ?")
        params.append(greenhouse_id)
    else:
        conditions.append(
            "(r.greenhouse_id IN (SELECT id FROM greenhouses WHERE userid = ?) OR r.userid = ?)"
        )
        params.extend([userid, userid])

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    try:
        rows = fetch_all(
            f"""
            SELECT r.id, r.recorded_at, r.source, r.device_id, r.data_json,
                   g.greenhouse_name, s.name as schema_name
            FROM sensor_readings_custom r
            LEFT JOIN greenhouses g ON g.id = r.greenhouse_id
            LEFT JOIN sensor_schemas s ON s.id = r.schema_id
            {where}
            ORDER BY r.recorded_at DESC, r.id DESC
            LIMIT 100
            """,
            tuple(params),
        )
        for row in rows:
            row["data"] = json.loads(row.pop("data_json") or "{}")
        return jsonify(rows)
    except Exception:
        return jsonify([]), 500

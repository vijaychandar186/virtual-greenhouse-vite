import os
from flask import Flask, send_from_directory, jsonify
from .lib.config import Config
from .lib.db import init_sqlite
from .routes import sensors_bp, api_bp, spa_api_bp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIST = os.path.join(BASE_DIR, "..", "frontend", "dist")

app = Flask(__name__)

app.secret_key = Config.SECRET_KEY

init_sqlite()

app.register_blueprint(sensors_bp)
app.register_blueprint(api_bp)
app.register_blueprint(spa_api_bp)


# ── SPA production serving ─────────────────────────────────────────────────────

@app.route('/assets/<path:filename>')
def vite_assets(filename: str):
    """Serve Vite-built JS/CSS assets."""
    return send_from_directory(os.path.join(FRONTEND_DIST, "assets"), filename)


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def spa_catch_all(path: str):
    """Fallback: serve the Vue SPA index.html for any unmatched route.

    Dev:  run `cd frontend && pnpm dev` — Vite dev server at :5173 proxies
          /api/* and /sensor_status/* to Flask at :5000.
    Prod: run `cd frontend && pnpm build` first so frontend/dist/ exists.
    """
    if path.startswith(('api/', 'static/', 'sensor_status/')):
        return jsonify({'error': 'Not found'}), 404
    if app.debug:
        return jsonify({
            'message': 'Flask API server (dev mode).',
            'hint': 'Browse the app at the Vite dev server: http://localhost:5173',
        }), 200
    index_file = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(index_file):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return jsonify({
        'message': 'Vue SPA not built yet.',
        'hint': 'Run: cd frontend && pnpm build',
    }), 200


if __name__ == '__main__':
    app.run(debug=True)

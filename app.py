import os
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, request, jsonify

DB_PATH = os.path.join(os.path.dirname(__file__), 'license.db')

app = Flask(__name__)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS keys (
            key TEXT PRIMARY KEY,
            email TEXT NOT NULL,
            hwid TEXT,
            is_trial INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT,
            is_active INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def generate_key():
    import uuid
    return str(uuid.uuid4())


@app.before_request
def ensure_db():
    init_db()


def get_key_row(license_key):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM keys WHERE key = ?", (license_key,)).fetchone()
    conn.close()
    return row


@app.route('/trial', methods=['POST'])
def create_trial():
    data = request.get_json(force=True)
    email = (data.get('email') or '').strip().lower()
    if not email:
        return jsonify({'error': 'email required'}), 400

    conn = sqlite3.connect(DB_PATH)
    existing = conn.execute("SELECT key FROM keys WHERE email = ? AND is_trial = 1", (email,)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'триал уже выдан'}), 400

    license_key = generate_key()
    now = datetime.utcnow()
    expires_at = now + timedelta(days=3)
    conn.execute(
        "INSERT INTO keys(key, email, hwid, is_trial, created_at, expires_at, is_active) VALUES(?,?,?,?,?,?,?)",
        (license_key, email, '', 1, now.isoformat(), expires_at.isoformat(), 1)
    )
    conn.commit()
    conn.close()
    return jsonify({'key': license_key, 'expires_at': expires_at.isoformat()})


@app.route('/validate_key', methods=['POST'])
def validate_key():
    data = request.get_json(force=True)
    license_key = (data.get('key') or '').strip()
    hwid = (data.get('hwid') or '').strip()
    if not license_key or not hwid:
        return jsonify({'error': 'key and hwid required'}), 400

    row = get_key_row(license_key)
    if not row:
        return jsonify({'valid': False, 'error': 'ключ не найден'}), 404

    if not row['is_active']:
        return jsonify({'valid': False, 'error': 'лицензия деактивирована'}), 403

    expires_at = row['expires_at']
    if expires_at and datetime.fromisoformat(expires_at) < datetime.utcnow():
        return jsonify({'valid': False, 'error': 'срок действия истёк'}), 403

    stored_hwid = row['hwid'] or ''
    if stored_hwid and stored_hwid != hwid:
        return jsonify({'valid': False, 'error': 'лицензия привязана к другому устройству'}), 403

    if not stored_hwid:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("UPDATE keys SET hwid = ? WHERE key = ?", (hwid, license_key))
        conn.commit()
        conn.close()

    return jsonify({
        'valid': True,
        'is_trial': bool(row['is_trial']),
        'expires_at': expires_at
    })

@app.route('/generate_key', methods=['POST'])
def generate_paid_key():
    admin_token = os.getenv('ADMIN_TOKEN') or ''
    auth = request.headers.get('Authorization', '')
    if not admin_token or auth != f'Bearer {admin_token}':
        return jsonify({'error': 'unauthorized'}), 401

    data = request.get_json(force=True)
    email = (data.get('email') or '').strip().lower()
    expires_at = data.get('expires_at')

    if not email:
        return jsonify({'error': 'email required'}), 400

    license_key = generate_key()
    now = datetime.utcnow()
    expires_val = expires_at if expires_at else None

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO keys(key, email, hwid, is_trial, created_at, expires_at, is_active) VALUES(?,?,?,?,?,?,?)",
        (license_key, email, '', 0, now.isoformat(), expires_val, 1)
    )
    conn.commit()
    conn.close()

    return jsonify({'key': license_key})
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 8000)), debug=True)


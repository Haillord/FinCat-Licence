import os
import sqlite3
import hmac
import hashlib
import base64
import json
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from pathlib import Path

# Явно загружаем .env из папки, где лежит скрипт
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

app = Flask(__name__)

# Конфигурация из переменных окружения (после загрузки .env)
LICENSE_SECRET = os.getenv('LICENSE_SECRET')
if not LICENSE_SECRET:
    raise RuntimeError("LICENSE_SECRET must be set in .env or environment")

ADMIN_TOKEN = os.getenv('ADMIN_TOKEN')
if not ADMIN_TOKEN:
    raise RuntimeError("ADMIN_TOKEN must be set in .env or environment")

DB_PATH = os.getenv('DB_PATH', 'license.db')

# Rate limiting
limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS keys (
            key TEXT PRIMARY KEY,
            email TEXT NOT NULL,
            hwid TEXT,
            is_trial INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT,
            is_active INTEGER NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def sign_license(data: dict) -> str:
    token = base64.urlsafe_b64encode(json.dumps(data, separators=(',', ':')).encode()).decode().rstrip('=')
    sig = hmac.new(LICENSE_SECRET.encode(), token.encode(), hashlib.sha256).hexdigest()[:16]
    return f"{token}.{sig}"

def verify_admin_auth(request):
    auth = request.headers.get('Authorization', '')
    return auth == f'Bearer {ADMIN_TOKEN}'

@app.before_request
def before_request():
    init_db()

@app.route('/trial', methods=['POST'])
@limiter.limit("1 per day")
def create_trial():
    data = request.get_json(force=True)
    email = (data.get('email') or '').strip().lower()
    if not email or '@' not in email:
        return jsonify({'error': 'Valid email required'}), 400

    conn = sqlite3.connect(DB_PATH)
    existing = conn.execute("SELECT key FROM keys WHERE email = ? AND is_trial = 1", (email,)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'Trial already issued for this email'}), 400

    expires_at = (datetime.utcnow() + timedelta(days=3)).isoformat()
    payload = {"hwid": "", "expires_at": expires_at, "is_trial": True}
    license_key = sign_license(payload)

    conn.execute(
        "INSERT INTO keys(key, email, hwid, is_trial, created_at, expires_at, is_active) VALUES(?,?,?,?,?,?,?)",
        (license_key, email, '', 1, datetime.utcnow().isoformat(), expires_at, 1)
    )
    conn.commit()
    conn.close()
    return jsonify({'key': license_key, 'expires_at': expires_at})

@app.route('/generate_key', methods=['POST'])
@limiter.limit("10 per hour")
def generate_paid_key():
    if not verify_admin_auth(request):
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json(force=True)
    email = (data.get('email') or '').strip().lower()
    expires_at = data.get('expires_at')
    hwid = data.get('hwid', '').strip()

    if not email:
        return jsonify({'error': 'Email required'}), 400

    payload = {"hwid": hwid, "expires_at": expires_at, "is_trial": False}
    license_key = sign_license(payload)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO keys(key, email, hwid, is_trial, created_at, expires_at, is_active) VALUES(?,?,?,?,?,?,?)",
        (license_key, email, hwid, 0, datetime.utcnow().isoformat(), expires_at, 1)
    )
    conn.commit()
    conn.close()
    return jsonify({'key': license_key})

@app.route('/validate_key', methods=['POST'])
def validate_key():
    data = request.get_json(force=True)
    license_key = (data.get('key') or '').strip()
    hwid = (data.get('hwid') or '').strip()
    if not license_key or not hwid:
        return jsonify({'error': 'key and hwid required'}), 400

    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT * FROM keys WHERE key = ?", (license_key,)).fetchone()
    conn.close()

    if not row:
        return jsonify({'valid': False, 'error': 'key not found'}), 404
    if not row[6]:
        return jsonify({'valid': False, 'error': 'license deactivated'}), 403
    expires = row[5]
    if expires and datetime.fromisoformat(expires) < datetime.utcnow():
        return jsonify({'valid': False, 'error': 'expired'}), 403
    stored_hwid = row[2] or ''
    if stored_hwid and stored_hwid != hwid:
        return jsonify({'valid': False, 'error': 'hwid mismatch'}), 403

    return jsonify({'valid': True, 'is_trial': bool(row[3]), 'expires_at': expires})

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
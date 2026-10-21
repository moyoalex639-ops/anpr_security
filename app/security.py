"""
security.py - drop into anpr-backend/app/ (next to __init__.py)

What it does
  1. Requires an API key (X-API-Key header) on every /api/* route except /api/health
  2. Sends you a Telegram alert when someone:
       - calls the API with a missing / wrong key
       - hammers the API with wrong keys (brute force)
       - probes for .env, phpmyadmin, wp-login, etc. (scanners)
       - sends SQL-injection / path-traversal style payloads
       - deletes a resident (sensitive action, even when legitimate)
  3. Throttles alerts so a bot cannot flood your phone

Environment variables (set them in Render -> Environment, NOT in GitHub):
  API_KEY      long random string, e.g.  python -c "import secrets;print(secrets.token_urlsafe(32))"
  TG_TOKEN     Telegram bot token from @BotFather
  TG_CHAT_ID   your chat id (message the bot, then ask @userinfobot)
"""
import hmac
import os
import re
import threading
import time

import requests
from flask import request, jsonify

API_KEY = os.environ.get("API_KEY", "")
TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

PUBLIC_PATHS = {"/api/health"}

# Paths only scanners and attackers ask for
BAD_PATHS = re.compile(
    r"(\.env|\.git|wp-admin|wp-login|phpmyadmin|xmlrpc|\.php|\.sql|\.bak|"
    r"/etc/passwd|/actuator|/console|/admin|/config\b|/backup)",
    re.I,
)

# Injection / traversal patterns in URL or body
BAD_PAYLOAD = re.compile(
    r"(union\s+select|or\s+1\s*=\s*1|<script|\.\./|;\s*drop\s|sleep\(|"
    r"base64_decode|\$\{jndi)",
    re.I,
)

_last_alert = {}   # (ip, reason) -> last time alerted
_fail_times = {}   # ip -> timestamps of recent wrong-key attempts

THROTTLE_SECONDS = 600       # max one alert per IP+reason per 10 min
BRUTE_FORCE_LIMIT = 5        # wrong keys ...
BRUTE_FORCE_WINDOW = 300     # ... within 5 minutes


def client_ip():
    # Behind Render's proxy the client IP arrives in X-Forwarded-For.
    # Treat it as informational: a determined attacker can spoof it.
    xff = request.headers.get("X-Forwarded-For", "")
    return xff.split(",")[0].strip() if xff else (request.remote_addr or "?")


def _send(text):
    if not (TG_TOKEN and TG_CHAT_ID):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_CHAT_ID, "text": text[:3500]},
            timeout=5,
        )
    except Exception:
        pass  # an alert failure must never break a request


def alert(reason, extra=""):
    ip = client_ip()
    key = (ip, reason)
    now = time.time()
    if now - _last_alert.get(key, 0) < THROTTLE_SECONDS:
        return
    _last_alert[key] = now
    msg = (
        f"\U0001F6A8 ANPR backend: {reason}\n"
        f"IP: {ip}\n"
        f"{request.method} {request.path}\n"
        f"UA: {request.headers.get('User-Agent', '-')[:120]}\n"
        f"{extra}"
    )
    threading.Thread(target=_send, args=(msg,), daemon=True).start()


def _record_bad_key(reason):
    ip, now = client_ip(), time.time()
    hits = [t for t in _fail_times.get(ip, []) if now - t < BRUTE_FORCE_WINDOW] + [now]
    _fail_times[ip] = hits
    alert(reason)
    if len(hits) >= BRUTE_FORCE_LIMIT:
        alert(f"Brute force suspected ({len(hits)} bad keys in 5 min)")


def init_security(app):
    if not API_KEY:
        app.logger.warning("API_KEY is not set - all /api routes will be refused")

    @app.before_request
    def guard():
        if request.method == "OPTIONS" or request.path in PUBLIC_PATHS:
            return None

        # 1. Scanner probing -> alert, answer with a bland 404
        if BAD_PATHS.search(request.path):
            alert("Scanner probing sensitive path")
            return jsonify({"error": "not found"}), 404

        # 2. Injection / traversal payloads -> alert and block
        probe = request.full_path + (request.get_data(as_text=True)[:2000] or "")
        if BAD_PAYLOAD.search(probe):
            alert("Injection/traversal payload blocked", probe[:200])
            return jsonify({"error": "bad request"}), 400

        # 3. API key check on everything under /api
        if request.path.startswith("/api/"):
            supplied = request.headers.get("X-API-Key", "")
            if not API_KEY or not hmac.compare_digest(supplied, API_KEY):
                if supplied:
                    _record_bad_key("WRONG API key used")
                else:
                    _record_bad_key("API call without a key")
                return jsonify({"error": "unauthorized"}), 401
        return None

    @app.after_request
    def watch_sensitive(resp):
        # Legitimate guard actions that you may still want to know about
        if request.method == "DELETE" and 200 <= resp.status_code < 300:
            alert(f"Record deleted: {request.path}")
        return resp

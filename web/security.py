"""Optional browser pairing and API authentication for private LAN dashboards."""
import hashlib
import hmac
import secrets
import time
from collections import defaultdict
from fastapi import Request
from fastapi.responses import JSONResponse, HTMLResponse

PAIR_HTML = """<!doctype html><html lang="en"><meta name="viewport" content="width=device-width">
<title>Pair activity dashboard</title><body><h1>Pair this device</h1>
<p>Enter the TRACKER_WEB_TOKEN configured on your PC.</p>
<form id="pair"><label>Access token <input name="token" type="password" autocomplete="off" required></label>
<button>Pair</button></form><p id="error" role="alert"></p>
<script>document.getElementById('pair').onsubmit=async e=>{e.preventDefault();
const r=await fetch('/api/v1/auth/pair',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({token:new FormData(e.target).get('token')})});
if(r.ok)location.href='/';else document.getElementById('error').textContent='Pairing failed. Check the token or try again later.';};</script></body></html>"""


def install_security(app, config):
    token = config.web.access_token
    lan = config.web.host not in ("127.0.0.1", "localhost", "::1")
    if lan and len(token) < 24:
        raise ValueError("LAN mode requires TRACKER_WEB_TOKEN with at least 24 characters.")
    attempts = defaultdict(list)

    def valid_cookie(value):
        try:
            stamp, nonce, signature = value.split(".")
            if not 0 <= time.time()-int(stamp) <= 43200:
                return False
            expected = hmac.new(token.encode(), f"{stamp}.{nonce}".encode(), hashlib.sha256).hexdigest()
            return secrets.compare_digest(signature.encode(), expected.encode())
        except (ValueError, AttributeError):
            return False

    @app.middleware("http")
    async def authenticate(request: Request, call_next):
        if not lan and request.url.hostname not in ('127.0.0.1','localhost','::1'):
            return JSONResponse({'detail':'Invalid dashboard host'},status_code=400)
        # Reject browser cross-origin actions even when running on loopback.
        origin = request.headers.get("origin")
        own_origin = str(request.base_url).rstrip("/")
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin and origin != own_origin:
            return JSONResponse({"detail": "Cross-origin action denied"}, status_code=403)
        if token and request.url.path.startswith("/api/") and request.url.path != "/api/v1/auth/pair":
            bearer = request.headers.get("authorization", "")
            authorized = secrets.compare_digest(bearer.encode(), f"Bearer {token}".encode()) or valid_cookie(request.cookies.get("tracker_session", ""))
            if not authorized:
                return JSONResponse({"detail": "Pair this device at /pair"}, status_code=401)
        if token and request.url.path == "/" and not valid_cookie(request.cookies.get("tracker_session", "")):
            return HTMLResponse(PAIR_HTML)
        return await call_next(request)

    @app.get("/pair", include_in_schema=False)
    def pairing_page():
        return HTMLResponse(PAIR_HTML)

    @app.post("/api/v1/auth/pair")
    async def pair(request: Request):
        if not token:
            return JSONResponse({"detail": "Pairing is disabled in loopback mode"}, status_code=400)
        host = request.client.host if request.client else "unknown"
        now = time.time()
        attempts[host] = [t for t in attempts[host] if now-t < 60]
        if len(attempts[host]) >= 5:
            return JSONResponse({"detail": "Try again later"}, status_code=429)
        attempts[host].append(now)
        try:
            data = await request.json()
            submitted = data.get("token", "") if isinstance(data, dict) else ""
        except ValueError:
            submitted = ""
        if not isinstance(submitted, str) or not secrets.compare_digest(submitted.encode(), token.encode()):
            return JSONResponse({"detail": "Invalid token"}, status_code=401)
        payload = f"{int(now)}.{secrets.token_hex(16)}"
        signature = hmac.new(token.encode(), payload.encode(), hashlib.sha256).hexdigest()
        response = JSONResponse({"paired": True})
        response.set_cookie("tracker_session", f"{payload}.{signature}", httponly=True,
                            samesite="strict", secure=request.url.scheme == "https", max_age=43200)
        return response

    @app.post("/api/v1/auth/logout")
    def logout():
        response = JSONResponse({"paired": False})
        response.delete_cookie("tracker_session")
        return response

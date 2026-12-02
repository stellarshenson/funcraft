"""Run the service with stub engines and a test password over TLS: serve_stub.py PORT SAMESITE."""
import os, sys, tempfile
sys.path[:0] = ["/home/lab/workspace/private/funcraft/leftenant_voice/service", "/home/lab/workspace/private/funcraft/leftenant_voice/tests/unit"]
os.environ["S2PRO_PASSWORD"] = "test-password"
os.environ["TOKENS_FILE"] = tempfile.mkdtemp() + "/tokens.json"
import app, uvicorn
from stubs import StubEngine, fake_render
app.ENGINES = {"alpha": StubEngine("alpha")}
app.DEFAULT_ENGINE = "alpha"
app.write_render = fake_render
samesite = sys.argv[2]
orig = app.login
import fastapi
# the cookie attribute under test: rewrite Set-Cookie after the real login handler runs
@app.app.middleware("http")
async def rewrite(request, call_next):
    response = await call_next(request)
    if samesite != "strict":
        import re
        def fix(v):
            v = re.sub(rb"(?i)samesite=strict", f"SameSite={samesite}".encode(), v)
            return v + b"; Secure" if samesite == "none" else v
        raw = [(k, fix(v) if k == b"set-cookie" else v) for k, v in response.raw_headers]
        response.raw_headers = raw
    return response
uvicorn.run(app.app, host="127.0.0.1", port=int(sys.argv[1]), ssl_keyfile="key.pem", ssl_certfile="cert.pem", log_level="warning")

#!/bin/bash
# Verifier's own container smoke: no GPU, no registry. The password is generated into $PW, passed with -e and
# never printed; no command tracing is on. HF_HUB_OFFLINE=1 makes the background engine load fail at once
# instead of starting the 11 GB weight download, so /health answers within seconds. service/README.md notes
# this lab session cannot reach the daemon's published ports, so each request runs inside the container.
set -euo pipefail

IMAGE=registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:0.2.0
NAME=lvtts-docs-verify
OUT=/home/lab/workspace/private/funcraft/leftenant_voice/wip/swagger-docs/verify
PW=$(openssl rand -base64 24)
BASE=http://localhost:8000

echo "docker run $IMAGE as $NAME"
test -z "$(docker ps -a --filter "name=^${NAME}$" --format '{{.ID}}')"
docker run -d --rm --name "$NAME" -e S2PRO_PASSWORD="$PW" -e HF_HUB_OFFLINE=1 -p 127.0.0.1::8000 "$IMAGE"
echo "published port: $(docker port "$NAME" 8000)"

for _ in $(seq 1 60); do
  if docker exec "$NAME" curl -fsS -o /dev/null "$BASE/health"; then break; fi
  sleep 2
done
echo "GET /health -> $(docker exec "$NAME" curl -fsS "$BASE/health")"

DOCS=$(docker exec "$NAME" curl -sS -o /dev/null -w '%{http_code} %{content_type}' "$BASE/docs")
echo "GET /docs -> $DOCS"
test "${DOCS%% *}" = 200
case "${DOCS#* }" in text/html*) ;; *) echo "docs is not HTML" >&2; exit 1 ;; esac
docker exec "$NAME" curl -sS "$BASE/docs" > "$OUT/docs.html"
grep -q swagger-ui "$OUT/docs.html"
echo "/docs carries swagger-ui"

REDOC=$(docker exec "$NAME" curl -sS -o /dev/null -w '%{http_code} %{content_type}' "$BASE/redoc")
echo "GET /redoc -> $REDOC"
test "${REDOC%% *}" = 200
case "${REDOC#* }" in text/html*) ;; *) echo "redoc is not HTML" >&2; exit 1 ;; esac

SCHEMA=$(docker exec "$NAME" curl -sS -o /dev/null -w '%{http_code}' "$BASE/openapi.json")
echo "GET /openapi.json -> $SCHEMA"
test "$SCHEMA" = 200
docker exec "$NAME" curl -sS "$BASE/openapi.json" > "$OUT/openapi.json"

/home/lab/workspace/private/funcraft/leftenant_voice/.venv-fish/bin/python -I - "$OUT/openapi.json" <<'PY'
import json
import sys

schema = json.load(open(sys.argv[1]))
schemes = schema["components"]["securitySchemes"]
assert (schemes["HTTPBearer"]["type"], schemes["HTTPBearer"]["scheme"]) == ("http", "bearer"), schemes["HTTPBearer"]
cookie = schemes["APIKeyCookie"]
assert (cookie["type"], cookie["in"], cookie["name"]) == ("apiKey", "cookie", "sid"), cookie
assert schema["paths"]["/speak"]["post"]["security"] == [{"HTTPBearer": []}], schema["paths"]["/speak"]["post"]
assert schema["paths"]["/tokens"]["get"]["security"] == [{"APIKeyCookie": []}], schema["paths"]["/tokens"]["get"]
assert "security" not in schema["paths"]["/health"]["get"], schema["paths"]["/health"]["get"]
print("schema: HTTPBearer http/bearer, APIKeyCookie apiKey/cookie/sid, /speak HTTPBearer, /tokens cookie, /health public")
PY

docker stop "$NAME"
for _ in $(seq 1 20); do
  test -z "$(docker ps -a --filter "name=^${NAME}$" --format '{{.ID}}')" && break
  sleep 0.5
done
test -z "$(docker ps -a --filter "name=^${NAME}$" --format '{{.ID}}')"
echo "container stopped and removed"

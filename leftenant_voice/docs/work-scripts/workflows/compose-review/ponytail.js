export const meta = {
  name: 'compose-ponytail',
  description: 'ponytail-review of the compose hardcoding and .env removal, returned as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the compose change and its callers' }],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/compose-review'
const SKILL = '/home/lab/.claude/plugins/cache/ponytail/ponytail/5.3.2/skills/ponytail-review/SKILL.md'
const ROW = {
  type: 'object',
  required: ['severity', 'title', 'file', 'evidence', 'material', 'materiality', 'remedy'],
  properties: {
    severity: { type: 'string', enum: ['CRITICAL', 'MAJOR', 'MINOR'] },
    taste: { type: 'boolean' },
    title: { type: 'string' },
    file: { type: 'string' },
    line: { type: 'integer' },
    evidence: { type: 'string' },
    material: { type: 'boolean' },
    materiality: { type: 'string' },
    remedy: { type: 'string' },
    outOfBar: { type: 'boolean' },
  },
}
const OUT = {
  type: 'object',
  required: ['findings', 'notes'],
  properties: { findings: { type: 'array', items: ROW }, notes: { type: 'string' } },
}

const scope = `Read ${SKILL} and follow it exactly over the compose hardcoding change in the uncommitted subproject /home/lab/workspace/private/funcraft/leftenant_voice. Judge the current files: service/compose.yml, service/README.md, docs/acc-crit-leftenant-voice.md (the DOCKER and AUTH categories), s2pro.mk (docker-build, docker-run, docker-tag, docker-push), service/VERSION, tests/functional/support.py, and the change record tmp/workflows/compose-hardcoded/applied.json with the logs under wip/compose-hardcoded/. Read callers and the rest of service/ as needed. Out of scope: Traefik labels (the owner deferred them), src/fish/fish-speech (vendored), .venv-*, wip/auth-fixes/, out/, resources/, graphify-out/, .git, service/.ipynb_checkpoints/.

The change: service/compose.yml used to interpolate IMAGE, VERSION, GPU, PORT, HF_TOKEN, ENGINE, IDLE_UNLOAD_SECONDS and MAX_TEXT_CHARS from service/.env. It now carries every value literally - image registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice-tts:latest, ports "127.0.0.1::8000" so the daemon assigns a free host port at start (container port stays 8000), S2PRO_PASSWORD_FILE, ENGINE s2pro, IDLE_UNLOAD_SECONDS 3600, MAX_TEXT_CHARS 3000, NVIDIA_VISIBLE_DEVICES 0, device_ids ["0"], data:/data, the s2pro_password secret at /home/lab/.cache/voice-tts/password.txt. service/.env and service/.env.example were removed. The image and the compose service and container were renamed to leftenant-voice-tts and leftenant-voice-tts-service in compose.yml, s2pro.mk, tests/functional/support.py and the README, and the image was built and tagged locally without a registry push. The README runbook is cd service, docker compose pull, the password seed through a one-shot container, docker compose up -d, then docker compose port leftenant-voice-tts-service 8000 to read the assigned port. Criteria ACC-DOCKER-62-COMPOSE-HARDCODED and ACC-DOCKER-63-COMPOSE-PLAIN were added and closed, ACC-IMAGE-37-PUSH aligned, and ACC-IMAGE-64-RENAMED added and closed.

The product bar:
- purpose: a Docker service for the Star Colonel that turns text into an MP3 in a cloned voice; compose is the deployment path on his Docker host, and the page is the normal way to use it from a browser.
- inputs: service/compose.yml edited on the host; a password seeded at /home/lab/.cache/voice-tts/password.txt; the registry image voice-tts:latest pulled with the registry credentials; a browser at 1280 or 375 px.
- primaryPath: cd service, docker compose up -d with no .env and no override, read the assigned port with docker compose port leftenant-voice-tts-service 8000, open http://127.0.0.1:<port>/, log in with the password, choose a voice, generate and hear the MP3; docker compose down keeps the data volume.
- guarantees: no .env is read or shipped and every value is literal in compose.yml; the host port is daemon-assigned on 127.0.0.1 only and the container port stays 8000; the password value never appears in the tree, an image layer, argv or a log; /data survives recreation; /health stays public for the healthcheck; the README runbook matches the file.

A finding is material only when a user on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Run make -f s2pro.mk test; read the functional suite rather than running its 30-minute path unless a finding depends on it. Write the rows to ${W}/ponytail-findings.json as {"findings": [...], "notes": "..."}, each row carrying source "ponytail-review".`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

export const meta = {
  name: 'auth-ponytail',
  description: 'ponytail-review of the leftenant_voice authentication change, returned as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the auth change and its callers' }],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/auth-review'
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

const scope = `Read ${SKILL} and follow it exactly over the authentication change in the uncommitted subproject /home/lab/workspace/private/funcraft/leftenant_voice. Judge the current files: service/app.py, service/auth (if present), service/static/index.html, service/compose.yml, service/Dockerfile, service/.env.example, service/README.md, s2pro.mk, tests/unit/ (all of it), tests/functional/ (all of it), and the AUTH category of docs/acc-crit-leftenant-voice.md. Read callers and the rest of service/ as needed. Out of scope: src/fish/fish-speech (vendored), .venv-*, wip/, out/, resources/, tmp/, graphify-out/, .git.

The change adds a startup password from S2PRO_PASSWORD_FILE or S2PRO_PASSWORD (no password means the service exits), a password login with an in-memory session cookie, session-only settings and token management, API tokens created in Settings and stored as salted scrypt hashes inside /data/tokens.json encrypted with AES-GCM under a scrypt key derived from the password, Bearer auth for /speak and /voices and voice upload/delete, and the rename to voice-tts-service with image voice-tts:latest in compose.

The product bar:
- purpose: a Docker service for the Star Colonel that turns text into an MP3 in a cloned voice; the page is the normal way to use it on this workstation, and other systems call the API with a token.
- inputs: a password supplied by env or file; a browser at 1280 or 375 px; a bearer token created in Settings; text up to MAX_TEXT_CHARS (3000); a reference WAV of 3 to 30 s and at most 25 MB with a transcript of 1 to 1000 characters.
- primaryPath: the container starts from compose with the password secret; open the page, log in with the password, choose engine and voice, type text, press Generate and hear the MP3; create an API token, call POST /speak with it, revoke it and get 401; restart the container and the token still works with the same password.
- guarantees: /health stays public for the healthcheck; a wrong password never starts the service and never decrypts the token store; the page never stores the password or a token in browser storage; no password or token appears in a response, image layer or log.

A finding is material only when a user on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Run make -f s2pro.mk test; read the functional suite rather than running its 30-minute path unless a finding depends on it. Write the rows to ${W}/ponytail-findings.json as {"findings": [...], "notes": "..."}, each row carrying source "ponytail-review".`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

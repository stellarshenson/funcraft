export const meta = {
  name: 'webapp-ponytail',
  description: 'ponytail-review of the leftenant_voice web application change, returned as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the webapp change and its callers' }],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/webapp-review'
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

const scope = `Read ${SKILL} and follow it exactly over the web application change in the uncommitted subproject /home/lab/workspace/private/funcraft/leftenant_voice. Nothing there is committed, so judge the change by reading the files: service/app.py, service/engine_s2pro.py, service/registry.py, service/static/index.html, service/Dockerfile, service/compose.yml, s2pro.mk, service/.env.example, src/fish/speak_s2pro.py, tests/unit/test_webapp.py, tests/unit/conftest.py, tests/unit/stubs.py, tests/functional/test_webapp.py, tests/functional/test_container.py, tests/functional/support.py, service/README.md and the Web category of docs/acc-crit-leftenant-voice.md. Read their callers and the rest of service/ and tests/ as needed. Out of scope: src/fish/fish-speech (a vendored clone), .venv-*, wip/, out/, resources/, tmp/, graphify-out/, .git.

The change adds a web page served at GET / with an HF token setting kept in process memory, an initialisation status view, generation with the chosen engine and voice, and reference-voice upload (POST /voices) and delete (DELETE /voices/{name}). The bundled voices move to /app/seed-voices and are copied at start into the writable /app/voices, which the s2pro-voices named volume keeps; the page's token must reach snapshot_download; S2ProSpeaker re-encodes a voice when its WAV mtime changes.

The product bar, for judging whether a finding is material:
- purpose: a Docker service for the Star Colonel that turns text into an MP3 in a cloned voice; S2 Pro is the default engine, AuK-Flash the second, and the page is the normal way to use it on this workstation.
- inputs: plain text up to MAX_TEXT_CHARS (3000); an engine name and a voice name from the served lists; a reference WAV of 3 to 30 s and up to 25 MB with its transcript (1 to 1000 characters) and a lowercase name; an HF token typed in the page.
- primaryPath: open the page on 127.0.0.1, choose engine and voice (bundled or just uploaded), type text, press Generate and hear the MP3; the token set in Settings is used by the next weight download; the status section shows downloading, loading, ready or error; uploads survive a container restart when the documented compose path is used.

Judge every line by plain reading and by running what you need: make -f s2pro.mk test, the page in a browser if a finding depends on it (the verifier's screenshots are in wip/webapp/verify/), and read the functional suite rather than running its 20-minute container path unless a finding depends on it. Report in English, one finding per row. A finding is material only when a user on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Write your notes (what you read, what you ran, what you did not check) in notes. Also write the same rows to ${W}/ponytail-findings.json as {"findings": [{...}], "notes": "..."}, each row carrying source "ponytail-review" beside its fields.`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

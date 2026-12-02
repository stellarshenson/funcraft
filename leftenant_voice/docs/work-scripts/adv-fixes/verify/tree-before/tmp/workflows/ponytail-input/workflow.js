export const meta = {
  name: 'ponytail-input',
  description: 'Run the ponytail-review procedure over the leftenant_voice S2 Pro service and return its findings as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the whole uncommitted subproject' }],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/ponytail-input'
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

const scope = `Read ${SKILL} and follow it exactly over the uncommitted subproject /home/lab/workspace/private/funcraft/leftenant_voice - nothing there is committed, so the change is the whole subproject. In scope: service/ (app.py, engine.py, engine_s2pro.py, engine_auk.py, auk_worker.py, registry.py, Dockerfile, compose.yml, .env.example, README.md), src/fish/speak_s2pro.py, src/audio_out.py, src/speak_text.py, tests/unit/, tests/functional/, s2pro.mk, Makefile, docs/. Out of scope: src/fish/fish-speech (a vendored clone), the .venv-* folders, wip/, out/, resources/, tmp/, graphify-out/.

The product bar, for judging whether a finding is material:
- purpose: a Docker service that turns text into an MP3 in the cloned voice of grimaldus, for the Star Colonel's own use; S2 Pro is the default engine and AuK-Flash is the second engine.
- inputs: plain text up to MAX_TEXT_CHARS (3000) in the grimaldus voice, with the engine named or defaulted; no control tags required.
- primaryPath: POST /speak {"text","voice"} (with or without "engine") returning audio/mpeg that plays and transcribes back; /health and /voices answer; the model loads on start, unloads after the idle time, reloads on the next request.

Judge every line by plain reading and by running what you need: make test, and read the functional suite rather than running its 16-minute container path unless a finding depends on it. Read callers and tests, not only the new code. Report in English, one finding per row. A finding is material only when a user on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Write your notes (what you read, what you ran, what you did not check) in notes. Also write the same rows to ${W}/findings.json as {"findings": [{...}], "notes": "..."}, each row carrying source "ponytail-review" beside its fields.`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

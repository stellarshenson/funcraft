export const meta = {
  name: 'asr-ponytail',
  description: 'Run the ponytail-review procedure over the transcription campaign diff and return its findings as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the campaign diff 808cedb..8f2b131 in leftenant_voice' }],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const P = '/home/lab/workspace/private/funcraft/leftenant_voice'
const W = `${P}/tmp/workflows/asr-ponytail`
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

const scope = `Idempotent: if ${W}/findings.json exists and parses with a "findings" array, return its rows and notes unchanged without reviewing again. Skip every session-start step: no journal, no memory files, no personality.

Read ${SKILL} and follow it exactly over the change \`git -C ${P} diff 808cedb 8f2b131 -- .\` (the transcription campaign, committed as 8f2b131). In scope: service/app.py, service/asr.py, service/engine_nemotron.py, service/nemotron_worker.py, service/models.py, service/Dockerfile, service/compose.yml, service/README.md, service/static/index.html, s2pro.mk, tests/unit/test_models.py, tests/unit/test_transcribe.py, tests/unit/test_webapp.py, and the code those files call. Out of scope: src/fish/fish-speech (a vendored clone), .venv-*, wip/, out/, resources/, tmp/, graphify-out/, docs/ (trackers), references/.

A code graph built from the AST is at ${P}/graphify-out/graph.json; use \`graphify --help\` for its query surface to find callers instead of grepping.

The product bar, for judging whether a finding is material:
- purpose: a Docker service on the owner's lab host for the owner and his AI agents: text to MP3 in the cloned grimaldus voice (S2 Pro, GPU 0) and audio to text with Nemotron 3.5 Transcribe (GPU 2); one owner, a password and API tokens.
- inputs: text up to 3000 characters in voice grimaldus; mp3 or m4a uploads with a language (one of 40, or as spoken) and the wording option; model list and delete requests; the compose deployment on this host with GPUs 0 and 2.
- primaryPath: compose up, the container initialisation downloads both models; POST /speak returns a playable MP3; POST /transcribe of an mp3 or m4a returns the text; GET /models reports the real cache sizes and DELETE /models/{name} frees them so the next request downloads again; /health reports both states; the page drives the same.

Judge every line by plain reading and by running what you need: \`make -f s2pro.mk test\` from ${P} (unit suite, no GPU). Do not start a container, download a model, or contact the registry or the vault. Do not edit any file except ${W}/findings.json. Read callers and tests, not only the new code. Report in English, one finding per row. A finding is material only when a user on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Write your notes (what you read, what you ran, what you did not check) in notes. Write the same rows to ${W}/findings.json as {"findings": [{...}], "notes": "..."}, each row carrying source "ponytail-review" beside its fields, before you return.`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

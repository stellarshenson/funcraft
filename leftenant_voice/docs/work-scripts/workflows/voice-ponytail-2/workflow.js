export const meta = {
  name: 'voice-ponytail-2',
  description: 'Run the ponytail-review procedure over the voice portal build and return its findings as adversarial-review rows',
  phases: [{ title: 'Review', detail: 'one senior reviewer over the uncommitted redesign in leftenant_voice' }],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const R = '/home/lab/workspace/private/funcraft'
const P = `${R}/leftenant_voice`
const W = `${P}/tmp/workflows/voice-ponytail-2`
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

Read ${SKILL} and follow it exactly over the voice portal build, uncommitted on top of commit 08c8974: \`git -C ${R} diff HEAD -- leftenant_voice/service/app.py leftenant_voice/service/Dockerfile leftenant_voice/service/static leftenant_voice/service/README.md leftenant_voice/tests\` and the test-functional lines of leftenant_voice/s2pro.mk, plus the untracked files service/static/app.css, service/static/app.js, tests/functional/test_browser.py and tests/functional/stub_service.py (read them whole). The README's registry and release lines (docker-push, docker-prune, VERSION) belong to an earlier release change and are out of scope; so are service/VERSION and the docker-push and docker-prune targets of s2pro.mk. What the build was asked to do: ${P}/tmp/workflows/voice-portal-build/brief.md; what it reports: ${P}/tmp/workflows/voice-portal-build/applied.json; the mockup it follows: ${P}/tmp/artefacts/voice-portal/voice-portal.html. Out of scope: src/fish/fish-speech (a vendored clone), .venv-*, wip/, out/, resources/, tmp/, graphify-out/, docs/ (trackers), references/.

A code graph built from the AST is at ${P}/graphify-out/graph.json; use \`graphify --help\` for its query surface to find callers instead of grepping.

The product bar, for judging whether a finding is material:
- purpose: the owner's browser platform for his voice service: log in with the password, speak text to an MP3 in a cloned voice, transcribe an audio upload, and in Settings save a Hugging Face token, create and delete API tokens, clone and delete voices and delete model caches; one owner; viewed in a browser tab or in a JupyterLab tab that frames the service from the same site.
- inputs: the owner's password (right or wrong); text up to 3000 characters; mp3 or m4a uploads; a Hugging Face token that is valid, invalid, or cannot be checked because Hugging Face is unreachable; API token names; WAV voice references of 3 to 30 seconds; desktop Chrome or Edge at about 1100 px and phones at 390 px, light and dark.
- primaryPath: open the page, log in, Speak text with a voice and play the MP3; Transcribe an upload and read the text; in Settings save a checked token, create, copy and delete an API token, clone and delete a voice, delete a model cache; every action shows its result next to its button; a 401 returns to the login box.

Judge every line by plain reading and by running what you need: \`make -f s2pro.mk test\` from ${P} (unit suite, no GPU). Do not start a container, download a model, log in to the deployed service, or contact the registry or the vault. Do not edit any file except ${W}/findings.json. Read callers and tests, not only the new code. Report in English, one finding per row. A finding is material only when the owner on the primary path, with an input inside the input universe, is harmed. Set taste true for a style point with no harm. Write your notes (what you read, what you ran, what you did not check) in notes. Write the same rows to ${W}/findings.json as {"findings": [{...}], "notes": "..."}, each row carrying source "ponytail-review" beside its fields, before you return.`

phase('Review')
const r = await agent(scope, { agentType: 'senior-backend-engineer', label: 'ponytail-review', phase: 'Review', schema: OUT })
if (!r) return { stopped: 'ponytail-review', result: null }
const rows = (r.findings || []).map(f => ({ source: 'ponytail-review', ...f }))
return { findings: rows, notes: r.notes }

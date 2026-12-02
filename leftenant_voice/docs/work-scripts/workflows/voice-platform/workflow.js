export const meta = {
  name: 'voice-platform',
  description: 'Voice service page becomes a small platform: login cause, Speak/Transcribe/Settings redesign, verified',
  phases: [
    { title: 'Cause', detail: 'reproduce the dropped login in a framed headless browser' },
    { title: 'Build', detail: 'login fix, app shell, design system, results, token check, API tokens' },
    { title: 'Verify', detail: 'independent check of every defect and criterion' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-platform'
const BRIEF = `${W}/brief.md`
const STR = { type: 'string' }
const LIST = { type: 'array', items: STR }
const CAUSE = {
  type: 'object',
  properties: { status: { type: 'string', enum: ['ok', 'failed'] }, checkpoint: STR, reproduced: { type: 'boolean' },
    mechanism: STR, evidence: LIST, fix: STR, error: STR },
  required: ['status', 'checkpoint', 'reproduced', 'mechanism', 'evidence', 'fix', 'error'],
}
const RESULT = {
  type: 'object',
  properties: { status: { type: 'string', enum: ['ok', 'failed'] }, checkpoint: STR, summary: STR, artifacts: LIST,
    error: STR, tests: STR, screens: LIST, trackers: LIST },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error', 'tests', 'screens', 'trackers'],
}
const VERDICT = {
  type: 'object',
  properties: { verdict: { type: 'string', enum: ['pass', 'fail'] }, checkpoint: STR, measurements: LIST, defects: LIST },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'],
}
const stop = (name, r) => {
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary || r.mechanism}` : 'agent returned nothing'}`)
  return { stopped: name, result: r }
}

phase('Cause')
const c = await agent(`Read ${BRIEF}; carry out the Conduct section and Stage 1. Write ${W}/cause.json.`,
  { agentType: 'senior-backend-engineer', label: 'cause', phase: 'Cause', schema: CAUSE })
if (!c || c.status !== 'ok') return stop('cause', c)

phase('Build')
const b = await agent(`Read ${BRIEF} and ${W}/cause.json; carry out the Conduct section and Stage 2. Write ${W}/applied.json.`,
  { agentType: 'frontend-developer', label: 'build', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') return stop('build', b)

phase('Verify')
const v = await agent(`Read ${BRIEF}, ${W}/cause.json and ${W}/applied.json; carry out the Conduct section and Stage 3. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { cause: c, applied: b, verdict: v ? v.verdict : 'none', verify: v }

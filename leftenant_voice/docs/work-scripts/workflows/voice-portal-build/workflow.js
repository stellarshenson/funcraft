export const meta = {
  name: 'voice-portal-build',
  description: 'Service page rebuilt as the mockup portal with the review findings fixed, verified',
  phases: [
    { title: 'Build', detail: 'portal from the mockup, review findings, browser test' },
    { title: 'Verify', detail: 'independent comparison with the mockup and checks' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-portal-build'
const BRIEF = `${W}/brief.md`
const STR = { type: 'string' }
const LIST = { type: 'array', items: STR }
const RESULT = { type: 'object', properties: { status: { type: 'string', enum: ['ok', 'failed'] }, checkpoint: STR, summary: STR,
  artifacts: LIST, error: STR, tests: STR, screens: LIST, trackers: LIST },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error', 'tests', 'screens', 'trackers'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'fail'] }, checkpoint: STR, measurements: LIST, defects: LIST },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'] }

phase('Build')
const b = await agent(`Read ${BRIEF}; carry out the Conduct section and Stage 1. Write ${W}/applied.json.`,
  { agentType: 'frontend-developer', label: 'build', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') { log(`build stopped: ${b ? b.error || b.summary : 'agent returned nothing'}`); return { stopped: 'build', result: b } }

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json; carry out the Conduct section and Stage 2. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: b, verdict: v ? v.verdict : 'none', verify: v }

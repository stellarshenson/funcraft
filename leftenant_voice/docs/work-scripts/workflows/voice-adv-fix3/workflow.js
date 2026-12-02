export const meta = {
  name: 'voice-adv-fix3',
  description: 'Apply round 3 of the voice portal adversarial review: one docstring change with its patch',
  phases: [
    { title: 'Apply', detail: 'the plan change, its patch, unit suite' },
    { title: 'Verify', detail: 'independent check of each patch against the plan and the suite' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-adv-fix3'
const BRIEF = `${W}/brief.md`
const FIX = {
  type: 'object',
  required: ['site', 'summary', 'files', 'patch'],
  properties: { site: { type: 'string' }, summary: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, patch: { type: 'string' } },
}
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'failed'] },
    checkpoint: { type: 'string' },
    summary: { type: 'string' },
    artifacts: { type: 'array', items: { type: 'string' } },
    error: { type: 'string' },
    trackers: { type: 'array', items: { type: 'string' } },
    applied: { type: 'array', items: FIX },
  },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error', 'trackers', 'applied'],
}
const VERDICT = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['pass', 'fail'] },
    checkpoint: { type: 'string' },
    measurements: { type: 'array', items: { type: 'string' } },
    defects: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'],
}
const stop = (name, r) => {
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { stopped: name, result: r }
}

phase('Apply')
const a = await agent(`Read ${BRIEF} and carry out the plan, the patch files, the checks and the Write section. Write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply', a)

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

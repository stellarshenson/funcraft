export const meta = {
  name: 'swagger-docs',
  description: 'Declare the API security schemes, test the Swagger explorer, rebuild the image and smoke-check /docs',
  phases: [
    { title: 'Apply', detail: 'app.py schemes, the docs test, README, unit suite, image build and container smoke' },
    { title: 'Verify', detail: 'independent checks and a second container smoke' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/swagger-docs'
const BRIEF = `${W}/brief.md`
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'failed'] },
    checkpoint: { type: 'string' },
    summary: { type: 'string' },
    artifacts: { type: 'array', items: { type: 'string' } },
    error: { type: 'string' },
  },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error'],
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
const a = await agent(`Read ${BRIEF} and carry out the three changes, the checks and the Write section. Write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply', a)

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

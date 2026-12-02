export const meta = {
  name: 'auth-fixes',
  description: 'Apply the auth adversarial plan: compose password secret on a daemon-visible host path, the README seeding step, a real compose login, ACC-AUTH-55 evidence',
  phases: [
    { title: 'Apply', detail: 'compose secret path, README runbook, real compose run, evidence' },
    { title: 'Verify', detail: 'independent compose login and patch check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/auth-fixes'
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
const a = await agent(`Read ${BRIEF} and ${W}/plan.json, then carry out the change, the patch, the run and the evidence. Write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply', a)

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

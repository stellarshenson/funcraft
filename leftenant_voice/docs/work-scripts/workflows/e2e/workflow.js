export const meta = {
  name: 'e2e',
  description: 'Recorded end-to-end run: init downloads both models, real speak and transcription, model delete',
  phases: [
    { title: 'Run', detail: 'seed, compose up, wait for both models, speak, transcribe, delete, down' },
    { title: 'Verify', detail: 'independent artifact and state checks' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/e2e'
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

phase('Run')
const a = await agent(`Read ${BRIEF} and carry out Phase A and Phase B, recording everything, then write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'run', phase: 'Run', schema: RESULT })
if (!a || a.status !== 'ok') return stop('run', a)

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

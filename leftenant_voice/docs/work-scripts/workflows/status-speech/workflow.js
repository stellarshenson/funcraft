export const meta = {
  name: 'status-speech',
  description: 'Status report spoken by grimaldus with Fish: render, measure, independent check',
  phases: [
    { title: 'Render', detail: 'Fish render on GPU 1 beside the idle job, measures' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/status-speech'
const AGENT = { agentType: 'senior-backend-engineer' }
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

phase('Render')
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'render-status', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`render-status stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { render: r }
}
phase('Verify')
const v = await agent(`Read ${W}/brief.md and ${W}/status.json. You did not render this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/status-speech/verify/. Measure every check of the brief again yourself (fresh Nemotron transcript through the GPU 2 queue, fresh ECAPA against every centroid, the tag audibility test), confirm the render used ${W}/status.txt unchanged and the voice grimaldus, and that wip/fish/paragraphs/grimaldus/ holds the same files as before the render. Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify-status', phase: 'Verify', schema: VERDICT })
return { render: r, verdict: v ? v.verdict : 'none', verify: v }

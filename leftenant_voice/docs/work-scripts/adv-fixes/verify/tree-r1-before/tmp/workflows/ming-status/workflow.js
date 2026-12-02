export const meta = {
  name: 'ming-status',
  description: 'Status speech by grimaldus with Ming, slower: plain, speed slow, time stretch; measures, choice, independent check',
  phases: [
    { title: 'Render', detail: 'Ming renders on GPU 0, measures, choice' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/ming-status'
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
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'render-ming-status', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`render-ming-status stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { render: r }
}
phase('Verify')
const v = await agent(`Read ${W}/brief.md, ${W}/ming-status.json and ${W}/ming-status.md. You did not render this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/ming-status/verify/. Check: status-plain.txt has every word of status.txt and no tag; each render was made as the brief's step 3 says (logs, commands); measure again yourself the rate, word error rate (fresh Nemotron through the GPU 2 queue), ECAPA against every centroid, peak and longest silence of every render; the target rate follows step 2; out/status-grimaldus-ming.wav is the render step 5 chooses by the numbers. Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify-ming-status', phase: 'Verify', schema: VERDICT })
return { render: r, verdict: v ? v.verdict : 'none', verify: v }

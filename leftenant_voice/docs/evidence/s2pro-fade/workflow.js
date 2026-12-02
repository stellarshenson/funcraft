export const meta = {
  name: 's2pro-fade',
  description: 'S2 Pro grimaldus: fix the level fade of the plain render, make the Scottish accent heard (up to 3 variants, accent classifier); measures, independent check',
  phases: [
    { title: 'Render', detail: 'diagnose the fade, re-render, measure' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/s2pro-fade'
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
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'fix-s2pro-fade', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`fix-s2pro-fade stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { render: r }
}
phase('Verify')
const v = await agent(`Read ${W}/brief.md, ${W}/s2pro-fade.json and ${W}/s2pro-fade.md. You did not make this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/s2pro-fade/verify/. Check: the cause the report names is shown by its test (run the test command or read its output); every output exists and was made by S2 Pro with the grimaldus reference, the Scottish ones with only the accent control each names (read the scripts and logs); the accent classifier scores in the report reproduce for each Scottish output and the plain one; measure again yourself, in every output and both inputs, the level per sentence and its range per paragraph and over the file, word error rate (fresh Nemotron through the GPU 2 queue), ECAPA against every centroid, peak, longest silence; any level correction after synthesis did not raise the noise in pauses; numbers within 10 % of the report; no file outside the brief's own files changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify-s2pro-fade', phase: 'Verify', schema: VERDICT })
return { render: r, verdict: v ? v.verdict : 'none', verify: v }

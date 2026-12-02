export const meta = {
  name: 'ming-tails',
  description: 'Ming status speech by grimaldus without control sequences: fix the deterioration after 12 s and the paragraph-end anomalies, then make it slow; measures, independent check',
  phases: [
    { title: 'Render', detail: 'diagnose paragraph-end anomalies, re-render or edit, measure' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/ming-tails'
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
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'fix-ming-tails', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`fix-ming-tails stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { render: r }
}
phase('Verify')
const v = await agent(`Read ${W}/brief.md, ${W}/ming-tails.json and ${W}/ming-tails.md. You did not make this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/ming-tails/verify/. Check: for each paragraph end, measure again yourself in the output and in out/status-grimaldus-ming-slowref_tts.wav the tail after the last word (time, level), the edge sample steps and extra words (fresh Nemotron through the GPU 2 queue), and confirm the anomaly the report names is gone; per sentence in file order, ECAPA similarity to the grimaldus centroid and the quality measures of step 1b in the output against slowref_tts, and confirm the voice after 12 s is no longer worse than before 12 s; no word or part of a word was cut (transcript against tmp/workflows/ming-status/status-plain.txt); every sentence the report does not name as changed is sample-identical to its piece in wip/ming-status/slowref_tts.pieces.pt; a replaced sentence was rendered by Ming with the slowref_tts settings; rate, word error rate and ECAPA of the output are within the report's numbers by 10 % and own similarity is the highest; no render used a Ming control sequence (BASIC or EMOTION task, speed, pitch, volume or emotion control; read the scripts and logs); out/status-grimaldus-ming-slow.wav has an overall rate of at most 2.13 words per second, no silence over 1.5 s, and out/status-grimaldus-ming.wav is identical to it; no file outside the brief's own files changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify-ming-tails', phase: 'Verify', schema: VERDICT })
return { render: r, verdict: v ? v.verdict : 'none', verify: v }

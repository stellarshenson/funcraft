export const meta = {
  name: 'doctor-voice',
  description: "Voice doctor (The Zygon Inversion speech) for Fish; standard and 4-bit Drama 3 renders, measures, Makefile, independent check",
  phases: [
    { title: 'Build', detail: 'voice, Fish reference' },
    { title: 'Render', detail: 'standard and 4-bit renders, measures, shared files' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/doctor-voice'
const V = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/poet-voices'
const BRIEF = `${W}/brief.md`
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

phase('Build')
const b = await agent(`Read ${BRIEF} and ${V}/brief.md, then carry out step 1 of ${BRIEF}. Write ${W}/doctor.json.`,
  { ...AGENT, label: 'voice-doctor', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') {
  log(`voice-doctor stopped: ${b ? `${b.status} - ${b.error || b.summary}` : 'agent returned nothing'}`)
  return { build: b }
}

phase('Render')
const r = await agent(`Read ${BRIEF}, ${V}/brief.md and ${W}/doctor.json, then carry out steps 2 and 3 of ${BRIEF}. Write ${W}/doctor.md and ${W}/renders.json.`,
  { ...AGENT, label: 'render-doctor', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`render-doctor stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { build: b, render: r }
}

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${V}/brief.md, ${W}/doctor.json, ${W}/renders.json and ${W}/doctor.md. You did not build this and you do not trust its report. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/doctor-voice/verify/. Check: the recording in resources/assets/ has the brief's SHA-256; the segments are the Doctor's (ECAPA of five segments to the doctor centroid above 0.6 and above every other centroid; their transcripts are lines of the Doctor's speech, not of other characters); the standard render meets the bars of ${V}/brief.md step 3, measured again yourself (fresh Nemotron through the GPU 2 queue, fresh ECAPA against every centroid); no 4-bit render or copy of doctor remains (the 4-bit model is discarded); the numbers in doctor.md match yours within 10 %; Makefile and README.md changed only as step 3 allows (make -n voices); no file outside the brief's own files changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${V}/brief.md. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the briefs' rules, and update renders.json and doctor.md where numbers change.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { build: b, render: r, verdict: v ? v.verdict : 'none', verify: v }

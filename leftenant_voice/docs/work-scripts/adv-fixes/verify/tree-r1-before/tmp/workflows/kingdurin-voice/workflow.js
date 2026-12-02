export const meta = {
  name: 'kingdurin-voice',
  description: 'Sixth voice, King Durin III: recording to assets, clean segments, reference clip, Ming render without controls, Fish render on the GPU 2 queue, measurements',
  phases: [
    { title: 'Build', detail: 'recording, voice, reference clip, Ming and Fish renders, measurements' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/kingdurin-voice'
const AGENT = { agentType: 'senior-backend-engineer' }
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'blocked', 'failed'] },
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
const b = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'kingdurin-build', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') {
  log(`kingdurin-build stopped: ${b ? `${b.status} - ${b.error || b.summary}` : 'agent returned nothing'}`)
  return { build: b }
}

phase('Verify')
const verify = round => agent(
  `Read ${W}/brief.md and ${W}/kingdurin.json. You did not build this and you do not trust its report; measure again yourself under the brief's GPU rules and change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/kingdurin/verify/. Check: the recording in resources/assets/ has the brief's SHA-256; wip/voices/kingdurin/ holds segments, metadata.csv and centroid.npy, and resources/voices/kingdurin/ the reference clips and chosen.txt; a sample of five segments is one speaker, King Durin (ECAPA similarity to the kingdurin centroid above 0.6 and above every other centroid); out/inspiring-speech-kingdurin.wav and out/fish/inspiring-speech-kingdurin-fish.wav meet every bar of the brief's step 6 (fresh Nemotron transcripts, fresh ECAPA scores against all five centroids); the Ming render used the plain text with no control; the numbers in kingdurin.md match yours within 10 %; make -n voices lists kingdurin and not durin, README.md names kingdurin and not durin, and no durin voice file remains in the brief's step 0 list (only tmp/workflows/durin-voice/ stays); no file the brief assigns to another workflow changed (git diff, file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: `kingdurin-verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`kingdurin verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${W}/brief.md. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and rewrite ${W}/kingdurin.json.`,
    { ...AGENT, label: 'kingdurin-repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { build: b, verdict: v ? v.verdict : 'none', verify: v }

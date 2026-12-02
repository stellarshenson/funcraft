export const meta = {
  name: 'grimaldus-fish',
  description: 'Fish Audio Drama 3 render of the controlled speech in the voice of grimaldus, with measurements and an independent check',
  phases: [
    { title: 'Build', detail: 'clean clips list, Fish reference, render, measurements' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/grimaldus-fish'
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
const b = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'grimaldus-fish-build', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') {
  log(`grimaldus-fish-build stopped: ${b ? `${b.status} - ${b.error || b.summary}` : 'agent returned nothing'}`)
  return { build: b }
}

phase('Verify')
const verify = round => agent(
  `Read ${W}/brief.md and ${W}/grimaldus.json. You did not build this and you do not trust its report; measure again yourself under the brief's GPU rules and change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/grimaldus-fish/verify/. Check: wip/voices/grimaldus/verify.csv is new and no other file in wip/voices/grimaldus/ changed (file times); wip/fish/refs/grimaldus.wav lasts 10-20 s, its .txt matches its words (fresh Nemotron transcript) and its ECAPA similarity to the grimaldus centroid is above 0.6 and above every other centroid; out/fish/inspiring-speech-grimaldus-fish.wav was rendered from texts/fish/inspiring-speech-fish.txt with every tag kept, and meets every bar of the brief's step 4 (fresh Nemotron transcript, fresh ECAPA scores against all five centroids, the fish.md audibility test per tag placement); the numbers in grimaldus.md match yours within 10 %; no file the brief assigns to another workflow changed (git diff, file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: `grimaldus-fish-verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`grimaldus-fish verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${W}/brief.md. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and rewrite ${W}/grimaldus.json.`,
    { ...AGENT, label: 'grimaldus-fish-repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { build: b, verdict: v ? v.verdict : 'none', verify: v }

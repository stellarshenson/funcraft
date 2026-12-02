export const meta = {
  name: 'fish-trial',
  description: 'Fish Audio Drama 3 on the RTX PRO 6000: install, NAS archive, clone dijkstra and vesemir, controlled speech, compare with Ming',
  phases: [
    { title: 'Build', detail: 'research, install, references, speech, measurements' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/fish-trial'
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
const b = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'fish-build', phase: 'Build', schema: RESULT })
if (!b || b.status !== 'ok') {
  log(`fish-build stopped: ${b ? `${b.status} - ${b.error || b.summary}` : 'agent returned nothing'}`)
  return { build: b }
}

phase('Verify')
const verify = round => agent(
  `Read ${W}/brief.md and ${W}/fish.json. You did not build this and you do not trust its report; measure again yourself and change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/fish/verify/. Check: both renders exist and last at least 40 s; their word error rate against the text without tags is at most 10 % (fresh Nemotron transcript, under the brief's GPU rules); each render is closer (ECAPA) to its own voice centroid than to the other voice's; the Fish text uses only tags and controls the Fish documentation names; the NAS folder and sidecar exist and match the cache byte for byte; fish.mk install and speak work as documented (make -n, and one short speak call on GPU 1 when it is under 1 GB used); the comparison table in references/fish-audio-drama-3.md matches your measurements within 10 %; no file the brief assigns to the other workflow changed (git diff, file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: `fish-verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`fish verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${W}/brief.md. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and rewrite ${W}/fish.json.`,
    { ...AGENT, label: 'fish-repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { build: b, verdict: v ? v.verdict : 'none', verify: v }

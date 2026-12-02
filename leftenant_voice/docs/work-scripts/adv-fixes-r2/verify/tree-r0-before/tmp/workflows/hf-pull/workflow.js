export const meta = {
  name: 'hf-pull',
  description: 'S2 Pro service: the image pulls the model from Hugging Face into a named volume instead of reading a host cache; tests and independent check',
  phases: [
    { title: 'Change', detail: 'Dockerfile, compose, health states, README, acceptance criteria' },
    { title: 'Tests', detail: 'fresh volume download, warm start, no-network failure; functional suite' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/hf-pull'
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
const stop = (name, r) => {
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { stopped: name, result: r }
}

phase('Change')
const a = await agent(`Read ${BRIEF} and carry out "The change". Write ${W}/change.json.`,
  { ...AGENT, label: 'change', phase: 'Change', schema: RESULT })
if (!a || a.status !== 'ok') return stop('change', a)

phase('Tests')
const b = await agent(`Read ${BRIEF}, ${W}/change.json and the files it names, then carry out "The tests". Write ${W}/tests.json and ${W}/hf-pull.json.`,
  { ...AGENT, label: 'tests', phase: 'Tests', schema: RESULT })
if (!b || b.status !== 'ok') return stop('tests', b)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/change.json and ${W}/tests.json. You did not write any of it and you do not trust its reports; measure every claim again yourself. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/hf-pull/verify/. Check: service/Dockerfile no longer sets HF_HUB_OFFLINE and sets no cache path other than the default; service/compose.yml mounts a named volume for /root/.cache/huggingface and no host folder, and passes HF_TOKEN; no weights are inside the image (docker run --rm IMAGE du -sh /root/.cache/huggingface shows an empty or absent cache before the first start); on a fresh named volume with the network on, the container logs the download from Hugging Face and /health moves downloading to ready, then POST /speak returns a playable MP3; a second start on the same volume downloads nothing; with the network off and an empty volume the service reports the failure and does not hang; make test and make test-functional are green and leave no container, volume or process; pm-tools check docs --strict has no error and the DOCKER and IMAGE criteria state the pull-from-HF behaviour with reproducing evidence; no file outside the brief's budget changed. Return verdict, checkpoint, measurements and defects, each with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update the trackers through pm-tools.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { change: a, tests: b, verdict: v ? v.verdict : 'none', verify: v }

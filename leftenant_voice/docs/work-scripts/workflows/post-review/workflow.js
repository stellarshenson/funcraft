export const meta = {
  name: 'post-review',
  description: 'Re-run unit and functional suites on the tree as reviewed, rebuild the 0.2.0 image with the review changes inside, independent check; no push',
  phases: [
    { title: 'Suites', detail: 'make test and make test-functional on the current tree' },
    { title: 'Image', detail: 'rebuild 0.2.0 and confirm the three review changes are inside' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/post-review'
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

phase('Suites')
const a = await agent(`Read ${BRIEF} and carry out section 1. Write ${W}/suites.json.`,
  { ...AGENT, label: 'suites', phase: 'Suites', schema: RESULT })
if (!a || a.status !== 'ok') return stop('suites', a)

phase('Image')
const b = await agent(`Read ${BRIEF}, ${W}/suites.json and the files it names, then carry out section 2. Write ${W}/image.json and ${W}/post-review.json.`,
  { ...AGENT, label: 'image', phase: 'Image', schema: RESULT })
if (!b || b.status !== 'ok') return stop('image', b)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/suites.json and ${W}/image.json. You did not run it and you do not trust its reports. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/post-review/verify/. Check: run make test yourself and it is green; read the functional log and confirm the suite ran on the current tree (timestamps after the adversarial fixes) and left no container, volume or process; the image tagged 0.2.0 exists, and inside it SPLIT_CHARS and _split_long are in /app/src/fish/speak_s2pro.py, the speak error arm sets loaded_engine = None before engine.unload(), and /app/service/compose.yml is not in the image (the compose file is not copied) - confirm the loopback bind in the project file instead; service/VERSION is 0.2.0; no push was made (docker images shows the tag, the registry was not contacted); no file outside the brief's budget changed. Return verdict, checkpoint, measurements and defects, each with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { suites: a, image: b, verdict: v ? v.verdict : 'none', verify: v }

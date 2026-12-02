export const meta = {
  name: 'one-volume',
  description: 'One data volume at /data for the HF cache and the voices: config and tests, copy the two old volumes in, rebuild, both suites, tracker, independent check',
  phases: [
    { title: 'Apply', detail: 'Dockerfile, compose, make, tests, docs' },
    { title: 'Build', detail: 'rebuild the image, migrate the old volumes, unit and full functional suites' },
    { title: 'Verify', detail: 'config, image, migration, offline ready, suites; one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/one-volume'
const BRIEF = `${W}/brief.md`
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

phase('Apply')
const apply = await agent(`Read ${BRIEF} and carry out the changes and the graph refresh. Write ${W}/apply.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!apply || apply.status !== 'ok') return stop('apply', apply)

phase('Build')
const build = await agent(`Read ${BRIEF} and ${W}/apply.json, then carry out the migration, the build, the suites and the trackers. Write ${W}/one-volume.json.`,
  { agentType: 'senior-backend-engineer', label: 'build', phase: 'Build', schema: RESULT })
if (!build || build.status !== 'ok') return stop('build', build)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/apply.json and ${W}/one-volume.json. You did not run any of it and you do not trust its report; carry out the Verify section and measure every claim yourself. Write ${W}/verify-r${round}.json. Change nothing except that file and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/one-volume/verify/.`,
  { agentType: 'general-purpose', model: 'sonnet', label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause. Write ${W}/repair.json.`,
    { agentType: 'senior-backend-engineer', label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { apply, build, verdict: v ? v.verdict : 'none', verify: v }

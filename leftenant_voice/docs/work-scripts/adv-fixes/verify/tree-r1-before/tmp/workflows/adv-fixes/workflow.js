export const meta = {
  name: 'adv-fixes',
  description: 'Apply the adversarial review plan (split cap, engine unload on failure, loopback bind) with a patch file per change, tests green, independent check',
  phases: [
    { title: 'Apply', detail: 'three planned changes, a diff per change, make test' },
    { title: 'Verify', detail: 'independent check of each change against the plan, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/adv-fixes'
const BRIEF = `${W}/brief.md`
const AGENT = { agentType: 'senior-backend-engineer' }
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'failed'] },
    checkpoint: { type: 'string' },
    summary: { type: 'string' },
    artifacts: { type: 'array', items: { type: 'string' } },
    applied: {
      type: 'array',
      items: {
        type: 'object',
        required: ['site', 'summary', 'files', 'patch'],
        properties: {
          site: { type: 'string' },
          summary: { type: 'string' },
          files: { type: 'array', items: { type: 'string' } },
          patch: { type: 'string' },
        },
      },
    },
    error: { type: 'string' },
  },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'applied', 'error'],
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
const a = await agent(`Read ${BRIEF} and carry it out. Write ${W}/applied.json.`,
  { ...AGENT, label: 'apply-plan', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply-plan', a)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/plan.json and ${W}/applied.json. You did not apply any of it and you do not trust the report. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/adv-fixes/verify/. Check each of the three plan items against plan.json: the change site, the smallest radius, nothing the plan did not name; read each patch file and confirm it holds exactly that change and that the pristine file plus the patch reproduces the current file (patch --dry-run -R); the SPLIT_CHARS cap and its helper match the plan's arithmetic and the unit test fails without the fix; the app.py except arm unloads and clears the engine only on a non-ValueError failure; every host bind is 127.0.0.1 and the container uvicorn stays 0.0.0.0; make test is green and the new tests are among them; no file outside the plan's radius changed (compare against a copy of the tree you take first). Return verdict, checkpoint, measurements and defects, each with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update ${W}/applied.json.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { applied: a.applied, verdict: v ? v.verdict : 'none', verify: v }

export const meta = {
  name: 'adv-fixes-r2',
  description: 'Apply the confirming round plan (unload before clear in the speak error arm), patch file, tests green, independent check',
  phases: [
    { title: 'Apply', detail: 'three planned changes, a diff per change, make test' },
    { title: 'Verify', detail: 'independent check of each change against the plan, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/adv-fixes-r2'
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
  `Read ${BRIEF}, ${W}/plan.json and ${W}/applied.json. You did not apply it and you do not trust the report. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/adv-fixes-r2/verify/. Check the one plan item against plan.json: in service/app.py the except Exception arm of speak sets loaded_engine = None BEFORE engine.unload(), the ValueError arm is untouched, and no other line changed; read the patch and confirm it holds exactly that swap and that the pristine file plus the patch reproduces the live file (patch -p0 on a copy, then diff -q); prove the edge on a copy, not in the tree: a stub engine whose unload() raises leaves loaded_engine None and the next request loads a fresh engine; make test is green; tests/unit/test_api_errors.py is unchanged from before this round; no file outside service/app.py changed (compare against a copy of the tree you take first). Return verdict, checkpoint, measurements and defects, each with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update ${W}/applied.json.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { applied: a.applied, verdict: v ? v.verdict : 'none', verify: v }

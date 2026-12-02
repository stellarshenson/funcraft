export const meta = {
  name: 'goal-trackers',
  description: 'S2 Pro service: acceptance criteria and defects through pm-tools, unit and functional tests green, fixes, independent check',
  phases: [
    { title: 'Engines', detail: 'plug-in layer, S2 Pro and AuK-Flash behind one API' },
    { title: 'Criteria', detail: 'acc-crit and defects trackers through pm-tools' },
    { title: 'Tests', detail: 'make test and make test-functional, both able to fail' },
    { title: 'Fixes', detail: 'defects 1-3 at their cause; the hiss defect left open for the owner' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/goal-trackers'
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

phase('Engines')
const e = await agent(`Read ${BRIEF} and carry out step 0. Write ${W}/engines.json.`,
  { ...AGENT, label: 'engines', phase: 'Engines', schema: RESULT })
if (!e || e.status !== 'ok') return stop('engines', e)

phase('Criteria')
const a = await agent(`Read ${BRIEF} and carry out step 1. Write ${W}/criteria.json and ${W}/criteria.txt.`,
  { ...AGENT, label: 'trackers', phase: 'Criteria', schema: RESULT })
if (!a || a.status !== 'ok') return stop('trackers', a)

phase('Tests')
const b = await agent(`Read ${BRIEF} and carry out step 2 on top of ${W}/criteria.json. Write ${W}/tests.json.`,
  { ...AGENT, label: 'tests', phase: 'Tests', schema: RESULT })
if (!b || b.status !== 'ok') return stop('tests', b)

phase('Fixes')
const c = await agent(`Read ${BRIEF}, ${W}/criteria.json and ${W}/tests.json, then carry out step 3. Write ${W}/fixes.json and ${W}/goal-trackers.json.`,
  { ...AGENT, label: 'fixes', phase: 'Fixes', schema: RESULT })
if (!c || c.status !== 'ok') return stop('fixes', c)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/criteria.json, ${W}/tests.json and ${W}/fixes.json. You did not write any of it and you do not trust its reports; measure every claim again yourself. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/goal-trackers/verify/. Check: pm-tools check over P/docs reports 0 errors; every criterion and every defect carries its repro, test-tags and evidence lines, and a closed item's evidence reproduces; run make test and make test-functional yourself and both are green; run one deliberately failing assertion to prove the functional suite can fail, then revert it; the four known defects are each filed - 1 to 3 closed with evidence, the hiss defect open and marked for the owner's decision and not fixed; find out -name '*.wav' -not -path '*/.ipynb_checkpoints/*' prints nothing; no file outside the brief's budget changed. Return verdict, checkpoint, measurements and defects, each defect with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update the trackers through pm-tools.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { engines: e, criteria: a, tests: b, fixes: c, verdict: v ? v.verdict : 'none', verify: v }

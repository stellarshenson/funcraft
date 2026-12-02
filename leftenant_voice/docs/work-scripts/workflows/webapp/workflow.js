export const meta = {
  name: 'webapp',
  description: 'Web application in the S2 Pro container: HF token settings, initialisation status, generation with playback, reference voice upload; unit and functional suites, image rebuild, independent browser check',
  phases: [
    { title: 'Build', detail: 'backend API and unit tests in parallel with the static page' },
    { title: 'Functional', detail: 'functional tests, image rebuild, full suite once' },
    { title: 'Verify', detail: 'independent browser and API check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/webapp'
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
const BACKEND = { agentType: 'senior-backend-engineer' }
const stop = (name, r) => {
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { stopped: name, result: r }
}

phase('Build')
const [backend, frontend] = await parallel([
  () => agent(`Read ${BRIEF} and carry out sections 1, 2 and 6. Write ${W}/backend.json.
At the start: if ${W}/backend.json exists with status ok and its artifacts exist, return it unchanged; otherwise reuse every finished file in the tree.`,
    { ...BACKEND, label: 'backend', phase: 'Build', schema: RESULT }),
  () => agent(`Read ${BRIEF} and carry out section 3. Write ${W}/frontend.json. You write only service/static/index.html; the backend agent is editing service/*.py at the same time.
At the start: if ${W}/frontend.json exists with status ok and service/static/index.html exists, return it unchanged.`,
    { agentType: 'frontend-developer', label: 'frontend', phase: 'Build', schema: RESULT }),
])
if (!backend || backend.status !== 'ok') return stop('backend', backend)
if (!frontend || frontend.status !== 'ok') return stop('frontend', frontend)

phase('Functional')
const functional = await agent(`Read ${BRIEF}, ${W}/backend.json and ${W}/frontend.json, then carry out section 4. Write ${W}/functional.json.
At the start: if ${W}/functional.json exists with status ok, the image of this source tree is built and the full suite log is green against it, return it unchanged; otherwise reuse every finished file.`,
  { ...BACKEND, label: 'functional', phase: 'Functional', schema: RESULT })
if (!functional || functional.status !== 'ok') return stop('functional', functional)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/backend.json, ${W}/frontend.json and ${W}/functional.json. You did not write any of it and you do not trust its reports; carry out section 5 and measure every claim again yourself. Write ${W}/verify-r${round}.json.
Change nothing except ${W}/verify-r${round}.json, files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/webapp/verify/, and the acceptance criteria through pm-tools as section 5 allows. If the Playwright MCP tools are unavailable, record that and continue with the curl checks.`,
  { agentType: 'general-purpose', model: 'sonnet', label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update the trackers through pm-tools. Write ${W}/repair.json.`,
    { ...BACKEND, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { backend, frontend, functional, verdict: v ? v.verdict : 'none', verify: v }

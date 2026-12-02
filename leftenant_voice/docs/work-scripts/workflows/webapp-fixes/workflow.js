export const meta = {
  name: 'webapp-fixes',
  description: 'Apply the adversarial plan for the webapp change exactly: seeded native serve folder, pair-only upload refusal, 375 px delete button; patches per change, unit suite, independent check',
  phases: [
    { title: 'Apply', detail: 'the three plan changes with a patch per change' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/webapp-fixes'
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
const a = await agent(`Read ${BRIEF} and ${W}/plan.json, then carry out the three changes and the tests. Write ${W}/applied.json with the applied list.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply', a)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/plan.json, ${W}/applied.json and the patches it names. You did not apply any of it and you do not trust its report; carry out the Verify section and measure every claim yourself. Write ${W}/verify-r${round}.json.
Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/webapp-fixes/verify/. If the Playwright MCP tools are unavailable, record that and continue with the checks that do not need a browser.`,
  { agentType: 'general-purpose', model: 'sonnet', label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause. Write ${W}/repair.json.`,
    { agentType: 'senior-backend-engineer', label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

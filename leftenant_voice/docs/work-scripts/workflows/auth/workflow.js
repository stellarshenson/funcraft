export const meta = {
  name: 'auth',
  description: 'Password login and passfile secret, API tokens encrypted with the password, the page behind a login, the voice-tts-service rename; unit and functional suites, image rebuild, independent check',
  phases: [
    { title: 'Apply', detail: 'auth, tokens, page, rename, tests, docs' },
    { title: 'Build', detail: 'image rebuild, unit and full functional suites, criteria closed' },
    { title: 'Verify', detail: 'independent auth, encryption, page and image check; one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/auth'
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
const apply = await agent(`Read ${BRIEF} and carry out sections 1 to 7 and the graph refresh: the auth code, the page, the rename, the docs and the tests. Do not run the full functional suite and do not rebuild the image. Write ${W}/apply.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!apply || apply.status !== 'ok') return stop('apply', apply)

phase('Build')
const build = await agent(`Read ${BRIEF} and ${W}/apply.json, then carry out section 8: rebuild the image, run the unit suite and the full functional suite once, close ACC-AUTH-54 to 61 through pm-tools. Write ${W}/auth.json.`,
  { agentType: 'senior-backend-engineer', label: 'build', phase: 'Build', schema: RESULT })
if (!build || build.status !== 'ok') return stop('build', build)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/apply.json and ${W}/auth.json. You did not run any of it and you do not trust its report; carry out section 9 and measure every claim yourself, including a Playwright pass on the login page (load the MCP schemas with ToolSearch). Write ${W}/verify-r${round}.json. Change nothing except that file and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/auth/verify/.`,
  { agentType: 'general-purpose', model: 'sonnet', label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause. Write ${W}/repair.json.`,
    { agentType: 'senior-backend-engineer', label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { apply, build, verdict: v ? v.verdict : 'none', verify: v }

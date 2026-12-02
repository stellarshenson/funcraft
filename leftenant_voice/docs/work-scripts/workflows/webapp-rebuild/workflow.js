export const meta = {
  name: 'webapp-rebuild',
  description: 'Rebuild the image on the reviewed tree, prove the in-image sources equal it, run the unit and full functional suites once, and point the criteria evidence at the new image',
  phases: [
    { title: 'Rebuild', detail: 'classic-builder image, in-image hash check, both suites' },
    { title: 'Verify', detail: 'independent check of the image and the logs' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/webapp-rebuild'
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

phase('Rebuild')
const a = await agent(`Read ${BRIEF} and carry out sections 1, 2, 3 and 4. Write ${W}/rebuild.json.`,
  { agentType: 'senior-backend-engineer', label: 'rebuild', phase: 'Rebuild', schema: RESULT })
if (!a || a.status !== 'ok') return stop('rebuild', a)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF} and ${W}/rebuild.json. You did not run any of it and you do not trust its report; carry out section 5 and measure every claim yourself. Write ${W}/verify-r${round}.json. Change nothing except that file and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/webapp-rebuild/verify/.`,
  { agentType: 'general-purpose', model: 'sonnet', label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause. Write ${W}/repair.json.`,
    { agentType: 'senior-backend-engineer', label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { rebuild: a, verdict: v ? v.verdict : 'none', verify: v }

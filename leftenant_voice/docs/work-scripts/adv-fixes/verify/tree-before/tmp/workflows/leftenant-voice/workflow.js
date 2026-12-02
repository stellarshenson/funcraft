export const meta = {
  name: 'leftenant-voice',
  description: 'leftenant_voice: Ming-3.0-TTS on the RTX PRO 4000, two voices cloned from the owner recordings, inspiring speech, verified',
  phases: [
    { title: 'Research', detail: 'facts on Ming-3.0-TTS' },
    { title: 'Install', detail: 'scaffold, venv, weights, smoke test on GPU 0' },
    { title: 'Voices', detail: 'one-speaker clips and reference clips per voice' },
    { title: 'Speak', detail: 'speak command, speech in both voices' },
    { title: 'Extend', detail: 'models folder, voices setrakian and grimaldus' },
    { title: 'Verify', detail: 'independent measurement of all four voices, at most two repair rounds' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/leftenant-voice'
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'blocked', 'failed'] },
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

const build = (stage, title, extra = '') => agent(
  `Read ${W}/briefs/00-common.md, then ${W}/briefs/${stage}.md, and carry out that stage. ${extra}`,
  { label: stage, phase: title, schema: RESULT,
    // research needs web search and no shell; the build stages need a shell
    agentType: stage === '01-research' ? 'technical-writer' : 'senior-backend-engineer' })

const verify = round => agent(
  `Read ${W}/briefs/00-common.md (paths and GPU rules only; you build nothing), then ${W}/briefs/05-verify.md, and verify. This is round ${round}: write ${W}/05-verify-r${round}.json.`,
  { label: `05-verify-r${round}`, phase: 'Verify', schema: VERDICT, agentType: 'senior-backend-engineer' })

const stages = [['01-research', 'Research'], ['02-install', 'Install'], ['03-voices', 'Voices'], ['04-speak', 'Speak']]
const results = {}
for (const [stage, title] of stages) {
  phase(title)
  const r = await build(stage, title)
  results[stage] = r
  if (!r || r.status !== 'ok') {
    log(`${stage} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
    return { stoppedAt: stage, results }
  }
  log(`${stage} ok: ${r.summary}`)
}

// added 2026-11-06 after launch, moved before the verification on the owner's order:
// models folder and the voices setrakian and grimaldus; one verification then covers all four voices
phase('Extend')
const x = await build('07-extend', 'Extend')
results['07-extend'] = x
if (!x || x.status !== 'ok') {
  log(`07-extend stopped: ${x ? `${x.status} - ${x.error || x.summary}` : 'agent returned nothing'}`)
  return { stoppedAt: '07-extend', results }
}
phase('Verify')
let f = await verify('final')
results.verifyFinal = [f]
for (let round = 1; round <= 2 && f && f.verdict === 'fail'; round++) {
  const prev = round === 1 ? 'final' : `final${round - 1}`
  log(`final verify ${prev} failed with ${f.defects.length} defects; repair round final${round}`)
  results[`repair-final${round}`] = await build('06-repair', 'Verify',
    `Repair round final${round}: the defects are in ${W}/05-verify-r${prev}.json; write ${W}/06-repair-rfinal${round}.json.`)
  f = await verify(`final${round}`)
  results.verifyFinal.push(f)
}
if (!f || f.verdict !== 'pass') log('final verification did not pass after the repair rounds')
return { verdict: f ? f.verdict : 'none', results }

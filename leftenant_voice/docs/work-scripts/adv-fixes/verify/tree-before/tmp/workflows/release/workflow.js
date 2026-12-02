export const meta = {
  name: 'release',
  description: 'S2 Pro service 0.2.0: fix the hiss defect with the +3 dB cap, close the remaining criteria, push to the NAS registry and pull it back',
  phases: [
    { title: 'Hiss', detail: 'cap the per-sentence gain at +3 dB, re-measure against the winner, close DEF-SERVE-4-HISS' },
    { title: 'Criteria', detail: 'WER, compose, ENV defaults, keep-alive: run each check and close it' },
    { title: 'Release', detail: 'VERSION 0.2.0, rebuild, push 0.2.0 and latest, pull back and serve' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/release'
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

phase('Hiss')
const a = await agent(`Read ${BRIEF} and carry out section 1. Write ${W}/hiss.json.`,
  { ...AGENT, label: 'hiss', phase: 'Hiss', schema: RESULT })
if (!a || a.status !== 'ok') return stop('hiss', a)

phase('Criteria')
const b = await agent(`Read ${BRIEF}, ${W}/hiss.json and the trackers it names, then carry out section 2. Write ${W}/criteria.json.`,
  { ...AGENT, label: 'criteria', phase: 'Criteria', schema: RESULT })
if (!b || b.status !== 'ok') return stop('criteria', b)

phase('Release')
const c = await agent(`Read ${BRIEF}, ${W}/hiss.json and ${W}/criteria.json, then carry out section 3. Write ${W}/release.json.`,
  { ...AGENT, label: 'release', phase: 'Release', schema: RESULT })
if (!c || c.status !== 'ok') return stop('release', c)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/hiss.json, ${W}/criteria.json and ${W}/release.json. You did not write any of it and you do not trust its reports; measure every claim again yourself. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/release/verify/. Check: the gain cap is +3 dB in the renderer and a quiet sentence is not attenuated past it; the re-rendered reproduction's duration, level ranges, WER and ECAPA are within the brief's bars of the winner and the differences are stated; DEF-SERVE-4-HISS is closed through pm-tools with evidence; every criterion the release stage claims closed has a command you can run and it passes; pm-tools check docs --strict has no error and no open criterion or defect remains except those the owner must decide; service/VERSION reads 0.2.0; the pushed image is the one in the registry (digest compared), a pull of 0.2.0 serves a playable MP3 with its WER measured, and latest points at the same digest; make test and make test-functional are green and leave nothing behind; no token appears in any file, log or command line; no file outside the brief's budget changed. Return verdict, checkpoint, measurements and defects, each with the command that shows it.`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF} and ${W}/verify-r0.json: reproduce each defect, fix its cause, update the trackers through pm-tools.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { hiss: a, criteria: b, release: c, verdict: v ? v.verdict : 'none', verify: v }

export const meta = {
  name: 'tts-trial',
  description: 'grimaldus status speech with Higgs TTS 3, AuK and AuK-Flash, Audio8-TTS-Realistic-Air Fish S2 Pro and DEFINE on F5-TTS (both plus Scottish accent); measures, comparison, independent check',
  phases: [
    { title: 'Models', detail: 'one agent per model: install, smoke test, render, measure' },
    { title: 'Compare', detail: 'one table beside Fish Drama 3 and Ming' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/tts-trial'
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
const MODELS = [
  { key: 'higgs3', what: 'Higgs TTS 3 (4B, Boson AI); output out/trial/status-grimaldus-higgs3.wav' },
  { key: 'auk', what: 'AuK and AuK-Flash (1.5B, Tencent), both; outputs out/trial/status-grimaldus-auk.wav and out/trial/status-grimaldus-auk-flash.wav; write W/auk.md and W/auk.json covering both' },
  { key: 'audio8-air', what: 'Audio8-TTS-Realistic-Air (0.6B, Edge0); output out/trial/status-grimaldus-audio8-air.wav' },
  { key: 'define', what: 'DEFINE, the accent add-on for F5-TTS (AMAAI-Lab); outputs out/trial/status-grimaldus-f5.wav (plain F5-TTS) and out/trial/status-grimaldus-define-scottish.wav (DEFINE, Scottish accent); write W/define.md and W/define.json covering both' },
  { key: 's2pro', what: 'Fish Audio S2 Pro (5B); outputs out/trial/status-grimaldus-s2pro.wav and out/trial/status-grimaldus-s2pro-scottish.wav (Scottish accent by its accent control); write W/s2pro.md and W/s2pro.json covering both' },
]

phase('Models')
const results = await parallel(MODELS.map(m => () =>
  agent(`Read ${BRIEF} and carry out its steps for one model only: ${m.what}. Your make file, venv and work folder use the name in the brief for this model. Write ${W}/${m.key}.md and ${W}/${m.key}.json.`,
    { ...AGENT, label: `model-${m.key}`, phase: 'Models', schema: RESULT })))
const done = MODELS.filter((m, i) => results[i] && results[i].status === 'ok').map(m => m.key)
log(`models finished: ${done.join(', ') || 'none'}; failed: ${MODELS.filter((m, i) => !(results[i] && results[i].status === 'ok')).map(m => m.key).join(', ') || 'none'}`)

phase('Compare')
const c = await agent(`Read ${BRIEF} and every ${W}/<model>.json and .md (${MODELS.map(m => m.key).join(', ')}). Write ${W}/comparison.md: one table of every render of this trial beside the Fish Drama 3 render out/fish/status-grimaldus-fish.wav and the Ming renders out/status-grimaldus-ming-*.wav that exist (measure those the same way if their numbers are missing; through the GPU 2 queue for Nemotron), with every measure of the brief's step 4, the licence summary per model, failed models with their error, and a listening list ordered by own similarity and word error rate. Write ${W}/comparison.json (status, checkpoint, summary, artifacts, error).`,
  { ...AGENT, label: 'compare', phase: 'Compare', schema: RESULT })

phase('Verify')
const v = await agent(`Read ${BRIEF}, ${W}/comparison.md and every ${W}/<model>.json and .md. You did not make this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/tts-trial/verify/. Check for every render listed: it exists, it was made by the named model and revision with the grimaldus reference and the brief's text (read the scripts and logs); no control sequence except the Scottish accent of S2 Pro and DEFINE; measure again yourself the duration, rates, word error rate (fresh Nemotron through the GPU 2 queue), ECAPA against every centroid, peak and longest silence, and compare with the report within 10 %; packages were installed only through the make files; no weights were copied to the NAS; the licence summaries match the licence files; no file outside the brief's own files changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify', phase: 'Verify', schema: VERDICT })
return { models: Object.fromEntries(MODELS.map((m, i) => [m.key, results[i]])), compare: c, verdict: v ? v.verdict : 'none', verify: v }

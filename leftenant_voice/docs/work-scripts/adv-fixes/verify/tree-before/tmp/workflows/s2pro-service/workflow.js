export const meta = {
  name: 's2pro-service',
  description: 'Winning S2 Pro grimaldus voice: project renderer, documentation, HTTP service (text in, MP3 out) and Docker image; tests; independent check',
  phases: [
    { title: 'Renderer', detail: 'src/fish/speak_s2pro.py, s2pro.mk speak, reproduce the winner, documentation' },
    { title: 'Service', detail: 'API, Dockerfile, compose, make targets, tests' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/s2pro-service'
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

phase('Renderer')
const a = await agent(`Read ${BRIEF} and carry out steps 1 and 2. Write ${W}/renderer.json (status, checkpoint, summary, artifacts, error) and the step 1-2 part of ${W}/s2pro-service.md.`,
  { ...AGENT, label: 'renderer-docs', phase: 'Renderer', schema: RESULT })
if (!a || a.status !== 'ok') return stop('renderer-docs', a)

phase('Service')
const b = await agent(`Read ${BRIEF}, ${W}/renderer.json and ${W}/s2pro-service.md, then carry out steps 3, 4 and 5 on top of the renderer of step 1. Complete ${W}/s2pro-service.md and write ${W}/s2pro-service.json.`,
  { ...AGENT, label: 'service-docker', phase: 'Service', schema: RESULT })
if (!b || b.status !== 'ok') return stop('service-docker', b)

phase('Verify')
const verify = round => agent(
  `Read ${BRIEF}, ${W}/s2pro-service.md and ${W}/s2pro-service.json. You did not build this and you do not trust its report. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/s2pro-service/verify/. Check: read every new and changed file; src/fish/speak_s2pro.py does what the winner's method does (compare with tmp/workflows/s2pro-fade/ scripts); render the reproduction yourself or re-measure it and compare with out/trial/status-grimaldus-s2pro-fixed.mp3 by the brief's tolerances; start the service natively on GPU 0 inside one gpu0-queue.sh job with a short IDLE_UNLOAD_SECONDS, send your own text (not the builder's), check the MP3 (ffprobe, fresh Nemotron word error rate through the GPU 2 queue, ECAPA to grimaldus highest on the CPU), send empty text, too long a text and an unknown voice and check the error codes, wait past the idle time and check /health reports unloaded and nvidia-smi shows the service pid down to its CUDA context, then check the next request reloads and succeeds; read the Dockerfile and compose file for the brief's points (cu128 base, fish-speech commit, weights mounted, HF_HUB_OFFLINE, voices volume, port, GPU device) and confirm the image exists (docker images) and what the GPU run gave; installs only through make targets; the documentation numbers match their sources; out/ holds no WAV; no file outside the brief's budget changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${BRIEF}. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and update s2pro-service.md and s2pro-service.json.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { renderer: a, service: b, verdict: v ? v.verdict : 'none', verify: v }

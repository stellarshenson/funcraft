export const meta = {
  name: 'poet-voices',
  description: 'Voice sheen for Fish; Drama 3 standard against a 4-bit checkpoint on both; measures, Makefile, NAS archive, independent check',
  phases: [
    { title: 'Prepare', detail: 'two voice builds and the 4-bit model, in parallel' },
    { title: 'Render', detail: '2 voices x 2 models, measures, shared files' },
    { title: 'Archive', detail: '4-bit snapshot to the NAS, Drama 3 sidecar' },
    { title: 'Verify', detail: 'independent check, one repair round' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/poet-voices'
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

phase('Prepare')
const [sheen, model] = await parallel([
  () => agent(`Read ${BRIEF} and carry out step 1 for the voice sheen only. Write ${W}/sheen.json.`,
    { ...AGENT, label: 'voice-sheen', phase: 'Prepare', schema: RESULT }),
  () => agent(`Read ${BRIEF} and carry out step 2 (the 4-bit model) only. Reach Hugging Face with the huggingface_hub API or curl from Bash. Write ${W}/model.json.`,
    { ...AGENT, label: 'model-4bit', phase: 'Prepare', schema: RESULT }),
])
const voices = [['sheen', sheen]].filter(([, r]) => r && r.status === 'ok').map(([v]) => v)
log(`voices built: ${voices.join(', ') || 'none'}; 4-bit model: ${model ? model.status : 'none'}`)
if (!voices.length) return { sheen, model, stopped: 'no voice built' }

const renderAndVerify = async () => {
  phase('Render')
  const r = await agent(`Read ${BRIEF}, ${W}/sheen.json and ${W}/model.json. Carry out steps 3 and 4 for the built voices (${voices.join(', ')}) with the standard model only (the 4-bit model is discarded). Write ${W}/poet-voices.md and ${W}/renders.json.`,
    { ...AGENT, label: 'render-measure', phase: 'Render', schema: RESULT })
  if (!r || r.status !== 'ok') return { render: r }
  phase('Verify')
  const verify = round => agent(
    `Read ${BRIEF}, ${W}/sheen.json, ${W}/model.json, ${W}/renders.json and ${W}/poet-voices.md. You did not build this and you do not trust its report. Change nothing except ${W}/verify-r${round}.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/poet-voices/verify/. Check: each recording in resources/assets/ has the brief's SHA-256; each voice's segments are the poem's reader (ECAPA of five segments to its centroid above 0.6 and above every other centroid; listen-proxy: transcripts of the five match the poem's words); no 4-bit render or copy remains (out/fish, the Hugging Face cache, /mnt/nas-shared/models and its INDEX.md); every render meets the brief's bars, measured again yourself (fresh Nemotron through the GPU 2 queue, fresh ECAPA against every centroid); the numbers in poet-voices.md match yours within 10 %; Makefile and README.md changed only as step 4 allows (make -n voices); no file outside the brief's own files changed (file times). Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
    { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
  let v = await verify(0)
  if (v && v.verdict === 'fail') {
    log(`verify failed with ${v.defects.length} defects; one repair round`)
    await agent(`Read ${BRIEF}. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and update renders.json and poet-voices.md where numbers change.`,
      { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
    v = await verify(1)
  }
  return { render: r, verdict: v ? v.verdict : 'none', verify: v }
}
const archive = async () => {
  return { skipped: '4-bit model discarded by the Star Colonel at 14:15' }
  return agent(`Read ${BRIEF} and carry out step 5 (NAS archive) only. Write ${W}/nas.json.`,
    { ...AGENT, label: 'nas-archive', phase: 'Archive', schema: RESULT })
}
const [rv, nas] = await parallel([renderAndVerify, archive])
return { sheen, model, ...(rv || {}), nas }

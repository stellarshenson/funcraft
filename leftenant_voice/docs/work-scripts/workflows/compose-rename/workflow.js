export const meta = {
  name: 'compose-rename',
  description: 'Rename the image to leftenant-voice-tts and the service to leftenant-voice-tts-service, build and tag it, dry-run the push',
  phases: [
    { title: 'Apply', detail: 'names in compose, Makefile, README, tests and criteria; build, tag, compose start, dry-run push' },
    { title: 'Verify', detail: 'independent names, images, compose run and dry-run push check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/compose-rename'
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
const a = await agent(`Read ${BRIEF} and carry out the Edits, the run and the Write section. Write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') return stop('apply', a)

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

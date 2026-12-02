export const meta = {
  name: 'mp3-out',
  description: 'Renders in out/ written as MP3 only: shared writer, make mp3 target, speak targets, measure scripts read MP3; checks, independent check',
  phases: [
    { title: 'Render', detail: 'shared MP3 writer, make targets, measure scripts, checks' },
    { title: 'Verify', detail: 'independent check' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/mp3-out'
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

phase('Render')
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'build-mp3-out', phase: 'Render', schema: RESULT })
if (!r || r.status !== 'ok') {
  log(`build-mp3-out stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { render: r }
}
phase('Verify')
const v = await agent(`Read ${W}/brief.md, ${W}/mp3-out.json and ${W}/mp3-out.md. You did not make this and you do not trust its report. Change nothing except ${W}/verify.json and files under /home/lab/workspace/private/funcraft/leftenant_voice/wip/mp3-out/verify/ and a test folder out/mp3-verify/ that you move to the trash at the end. Check: read every changed file (diff against the trash or file times) and confirm the change stays inside the brief's change budget; run the brief's checks yourself (Ming on GPU 0, Fish and Nemotron only through tmp/workflows/gpu2-queue.sh): a .wav OUT and a .mp3 OUT under out/ leave only MP3 and JSON, a WAV outside out/ is still written as WAV, make mp3 converts a stray WAV with a length check and trash-put, the measure scripts read MP3 and give the same numbers as for the WAV of the same audio (within 1 %); the old command lines still run; README.md states the rule and lists make mp3. Return verdict, checkpoint, measurements, defects (with the command that shows each).`,
  { ...AGENT, label: 'verify-mp3-out', phase: 'Verify', schema: VERDICT })
return { render: r, verdict: v ? v.verdict : 'none', verify: v }

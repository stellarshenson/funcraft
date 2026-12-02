export const meta = {
  name: 'gpu-skill-nemotron',
  description: 'Add the Nemotron 3.5 Transcribe recipe (r14 + SKILL.md section) to the my-gpu skill; fact check',
  phases: [
    { title: 'Write', detail: 'r14 recipe, SKILL.md section, README line' },
    { title: 'Verify', detail: 'every fact against its source' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/gpu-skill-nemotron'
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

phase('Write')
const r = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'write-recipe', phase: 'Write', schema: RESULT })
if (!r || r.status !== 'ok') return { write: r }

phase('Verify')
const check = round => agent(`Read ${W}/brief.md and ${W}/gpu-skill-nemotron.json. You did not write this. Change nothing except ${W}/verify-r${round}.json. Check every fact, number and command in /home/lab/.claude/skills/my-gpu/references/recipes/r14-nemotron-transcribe.md and in the new SKILL.md section against the sources the brief names (cite file:line for each); the incantation matches what the scripts in /home/lab/workspace/private/funcraft/leftenant_voice/src/ actually run; only the three files the brief allows changed (git -C /home/lab diff --stat, file times); the style matches the neighbouring recipe sections. Return verdict, checkpoint, measurements, defects (each with the line and the source that contradicts it).`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await check(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${W}/brief.md. The verifier's defects are in ${W}/verify-r0.json: check each against its source and correct the recipe where the source confirms the defect.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await check(1)
}
return { write: r, verdict: v ? v.verdict : 'none', verify: v }

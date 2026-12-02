export const meta = {
  name: 'nas-archive',
  description: 'Copy the leftenant_voice models (Nemotron 3.5 Transcribe bf16, ECAPA, Ming check) to the NAS model archive with sidecars, then verify',
  phases: [
    { title: 'Archive', detail: 'rsync, sidecars, INDEX.md', model: 'sonnet' },
    { title: 'Verify', detail: 'independent size and byte check', model: 'sonnet' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/nas-archive'
const AGENT = { model: 'sonnet', agentType: 'senior-backend-engineer' }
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

phase('Archive')
const a = await agent(`Read ${W}/brief.md and carry it out.`, { ...AGENT, label: 'archive', phase: 'Archive', schema: RESULT })
if (!a) return { stoppedAt: 'archive' }

phase('Verify')
const verify = round => agent(
  `Read ${W}/brief.md and ${W}/archive.json. You did not do the copy and you do not trust its report. Change nothing; write only ${W}/verify-r${round}.json. For every model the brief lists and every folder archive.json names: the NAS folder and its sidecar .md exist; every file of the cache snapshot (links followed) exists in the NAS folder with the same size and identical bytes (cmp); the sidecar states source, revision, licence, size and contents matching the folder; /mnt/nas-shared/models/INDEX.md has a row for the folder; no symlink in the NAS folder. Return verdict, checkpoint, measurements (one line per model), defects (what, and the command that shows it).`,
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
if (v && v.verdict === 'fail') {
  log(`verify failed with ${v.defects.length} defects; one repair round`)
  await agent(`Read ${W}/brief.md. The verifier's defects are in ${W}/verify-r0.json: reproduce each, fix its cause under the brief's rules, and rewrite ${W}/archive.json.`,
    { ...AGENT, label: 'repair', phase: 'Verify', schema: RESULT })
  v = await verify(1)
}
return { archive: a, verdict: v ? v.verdict : 'none', verify: v }

export const meta = {
  name: 'registry-pull-helper',
  description: 'Docker credential helper that reads the NAS GitLab registry login from the passkey vault',
  phases: [
    { title: 'Apply', detail: 'helper script, credHelpers entry, stub checks' },
    { title: 'Verify', detail: 'independent read of the helper and rerun of the stub checks' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/registry-pull-helper'
const BRIEF = `${W}/brief.md`
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'failed'] },
    checkpoint: { type: 'string' },
    summary: { type: 'string' },
    artifacts: { type: 'array', items: { type: 'string' } },
    error: { type: 'string' },
    keys_before: { type: 'array', items: { type: 'string' } },
    keys_after: { type: 'array', items: { type: 'string' } },
  },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error', 'keys_before', 'keys_after'],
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

phase('Apply')
const a = await agent(`Read ${BRIEF} and carry out the change, the checks and the Write section. Write ${W}/applied.json.`,
  { agentType: 'senior-backend-engineer', label: 'apply', phase: 'Apply', schema: RESULT })
if (!a || a.status !== 'ok') {
  log(`apply stopped: ${a ? `${a.status} - ${a.error || a.summary}` : 'agent returned nothing'}`)
  return { stopped: 'apply', result: a }
}

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/applied.json, then carry out the Verify section yourself. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { applied: a, verdict: v ? v.verdict : 'none', verify: v }

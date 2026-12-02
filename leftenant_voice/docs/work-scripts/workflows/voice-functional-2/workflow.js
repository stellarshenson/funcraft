export const meta = {
  name: 'voice-functional-2',
  description: 'Rebuild the local voice image and rerun the functional suite after the deferred-finding fixes, verified',
  phases: [
    { title: 'Run', detail: 'docker-build, docker-tag, make test-functional, leftover check' },
    { title: 'Verify', detail: 'independent read of the logs and the leftovers' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-functional-2'
const BRIEF = `${W}/brief.md`
const STR = { type: 'string' }
const LIST = { type: 'array', items: STR }
const RUN = { type: 'object', properties: { status: { type: 'string', enum: ['ok', 'failed'] }, checkpoint: STR, image: STR,
  passed: { type: 'integer' }, failed: { type: 'integer' }, skipped: { type: 'integer' }, failures: LIST, leftovers: LIST, logs: LIST, error: STR },
  required: ['status', 'checkpoint', 'image', 'passed', 'failed', 'skipped', 'failures', 'leftovers', 'logs', 'error'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'fail'] }, checkpoint: STR, measurements: LIST, defects: LIST },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'] }

phase('Run')
const r = await agent(`Read ${BRIEF}; carry out the Conduct section and Stage 1. Write ${W}/run.json.`,
  { agentType: 'senior-backend-engineer', label: 'run', phase: 'Run', schema: RUN })
if (!r || r.status !== 'ok') { log(`run stopped: ${r ? r.error : 'agent returned nothing'}`); return { stopped: 'run', result: r } }

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/run.json; carry out the Conduct section and Stage 2. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { run: r, verdict: v ? v.verdict : 'none', verify: v }

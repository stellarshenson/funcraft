export const meta = {
  name: 'voice-live-login',
  description: 'Confirm the lost-login cause on the deployed voice service: same-site and cross-site frames, verified',
  phases: [
    { title: 'Live', detail: 'three framed and top-level login runs against the deployed service' },
    { title: 'Verify', detail: 'independent rerun and a password-leak search' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-live-login'
const BRIEF = `${W}/brief.md`
const STR = { type: 'string' }
const LIST = { type: 'array', items: STR }
const LIVE = { type: 'object', properties: { status: { type: 'string', enum: ['ok', 'failed'] }, checkpoint: STR, runs: LIST,
  confirmed: { type: 'boolean' }, evidence: LIST, error: STR }, required: ['status', 'checkpoint', 'runs', 'confirmed', 'evidence', 'error'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'fail'] }, checkpoint: STR, measurements: LIST, defects: LIST },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'] }

phase('Live')
const l = await agent(`Read ${BRIEF}; carry out the Conduct section and Stage 1. Write ${W}/live.json.`,
  { agentType: 'senior-backend-engineer', label: 'live', phase: 'Live', schema: LIVE })
if (!l || l.status !== 'ok') { log(`live stopped: ${l ? l.error : 'agent returned nothing'}`); return { stopped: 'live', result: l } }

phase('Verify')
const v = await agent(`Read ${BRIEF} and ${W}/live.json; carry out the Conduct section and Stage 2. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { live: l, verdict: v ? v.verdict : 'none', verify: v }

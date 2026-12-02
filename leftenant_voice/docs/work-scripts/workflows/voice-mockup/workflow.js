export const meta = {
  name: 'voice-mockup',
  description: 'Clickable mockup of the voice portal: build, design critique, revise, verify',
  phases: [
    { title: 'Build', detail: 'portal mockup with comment layer and screenshots' },
    { title: 'Critique', detail: 'independent product-design critique of the screenshots' },
    { title: 'Revise', detail: 'apply the critique' },
    { title: 'Verify', detail: 'independent check of pages, states, contract' },
  ],
}

// Launch: Workflow({scriptPath: '<this file>'}); resume: Workflow({scriptPath, resumeFromRunId}).
const W = '/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/voice-mockup'
const BRIEF = `${W}/brief.md`
const STR = { type: 'string' }
const LIST = { type: 'array', items: STR }
const OK = { type: 'string', enum: ['ok', 'failed'] }
const BUILD = { type: 'object', properties: { status: OK, checkpoint: STR, summary: STR, page: STR, screens: LIST, choices: LIST, error: STR },
  required: ['status', 'checkpoint', 'summary', 'page', 'screens', 'choices', 'error'] }
const CRIT = { type: 'object', properties: { status: OK, checkpoint: STR, verdict: { type: 'string', enum: ['ship', 'revise'] }, changes: LIST, error: STR },
  required: ['status', 'checkpoint', 'verdict', 'changes', 'error'] }
const REV = { type: 'object', properties: { status: OK, checkpoint: STR, summary: STR, applied: LIST, declined: LIST, screens: LIST, error: STR },
  required: ['status', 'checkpoint', 'summary', 'applied', 'declined', 'screens', 'error'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'fail'] }, checkpoint: STR, measurements: LIST, defects: LIST },
  required: ['verdict', 'checkpoint', 'measurements', 'defects'] }
const stop = (name, r) => {
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return { stopped: name, result: r }
}

phase('Build')
const b = await agent(`Read ${BRIEF}; carry out the Conduct section and Stage 1. Write ${W}/build.json.`,
  { agentType: 'frontend-developer', label: 'build', phase: 'Build', schema: BUILD })
if (!b || b.status !== 'ok') return stop('build', b)

phase('Critique')
const c = await agent(`Read ${BRIEF} and ${W}/build.json; carry out the Conduct section and Stage 2. Write ${W}/critique.json.`,
  { agentType: 'ui-ux-designer', label: 'critique', phase: 'Critique', schema: CRIT })
if (!c || c.status !== 'ok') return stop('critique', c)

let r = null
if (c.verdict === 'revise') {
  phase('Revise')
  r = await agent(`Read ${BRIEF}, ${W}/build.json and ${W}/critique.json; carry out the Conduct section and Stage 3. Write ${W}/revise.json.`,
    { agentType: 'frontend-developer', label: 'revise', phase: 'Revise', schema: REV })
  if (!r || r.status !== 'ok') return stop('revise', r)
}

phase('Verify')
const v = await agent(`Read ${BRIEF}, ${W}/build.json, ${W}/critique.json${r ? ` and ${W}/revise.json` : ''}; carry out the Conduct section and Stage 4. Write ${W}/verify.json.`,
  { agentType: 'senior-backend-engineer', label: 'verify', phase: 'Verify', schema: VERDICT })
return { build: b, critique: c, revise: r, verdict: v ? v.verdict : 'none', verify: v }

export const meta = {
  name: 'organise-assets',
  description: 'mech-design and w40k-mechanicum: received models and assets into resources/models and resources/assets, wip scripts into src, references updated, verified',
  phases: [
    { title: 'Plan', detail: 'inventory and move plan per project', model: 'sonnet' },
    { title: 'Review', detail: 'adversarial review of each plan', model: 'sonnet' },
    { title: 'Apply', detail: 'moves and reference updates, one project at a time', model: 'sonnet' },
    { title: 'Shared', detail: 'skills, project instructions, root README', model: 'sonnet' },
    { title: 'Verify', detail: 'independent checks, at most two repair rounds', model: 'sonnet' },
  ],
}

const W = '/home/lab/workspace/private/funcraft/w40k-mechanicum/tmp/workflows/organise-assets'
const PROJECTS = ['mech-design', 'w40k-mechanicum']
const AGENT = { model: 'sonnet', agentType: 'senior-backend-engineer' }
const RESULT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['ok', 'blocked', 'failed'] },
    checkpoint: { type: 'string' },
    summary: { type: 'string' },
    artifacts: { type: 'array', items: { type: 'string' } },
    error: { type: 'string' },
  },
  required: ['status', 'checkpoint', 'summary', 'artifacts', 'error'],
}
const REVIEW = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['pass', 'fail'] },
    checkpoint: { type: 'string' },
    findings: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'checkpoint', 'findings'],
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
const brief = (b, extra) => `Read ${W}/briefs/00-common.md, then ${W}/briefs/${b}.md, and carry out that stage. ${extra}`
const ok = (r, name) => {
  if (r && r.status === 'ok') return true
  log(`${name} stopped: ${r ? `${r.status} - ${r.error || r.summary}` : 'agent returned nothing'}`)
  return false
}

// plan and review run per project in parallel: both only read the projects
const reviewed = await pipeline(PROJECTS,
  p => agent(brief('01-plan', `The project is ${p}.`), { ...AGENT, label: `plan:${p}`, phase: 'Plan', schema: RESULT }),
  (plan, p) => ok(plan, `plan:${p}`)
    ? agent(brief('02-review', `The project is ${p}.`), { ...AGENT, label: `review:${p}`, phase: 'Review', schema: REVIEW })
    : null)
if (reviewed.some(r => !r)) return { stoppedAt: 'plan', reviewed }

// apply one project at a time: each may edit references inside the other project
const applied = {}
for (const p of PROJECTS) {
  const r = await agent(brief('03-apply', `The project is ${p}.`), { ...AGENT, label: `apply:${p}`, phase: 'Apply', schema: RESULT })
  applied[p] = r
  if (!ok(r, `apply:${p}`)) return { stoppedAt: `apply:${p}`, reviewed, applied }
}

const shared = await agent(brief('04-shared', ''), { ...AGENT, label: 'shared', phase: 'Shared', schema: RESULT })
if (!ok(shared, 'shared')) return { stoppedAt: 'shared', reviewed, applied, shared }

const verify = round => agent(brief('05-verify', `This is round ${round}.`),
  { ...AGENT, label: `verify-r${round}`, phase: 'Verify', schema: VERDICT })
let v = await verify(0)
const rounds = [v]
for (let round = 1; round <= 2 && v && v.verdict === 'fail'; round++) {
  log(`verify round ${round - 1} failed with ${v.defects.length} defects; repair round ${round}`)
  await agent(brief('06-repair', `The defects are in ${W}/05-verify-r${round - 1}.json; write ${W}/06-repair-r${round}.json.`),
    { ...AGENT, label: `repair-r${round}`, phase: 'Verify', schema: RESULT })
  v = await verify(round)
  rounds.push(v)
}
if (!v || v.verdict !== 'pass') log('verification did not pass after the repair rounds')
return { verdict: v ? v.verdict : 'none', reviewed, applied, shared, rounds }

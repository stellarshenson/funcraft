export const meta = {
  name: 'calendar-clarity-review',
  description: 'Review the calendar entries for clarity in batches of 10, then check each rewrite',
  phases: [
    { title: 'Review', detail: 'one agent per batch of 10 entries judges and rewrites', model: 'opus' },
    { title: 'Check', detail: 'one agent per batch checks the rewrites of that batch', model: 'opus' },
  ],
}

const DIR = '/home/lab/workspace/funcraft/w40k-mechanicum/wip/calendar-review'
const WIDTH = 7                                   // batches that run at the same time
const batches = args.batches                      // batch numbers, 1 to 37
const pad = n => String(n).padStart(2, '0')
// the agent type carries more tools than the job needs: the prompt limits it to Read and Write
const TOOLS = 'Use only the Read tool and the Write tool. Do not use WebFetch, WebSearch, Edit, Glob or Grep, and search nothing on the web.'
const OPTS = { agentType: 'technical-writer', model: 'opus' }

const review = n => agent(
  `Read the instruction file first and follow it exactly. ${TOOLS}\n` +
  `Instruction file: ${DIR}/INSTRUCTIONS.md\nBatch number: ${pad(n)}\nInput file: ${DIR}/batch-${pad(n)}.json\nOutput file: ${DIR}/result-${pad(n)}.json`,
  { ...OPTS, label: `review ${pad(n)}`, phase: 'Review' })

const check = n => agent(
  `Read the instruction file first and follow it exactly. ${TOOLS}\n` +
  `Instruction file: ${DIR}/VERIFY.md\nBatch number: ${pad(n)}\nOriginal entries: ${DIR}/batch-${pad(n)}.json\nReviewer's result: ${DIR}/result-${pad(n)}.json\nOutput file: ${DIR}/verdict-${pad(n)}.json`,
  { ...OPTS, label: `check ${pad(n)}`, phase: 'Check' })

const out = []
for (let i = 0; i < batches.length; i += WIDTH) {
  const chunk = batches.slice(i, i + WIDTH)
  const done = await pipeline(
    chunk,
    n => review(n),
    (r, n) => r ? check(n).then(c => ({ batch: n, review: r, check: c })) : { batch: n, review: null, check: null })
  out.push(...done)
  log(`${Math.min(i + WIDTH, batches.length)} of ${batches.length} batches done`)
}
return out

// Small pieces shared by the knowledge-base screens: the three ingestion stage pills and a plain-language summary of what each stage did.
const GLYPH = { pending: '○', running: '◐', succeeded: '✓', failed: '✕', skipped: '–' }
const LABEL = { parse: 'Parse', clean: 'Clean', chunk: 'Chunk' }
const TONE = { succeeded: 'ok', failed: 'late', running: 'warn', pending: 'plain', skipped: 'plain' }

export function StagePills({ jobs }) {
  return (
    <ol className="stages" aria-label="Ingestion stages">
      {jobs.map((j) => (
        <li key={j.stage} className={`chip ${TONE[j.status]}`}><span aria-hidden="true">{GLYPH[j.status]}</span>{LABEL[j.stage]}<span className="sr">: {j.status}</span></li>))}
    </ol>)
}

export function StageSummary({ job }) {
  const d = job.details || {}
  const lines = []
  if (job.stage === 'parse' && d.pages != null) {
    lines.push(`${d.pages} pages read with ${d.parser}, ${Number(d.characters).toLocaleString('en-IN')} characters.`)
    if (d.pagesWithoutText?.length) lines.push(`No text on page${d.pagesWithoutText.length > 1 ? 's' : ''} ${d.pagesWithoutText.join(', ')} (scanned or a picture).`)
  }
  if (job.stage === 'clean' && d.hyphensRepaired != null) {
    const rep = Object.entries(d.removedRepeatedLines || {})
    lines.push(`${d.hyphensRepaired} hyphenated line breaks repaired, ${d.pageNumbersRemoved} page numbers removed.`)
    rep.forEach(([text, pages]) => lines.push(`Removed repeated line "${text}" from ${pages.length} pages.`))
    if (d.emptyPages?.length) lines.push(`Empty after cleaning: page${d.emptyPages.length > 1 ? 's' : ''} ${d.emptyPages.join(', ')}.`)
  }
  if (job.stage === 'chunk' && d.chunks != null) lines.push(`${d.chunks} chunks (${d.strategy}, ${d.chunkSize} tokens, ${d.overlapPct}% overlap). Tokens per chunk: smallest ${d.minTokens}, average ${d.avgTokens}, largest ${d.maxTokens}.`)
  return (
    <>
      {lines.map((l, i) => <p key={i} className="sub">{l}</p>)}
      {job.status === 'failed' && <p className="err" role="alert">{job.error}</p>}
      {job.status === 'skipped' && <p className="sub">Skipped because an earlier stage failed.</p>}
    </>)
}

export { LABEL as STAGE_LABEL }

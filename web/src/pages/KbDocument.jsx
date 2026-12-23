import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useKbChunks, useKbDoc, useKbReingest } from '../api/hooks'
import { DOC_TYPE_LABEL, PARSERS, STRATEGIES } from '../data/constants'
import { useDebounce } from '../utils/useDebounce'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { StagePills, StageSummary, STAGE_LABEL } from '../components/KbParts'
import { Button, Empty, Field, Pager, when } from '../components/ui'
const LIMIT = 10
const pages = (c) => (c.pageStart === c.pageEnd ? `page ${c.pageStart}` : `pages ${c.pageStart}–${c.pageEnd}`)

function Rechunk({ doc }) {
  const re = useKbReingest(), toast = useToast()
  const [f, setF] = useState({ strategy: doc.strategy || 'recursive', chunkSize: doc.chunkSize || 400, overlapPct: doc.overlapPct ?? 15, parser: 'pypdf' })
  const [err, setErr] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const busy = doc.status === 'processing'
  const go = (e) => {
    e.preventDefault()
    setErr({})
    re.mutate({ id: doc.id, strategy: f.strategy, chunkSize: Number(f.chunkSize), overlapPct: Number(f.overlapPct), parser: f.parser },
      { onSuccess: () => toast('Processing again with the new settings'), onError: (x) => setErr(Object.keys(x.fields || {}).length ? x.fields : { form: x.message }) })
  }
  const hint = STRATEGIES.find(([v]) => v === f.strategy)?.[2]
  return (
    <form onSubmit={go} noValidate className="card rechunk">
      <h2>Chunk again</h2><p className="sub">Change one thing, run it, then compare the chunks below. Write what you changed in your experiment log.</p>
      {err.form && <div className="banner bad" role="alert">{err.form}</div>}
      <div className="bar">
        <Field as="select" id="strategy" label="Strategy" value={f.strategy} onChange={on} error={err.strategy} hint={hint}>{STRATEGIES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
        <Field id="chunkSize" label="Size (tokens)" type="number" min="50" max="2000" value={f.chunkSize} onChange={on} error={err.chunkSize} />
        <Field as="select" id="overlapPct" label="Overlap" value={f.overlapPct} onChange={on} error={err.overlapPct}>{[0, 10, 15, 20, 25].map((v) => <option key={v} value={v}>{v}%</option>)}</Field>
        <Field as="select" id="parser" label="Parser" value={f.parser} onChange={on} error={err.parser}>{PARSERS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
        <Button variant="primary" type="submit" disabled={busy || re.isPending}>{busy ? 'Processing…' : 'Run'}</Button>
      </div>
      <div className="row quick">{[200, 400, 800].map((n) => <Button key={n} size="sm" aria-pressed={Number(f.chunkSize) === n} onClick={() => setF({ ...f, chunkSize: n })}>{n} tokens</Button>)}</div>
    </form>)
}

function Inspector({ doc }) {
  const [q, setQ] = useState(''), [page, setPage] = useState(''), [offset, setOffset] = useState(0)
  const list = useKbChunks(doc.id, { q: useDebounce(q.trim(), 300), page: page || undefined, limit: LIMIT, offset })
  return (
    <section aria-labelledby="insp">
      <h2 id="insp">Chunk inspector</h2>
      <div className="bar">
        <Field className="grow" id="cq" label="Search the text or section" type="search" value={q} onChange={(e) => { setQ(e.target.value); setOffset(0) }} />
        <Field id="cp" label="Page" type="number" min="1" max={doc.pageCount || undefined} value={page} onChange={(e) => { setPage(e.target.value); setOffset(0) }} hint={doc.pageCount ? `1 to ${doc.pageCount}` : undefined} />
        {(q || page) && <Button onClick={() => { setQ(''); setPage(''); setOffset(0) }}>Clear</Button>}
      </div>
      <Async queries={list} skeleton={<Skeleton rows={3} height={120} />}>{({ rows, total }) => rows.length === 0 ? <div className="card"><Empty title="No chunks">{doc.status === 'ready' ? 'Nothing matches these filters.' : 'Chunks appear here when processing succeeds.'}</Empty></div> : (<>
        <p className="sub" role="status">{total} chunks. Read them as the assistant will: is each one understandable on its own, and is the page number right?</p>
        <ol className="chunks">{rows.map((c) => (
          <li key={c.id} className="card chunk">
            <header><strong>Chunk {c.index + 1}</strong><span className="chip plain">{pages(c)}</span><span className="chip plain">{c.tokenCount} tokens</span>{c.sectionPath && <span className="path">{c.sectionPath}</span>}</header>
            <pre tabIndex={0} aria-label={`Text of chunk ${c.index + 1}`}>{c.text}</pre>
          </li>))}</ol>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
    </section>)
}

export default function KbDocument() {
  const { id } = useParams()
  const q = useKbDoc(id)
  return (
    <Async queries={q} skeleton={<Skeleton rows={3} height={100} />}>{(d) => (
      <>
        <p><Link to="/knowledge">← All documents</Link></p>
        <div className="head"><div><h1>{d.title}</h1><p className="sub">{DOC_TYPE_LABEL[d.docType]}{(d.make || d.model) && ` · ${[d.make, d.model].filter(Boolean).join(' ')}`}{d.yearFrom && ` · ${d.yearFrom}${d.yearTo && d.yearTo !== d.yearFrom ? `–${d.yearTo}` : ''}`} · {d.filename} · added {when(d.createdAt)} by {d.uploadedBy}</p>
          <p className="sub">Visible to: {d.allowedRoles.join(', ')}{d.isSynthetic && ' · Synthetic document'}</p></div>
          <StagePills jobs={d.jobs} /></div>
        {d.status === 'failed' && <div className="banner bad" role="alert">Processing failed: {d.jobs.find((j) => j.status === 'failed')?.error}</div>}
        <section aria-labelledby="stg" className="card">
          <h2 id="stg">What each stage did (run {d.run})</h2>
          <ol className="stagelist">{d.jobs.map((j) => <li key={j.stage}><strong>{STAGE_LABEL[j.stage]}</strong> <span className="sub">{j.status}</span><StageSummary job={j} /></li>)}</ol>
        </section>
        <Rechunk doc={d} />
        <Inspector doc={d} />
      </>)}</Async>)
}

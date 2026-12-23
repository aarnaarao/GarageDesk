import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useKbDelete, useKbDocs, useKbUpload } from '../api/hooks'
import { DOC_TYPES, DOC_TYPE_LABEL, PARSERS, ROLES, STRATEGIES } from '../data/constants'
import { useDebounce } from '../utils/useDebounce'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { StagePills } from '../components/KbParts'
import { Button, ConfirmDialog, Empty, Field, Modal, Pager, when } from '../components/ui'
const LIMIT = 10
const fieldErrors = (err) => (Object.keys(err.fields || {}).length ? err.fields : { form: err.message })
const MAX_MB = 50

function UploadForm({ onClose }) {
  const upload = useKbUpload(), toast = useToast()
  const [f, setF] = useState({ docType: 'owner_manual', title: '', make: '', model: '', yearFrom: '', yearTo: '', isSynthetic: false, strategy: 'recursive', chunkSize: 400, overlapPct: 15, parser: 'pypdf' })
  const [roles, setRoles] = useState(['Owner', 'Advisor', 'Mechanic'])
  const [file, setFile] = useState(null), [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const manual = f.docType === 'owner_manual' || f.docType === 'service_manual'
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!file) er.file = 'Choose a PDF file.'
    else if (!file.name.toLowerCase().endsWith('.pdf')) er.file = 'Only PDF files can be uploaded.'
    else if (file.size > MAX_MB * 1024 * 1024) er.file = `The file is larger than ${MAX_MB} MB.`
    if (manual && !f.make.trim()) er.make = 'Make is required for a manual.'
    if (manual && !f.model.trim()) er.model = 'Model is required for a manual.'
    if (f.yearFrom && f.yearTo && Number(f.yearFrom) > Number(f.yearTo)) er.yearTo = 'The last year must not be before the first year.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    const fd = new FormData()
    fd.append('file', file)
    ;['docType', 'title', 'make', 'model', 'strategy', 'chunkSize', 'overlapPct', 'parser'].forEach((k) => fd.append(k, String(f[k]).trim()))
    if (f.yearFrom) fd.append('yearFrom', f.yearFrom)
    if (f.yearTo) fd.append('yearTo', f.yearTo)
    fd.append('allowedRoles', roles.join(','))
    fd.append('isSynthetic', f.isSynthetic ? 'true' : 'false')
    upload.mutate(fd, {
      onSuccess: () => { toast('Uploaded. Processing has started.'); onClose() },
      onError: (err) => { const e2 = fieldErrors(err); setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() },
    })
  }
  const toggleRole = (r) => setRoles((cur) => (cur.includes(r) ? cur.filter((x) => x !== r) : [...cur, r]))
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <Field id="file" label="PDF file" type="file" accept=".pdf,application/pdf" onChange={(e) => { setFile(e.target.files?.[0] || null); setErrors({ ...errors, file: '' }) }} error={errors.file} hint={`PDF only, up to ${MAX_MB} MB. The same file cannot be uploaded twice.`} />
      <Field as="select" id="docType" label="Type" value={f.docType} onChange={on} error={errors.docType}>{DOC_TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
      <Field id="title" label="Title" value={f.title} onChange={on} error={errors.title} hint="Optional. Defaults to the file name." />
      <div className="two">
        <Field id="make" label={manual ? 'Make' : 'Make (optional)'} value={f.make} onChange={on} error={errors.make} />
        <Field id="model" label={manual ? 'Model' : 'Model (optional)'} value={f.model} onChange={on} error={errors.model} />
        <Field id="yearFrom" label="First year" type="number" min="1950" max="2100" value={f.yearFrom} onChange={on} error={errors.yearFrom} />
        <Field id="yearTo" label="Last year" type="number" min="1950" max="2100" value={f.yearTo} onChange={on} error={errors.yearTo} />
      </div>
      <fieldset className="roles"><legend>Who may get answers from this document</legend>
        {ROLES.map((r) => <label key={r} className="check"><input type="checkbox" checked={roles.includes(r) || r === 'Owner'} disabled={r === 'Owner'} onChange={() => toggleRole(r)} /> {r}{r === 'Owner' && ' (always)'}</label>)}
        {errors.allowedRoles && <p className="err">{errors.allowedRoles}</p>}
      </fieldset>
      <label className="check"><input type="checkbox" name="isSynthetic" checked={f.isSynthetic} onChange={on} /> This document is synthetic (made up for testing)</label>
      <details className="adv"><summary>Chunking settings</summary>
        <div className="two">
          <Field as="select" id="strategy" label="Strategy" value={f.strategy} onChange={on} error={errors.strategy}>{STRATEGIES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
          <Field as="select" id="parser" label="Parser" value={f.parser} onChange={on} error={errors.parser}>{PARSERS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
          <Field id="chunkSize" label="Chunk size (tokens)" type="number" min="50" max="2000" value={f.chunkSize} onChange={on} error={errors.chunkSize} />
          <Field as="select" id="overlapPct" label="Overlap" value={f.overlapPct} onChange={on} error={errors.overlapPct}>{[0, 10, 15, 20, 25].map((v) => <option key={v} value={v}>{v}%</option>)}</Field>
        </div>
      </details>
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={upload.isPending}>{upload.isPending ? 'Uploading…' : 'Upload and process'}</Button></div>
    </form>)
}

export default function KnowledgeBase() {
  const toast = useToast(), del = useKbDelete()
  const [q, setQ] = useState(''), [docType, setDocType] = useState(''), [deleted, setDeleted] = useState(false), [offset, setOffset] = useState(0)
  const [dlg, setDlg] = useState(null)   // { kind: 'upload' } | { kind: 'delete', doc }
  const list = useKbDocs({ q: useDebounce(q.trim(), 300), docType, includeDeleted: deleted || undefined, limit: LIMIT, offset })
  const close = () => setDlg(null)
  const remove = () => del.mutate(dlg.doc.id, { onSuccess: () => { toast(`"${dlg.doc.title}" deleted`); close() }, onError: (e) => { toast(e.message); close() } })
  return (
    <>
      <div className="head"><div><h1>Knowledge base</h1><p className="sub">Manuals and policies the assistant will learn from. Each upload is parsed, cleaned and cut into page-numbered chunks. {list.isFetching && !list.isLoading && <span className="syncing" role="status">Updating…</span>}</p></div>
        <Button variant="primary" onClick={() => setDlg({ kind: 'upload' })}>Upload document</Button></div>
      <div className="bar">
        <Field className="grow" id="kq" label="Search documents" type="search" value={q} onChange={(e) => { setQ(e.target.value); setOffset(0) }} />
        <Field as="select" id="kt" label="Type" value={docType} onChange={(e) => { setDocType(e.target.value); setOffset(0) }}><option value="">All types</option>{DOC_TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
        <label className="check"><input type="checkbox" checked={deleted} onChange={(e) => { setDeleted(e.target.checked); setOffset(0) }} /> Show deleted</label>
      </div>
      <Async queries={list} skeleton={<Skeleton rows={4} height={56} />}>{({ rows, total }) => rows.length === 0 ? (
        <div className="card"><Empty title={q || docType ? 'No documents match' : 'No documents yet'}>{q || docType ? 'Try clearing the search or the type filter.' : 'Upload an owner\'s manual, a service manual or a policy to begin.'}</Empty></div>) : (<>
        <div className="card tablewrap"><table><caption className="sr">Documents in the knowledge base</caption>
          <thead><tr><th scope="col">Document</th><th scope="col">Type</th><th scope="col">Vehicle</th><th scope="col">Pages</th><th scope="col">Chunks</th><th scope="col">Ingestion</th><th scope="col">Added</th><th scope="col"><span className="sr">Actions</span></th></tr></thead>
          <tbody>{rows.map((d) => (
            <tr key={d.id} className={d.deletedAt ? 'gone' : ''}>
              <th scope="row"><Link to={`/knowledge/${d.id}`}>{d.title}</Link><small className="block sub">{d.filename}{d.isSynthetic && <> · <span className="chip plain">Synthetic</span></>}{d.deletedAt && <> · <span className="chip late">Deleted</span></>}</small></th>
              <td>{DOC_TYPE_LABEL[d.docType]}</td>
              <td>{[d.make, d.model].filter(Boolean).join(' ') || '–'}{d.yearFrom && <small className="block sub">{d.yearFrom}{d.yearTo && d.yearTo !== d.yearFrom ? `–${d.yearTo}` : ''}</small>}</td>
              <td>{d.pageCount ?? '–'}</td><td>{d.chunkCount}</td>
              <td><StagePills jobs={d.jobs} />{d.status === 'failed' && <p className="err">{d.jobs.find((j) => j.status === 'failed')?.error}</p>}</td>
              <td>{when(d.createdAt)}</td>
              <td className="actions">{!d.deletedAt && <><Link className="btn sm" to={`/knowledge/${d.id}`}>Inspect<span className="sr"> {d.title}</span></Link><Button size="sm" onClick={() => setDlg({ kind: 'delete', doc: d })}>Delete<span className="sr"> {d.title}</span></Button></>}</td>
            </tr>))}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
      <Modal open={dlg?.kind === 'upload'} title="Upload a document" onClose={close}><UploadForm onClose={close} /></Modal>
      <ConfirmDialog open={dlg?.kind === 'delete'} title="Delete this document?" body={dlg?.doc ? `"${dlg.doc.title}" will disappear from the knowledge base. The record is kept, and the same file can be uploaded again later.` : ''} confirmLabel="Delete document" onConfirm={remove} onCancel={close} />
    </>)
}

import { CloudUpload, FileText, Files, RefreshCw, Trash2 } from 'lucide-react'
import { useRef, useState, type DragEvent } from 'react'
import { api, ApiError, validUpload } from '../api'
import type { Labels } from '../i18n'
import type { DocumentInfo, IngestResult, ReindexResult } from '../types'
import { Badge, Busy, Empty, ErrorLine, useResource } from '../ui'
import { reindexNotices } from './reindexNotices'

type Notice = { text: string; error: boolean }

export function Documents({ copy, onIndexChange }: { copy: Labels; onIndexChange: () => void }) {
  const docs = useResource<DocumentInfo[]>('/documents')
  const picker = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [action, setAction] = useState<'upload' | 'reindex' | 'delete' | null>(null)
  const [notices, setNotices] = useState<Notice[]>([])
  const [confirm, setConfirm] = useState<number | null>(null)

  function done() { docs.refresh(); onIndexChange() }
  function failureText(failure: unknown) { return failure instanceof ApiError && failure.message ? failure.message : copy.error }

  async function upload(files: File[]) {
    if (!files.length || action) return
    setAction('upload')
    setNotices([])
    const messages: Notice[] = []
    try {
      for (const file of files) {
        if (!validUpload(file.name)) {
          messages.push({ text: file.name + ' · ' + copy.unsupported, error: true })
          continue
        }
        const body = new FormData()
        body.append('file', file)
        try {
          const result = await api<IngestResult>('/documents/upload', { method: 'POST', body })
          messages.push({ text: result.filename + ' · ' + (result.skipped ? copy.skipped : copy.indexed), error: false })
        } catch (failure) {
          messages.push({ text: file.name + ' · ' + failureText(failure), error: true })
        }
      }
      setNotices(messages)
      if (messages.some((message) => !message.error)) done()
    } finally {
      setAction(null)
    }
  }

  function drop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault()
    setDragging(false)
    void upload(Array.from(event.dataTransfer.files))
  }

  async function reindex() {
    setAction('reindex')
    setNotices([])
    try {
      const result = await api<ReindexResult>('/documents/reindex', { method: 'POST' })
      setNotices(reindexNotices(result, copy))
    } catch (failure) {
      setNotices([{ text: failureText(failure), error: true }])
    } finally {
      done()
      setAction(null)
    }
  }

  async function remove(file: DocumentInfo) {
    setAction('delete')
    setNotices([])
    try {
      await api<void>('/documents/' + file.id, { method: 'DELETE' })
      setNotices([{ text: copy.removed + ': ' + file.filename, error: false }])
      setConfirm(null)
      done()
    } catch (failure) {
      setNotices([{ text: failureText(failure), error: true }])
    } finally {
      setAction(null)
    }
  }

  return <div className="stack">
    <section className="panel">
      <header className="panel-heading">
        <span className="panel-icon"><CloudUpload size={18} /></span><h2>{copy.upload}</h2>
        <button type="button" className="button secondary small" onClick={() => void reindex()} disabled={action !== null}>
          {action === 'reindex' ? <Busy>{copy.reindexing}</Busy> : <><RefreshCw size={15} />{copy.reindex}</>}
        </button>
      </header>
      <div className="panel-body">
        <input ref={picker} type="file" accept=".pdf,.docx,.md" hidden multiple onChange={(event) => {
          void upload(Array.from(event.currentTarget.files ?? []))
          event.currentTarget.value = ''
        }} />
        <button type="button" className={'dropzone' + (dragging ? ' dragging' : '')} aria-disabled={action !== null}
          onClick={() => { if (!action) picker.current?.click() }} onDrop={drop}
          onDragOver={(event) => { event.preventDefault(); if (!action) setDragging(true) }}
          onDragLeave={(event) => {
            if (!(event.relatedTarget instanceof Node) || !event.currentTarget.contains(event.relatedTarget)) setDragging(false)
          }}>
          <CloudUpload size={27} />
          <strong>{action === 'upload' ? <Busy>{copy.uploading}</Busy> : copy.drop}</strong>
          <span className="muted text-sm">{copy.uploadHint}</span>
        </button>
        {notices.length > 0 && <ul className="notice-list" aria-live="polite">
          {notices.map((notice, index) => <li key={index}>{notice.error ? <ErrorLine>{notice.text}</ErrorLine> : <p className="notice">{notice.text}</p>}</li>)}
        </ul>}
      </div>
    </section>

    <section className="panel">
      <header className="panel-heading">
        <span className="panel-icon sky"><Files size={18} /></span><h2>{copy.library}</h2>
        {docs.data && <Badge tone="sky">{docs.data.length}</Badge>}
      </header>
      <div className="panel-body">
        {docs.pending && <Busy>{copy.loading}</Busy>}
        {docs.error && <div className="stack"><ErrorLine>{copy.error}</ErrorLine>
          <button type="button" className="button secondary small self-start" onClick={docs.refresh}>{copy.refresh}</button></div>}
        {!docs.error && docs.data?.length === 0 && <Empty icon={<FileText size={28} />} title={copy.libraryEmpty} />}
        {!docs.error && docs.data && docs.data.length > 0 && <ul className="doc-list">
          {docs.data.map((file) => <li key={file.id} className="doc-card">
            <div className="doc-title">
              <span className="doc-icon"><FileText size={21} /></span>
              <div><h3>{file.title}</h3><p>{file.filename}</p></div>
              {confirm !== file.id && <button type="button" className="button secondary small delete-button"
                disabled={action !== null} onClick={() => setConfirm(file.id)} aria-label={copy.delete + ': ' + file.filename}><Trash2 size={15} />{copy.delete}</button>}
            </div>
            <div className="chips">
              <Badge tone="sky">{copy.types[file.doc_type] ?? file.doc_type}</Badge><Badge>{file.language.toUpperCase()}</Badge>
              <Badge>{file.file_format.toUpperCase()}</Badge><Badge>{copy.pages}: {file.page_count ?? '—'}</Badge><Badge>{copy.chunks}: {file.chunk_count}</Badge>
            </div>
            {file.product_codes.length > 0 && <div className="identifier-line"><span>{copy.products}</span><div className="chips">{file.product_codes.map((code) => <Badge tone="amber" key={code}>{code}</Badge>)}</div></div>}
            {file.standards.length > 0 && <div className="identifier-line"><span>{copy.standards}</span><div className="chips">{file.standards.map((standard) => <Badge tone="green" key={standard}>{standard}</Badge>)}</div></div>}
            {confirm === file.id && <div className="document-confirm">
              <p>{copy.confirmDelete}</p>
              <button type="button" className="button secondary small" disabled={action !== null} onClick={() => setConfirm(null)}>{copy.cancel}</button>
              <button type="button" className="button danger small" disabled={action !== null} onClick={() => void remove(file)}>{copy.delete}</button>
            </div>}
          </li>)}
        </ul>}
      </div>
    </section>
  </div>
}

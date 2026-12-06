import { ArrowDownRight, ArrowRight, BadgeCheck, BookOpenText, ChevronDown, CircleAlert, MessageSquareText, ScanSearch, Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { ApiError, post, splitCitations } from '../api'
import { examples, type Labels } from '../i18n'
import type { QueryResult, Mode } from '../types'
import { Badge, Busy, defaultSearch, Empty, ErrorLine, score, SearchFields, SourceLocation, Timing } from '../ui'

function openCitation(index: number) {
  const detail = document.getElementById('cited-evidence-' + index)
  if (!(detail instanceof HTMLDetailsElement)) return
  detail.open = true
  detail.querySelector('summary')?.focus({ preventScroll: true })
  detail.scrollIntoView({ block: 'nearest' })
}

function ResponsePanel({ result, copy, pending }: { result: QueryResult | null; copy: Labels; pending: boolean }) {
  const citations = new Map(result?.citations.map((cite) => [cite.index, cite]))
  return <section className="panel answer-panel" aria-busy={pending} aria-label={copy.answer}>
    <header className="panel-heading">
      <span className="panel-icon sky"><MessageSquareText size={18} /></span>
      <h2>{copy.answer}</h2>
      {result && <Badge tone={result.abstained ? 'amber' : 'sky'}>{result.abstained ? copy.abstainTag : copy.mode[result.mode]}</Badge>}
    </header>
    {pending ? <div className="empty-state"><Busy>{copy.asking}</Busy></div> : !result ? (
      <Empty icon={<BookOpenText size={27} />} title={copy.answerEmpty}>{copy.answerEmptyHint}</Empty>
    ) : <div className="answer-body">
      {result.abstained ? <div className="abstention" role="status">
        <CircleAlert size={19} className="shrink-0" />
        <div><h3>{copy.abstained}</h3><p>{result.abstention_reason ? copy.reasons[result.abstention_reason] : result.answer}</p></div>
      </div> : <>
        <p className="answer-text" lang={result.language}>{splitCitations(result.answer ?? '').map((part, index) => {
          const cite = /^\[\d+\]$/.test(part) ? citations.get(Number(part.slice(1, -1))) : undefined
          return cite ? <button className="citation-chip" key={index} type="button" onClick={() => openCitation(cite.index)}
            aria-controls={'cited-evidence-' + cite.index} title={cite.filename}>{part}</button> : part
        })}</p>
        <p className={'verification ' + (result.citation_verified ? 'valid' : 'unverified')}>
          {result.citation_verified ? <BadgeCheck size={15} /> : <CircleAlert size={15} />}
          {result.citation_verified ? copy.verified : copy.notVerified}
        </p>
      </>}
      <Timing latency={result.latency} copy={copy} />
      {result.citations.length > 0 && <section className="evidence-list">
        <h3 className="section-label"><BookOpenText size={15} />{copy.evidence}</h3>
        {result.citations.map((cite) => {
          const chunk = result.chunks.find((item) => item.chunk_id === cite.chunk_id)
          return <details key={cite.index} className="evidence" id={'cited-evidence-' + cite.index}>
            <summary>
              <Badge tone="sky">[{cite.index}]</Badge>
              <span className="evidence-title"><strong>{cite.filename}</strong><SourceLocation source={cite} copy={copy} /></span>
              <ChevronDown size={17} className="expand-icon" />
            </summary>
            <div className="evidence-content">
              <blockquote>{cite.snippet}</blockquote>
              <div className="chips">
                <Badge>{copy.score}: {score(cite.score)}</Badge>
                {chunk?.keyword_score != null && <Badge tone="amber">{copy.keywordScore}: {score(chunk.keyword_score)}</Badge>}
                {chunk?.vector_score != null && <Badge tone="sky">{copy.vectorScore}: {score(chunk.vector_score)}</Badge>}
              </div>
            </div>
          </details>
        })}
      </section>}
    </div>}
  </section>
}

export function Ask({ copy }: { copy: Labels }) {
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState<Mode>('hybrid')
  const [options, setOptions] = useState(defaultSearch)
  const [result, setResult] = useState<QueryResult | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!query.trim() || pending) return
    setPending(true)
    setError(null)
    setResult(null)
    try {
      setResult(await post<QueryResult>('/query', { ...options, query: query.trim(), mode, generate: true }))
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : '')
    } finally {
      setPending(false)
    }
  }

  return <div className="ask-grid">
    <section className="panel">
      <header className="panel-heading"><span className="panel-icon"><ScanSearch size={18} /></span><h2>{copy.question}</h2><Badge tone="amber">RAG</Badge></header>
      <form className="composer" onSubmit={submit}>
        <textarea value={query} onChange={(event) => setQuery(event.target.value)} rows={4}
          aria-label={copy.question} placeholder={copy.queryPlaceholder} />
        <SearchFields copy={copy} options={options} setOptions={setOptions} mode={mode} setMode={setMode} />
        <button type="submit" className="button primary" disabled={pending || !query.trim()}>
          {pending ? <Busy>{copy.asking}</Busy> : <><Sparkles size={17} />{copy.ask}<ArrowRight size={16} className="ml-auto" /></>}
        </button>
        {error !== null && <ErrorLine>{error || copy.error}</ErrorLine>}
      </form>
      <div className="examples">
        <h3 className="section-label"><ArrowDownRight size={15} />{copy.examples}</h3>
        <div className="chips">{examples.map((question, index) =>
          <button key={question} className="example-chip" type="button" onClick={() => setQuery(question)} title={question}>{copy.exampleLabels[index]}</button>
        )}</div>
      </div>
    </section>
    <ResponsePanel copy={copy} result={result} pending={pending} />
  </div>
}

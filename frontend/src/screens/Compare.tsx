import { ArrowRight, Braces, GitCompareArrows, Layers3, ScanSearch, Timer, Waypoints } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { ApiError, post } from '../api'
import type { Labels } from '../i18n'
import type { Comparison, Mode, QueryResult } from '../types'
import { Badge, Busy, defaultSearch, duration, Empty, ErrorLine, modes, score, SearchFields, SourceLocation } from '../ui'

const modeVisuals = {
  keyword: { icon: Braces, tone: 'amber' },
  vector: { icon: Waypoints, tone: 'sky' },
  hybrid: { icon: Layers3, tone: 'green' },
} as const

function ResultColumn({ mode, result, copy }: { mode: Mode; result: QueryResult; copy: Labels }) {
  const { icon: Icon, tone } = modeVisuals[mode]
  return <section className={'panel mode-panel mode-' + tone}>
    <header className="panel-heading">
      <span className={'panel-icon ' + tone}><Icon size={18} /></span><h2>{copy.mode[mode]}</h2>
      <Badge tone={tone}><Timer size={13} />{duration(result.latency.retrieval_ms)}</Badge>
    </header>
    <div className="mode-body">
      {result.chunks.length === 0 ? <p className="muted text-sm p-4">{copy.noResults}</p> : <ol className="rank-list">
        {result.chunks.map((chunk, index) => <li key={chunk.chunk_id} className="rank-card">
          <details>
            <summary>
              <span className="rank-number" aria-label={copy.rank + ' ' + (index + 1)}>{String(index + 1).padStart(2, '0')}</span>
              <span className="rank-title"><strong>{chunk.filename}</strong><SourceLocation source={chunk} copy={copy} /></span>
            </summary>
            <blockquote>{chunk.content}</blockquote>
          </details>
          <dl className="score-grid">
            <div><dt>{copy.score}</dt><dd>{score(chunk.score)}</dd></div>
            <div><dt>keyword_score</dt><dd>{score(chunk.keyword_score)}</dd></div>
            <div><dt>vector_score</dt><dd>{score(chunk.vector_score)}</dd></div>
          </dl>
          {chunk.matched_codes.length > 0 && <div className="chips mt-3" aria-label={copy.matchedCodes}>
            {chunk.matched_codes.map((code) => <Badge key={code} tone="amber">{code}</Badge>)}
          </div>}
        </li>)}
      </ol>}
    </div>
  </section>
}

export function Compare({ copy }: { copy: Labels }) {
  const [query, setQuery] = useState('')
  const [options, setOptions] = useState(defaultSearch)
  const [result, setResult] = useState<Comparison | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!query.trim() || pending) return
    setPending(true)
    setResult(null)
    setError(null)
    try {
      setResult(await post<Comparison>('/compare', { ...options, query: query.trim(), generate: false }))
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : '')
    } finally {
      setPending(false)
    }
  }
  return <div className="stack">
    <section className="panel">
      <header className="panel-heading"><span className="panel-icon"><GitCompareArrows size={18} /></span><h2>{copy.question}</h2></header>
      <form className="composer compare-composer" onSubmit={submit}>
        <textarea rows={2} aria-label={copy.question} placeholder={copy.comparePlaceholder} value={query} onChange={(event) => setQuery(event.target.value)} />
        <SearchFields copy={copy} options={options} setOptions={setOptions} />
        <button type="submit" className="button primary" disabled={pending || !query.trim()}>
          {pending ? <Busy>{copy.comparing}</Busy> : <><ScanSearch size={17} />{copy.compare}<ArrowRight size={16} className="ml-auto" /></>}
        </button>
        {error !== null && <ErrorLine>{error || copy.error}</ErrorLine>}
      </form>
    </section>
    {result ? <>
      <div className="overlap"><Badge tone="green">{result.document_overlap.all_three}</Badge> {copy.overlap}</div>
      <div className="mode-grid">{modes.map((mode) => <ResultColumn key={mode} mode={mode} result={result.results[mode]} copy={copy} />)}</div>
    </> : !pending && <section className="panel"><Empty icon={<GitCompareArrows size={27} />} title={copy.compareEmpty} /></section>}
  </div>
}

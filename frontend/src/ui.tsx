import { AlertTriangle, ChevronDown, LoaderCircle } from 'lucide-react'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { api } from './api'
import type { Labels } from './i18n'
import type { DocType, Language, Latency, Location, Mode, SearchOptions } from './types'

export const modes = ['keyword', 'vector', 'hybrid'] as const
const docTypes = ['tds', 'procedure', 'work_instruction', 'sop', 'other'] as const
export const defaultSearch: SearchOptions = { top_k: 5, filters: { language: null, doc_type: null } }
export const duration = (value: number | null | undefined) => value == null ? '—' : value.toFixed(1) + ' ms'
export const score = (value: number | null | undefined) => value == null ? '—' : value.toFixed(4)
export const percent = (value: number | null | undefined) => value == null ? '—' : Math.round(value * 1000) / 10 + '%'

export function useResource<T>(path: string, interval = 0) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState(false)
  const [pending, setPending] = useState(true)
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision((value) => value + 1), [])

  useEffect(() => {
    let controller: AbortController | undefined
    const load = () => {
      controller?.abort()
      const request = new AbortController()
      controller = request
      api<T>(path, { signal: request.signal })
        .then((value) => { if (!request.signal.aborted) { setData(value); setError(false) } })
        .catch(() => { if (!request.signal.aborted) setError(true) })
        .finally(() => { if (!request.signal.aborted) setPending(false) })
    }
    load()
    const timer = interval ? window.setInterval(load, interval) : undefined
    return () => { controller?.abort(); window.clearInterval(timer) }
  }, [path, interval, revision])

  return { data, error, pending, refresh }
}

export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'amber' | 'sky' | 'green' }) {
  return <span className={'badge tone-' + tone}>{children}</span>
}

export function ErrorLine({ children }: { children: ReactNode }) {
  return <div className="error-line" role="alert"><AlertTriangle size={17} className="shrink-0" />{children}</div>
}

export function Busy({ children }: { children: ReactNode }) {
  return <span className="inline-flex items-center gap-2" role="status"><LoaderCircle size={17} className="animate-spin shrink-0" />{children}</span>
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return <div className="empty-state">
    <div className="empty-icon">{icon}</div>
    <p className="empty-title">{title}</p>
    {children && <div className="muted text-sm leading-relaxed">{children}</div>}
  </div>
}

export function SelectField({ label, children, value, onChange }: {
  label: string; children: ReactNode; value: string | number; onChange: (value: string) => void
}) {
  return <label className="field">
    <span>{label}</span>
    <span className="select-wrap">
      <select value={value} onChange={(event) => onChange(event.target.value)}>{children}</select>
      <ChevronDown size={13} aria-hidden="true" />
    </span>
  </label>
}

export function SearchFields({ copy, options, setOptions, mode, setMode }: {
  copy: Labels; options: SearchOptions; setOptions: (options: SearchOptions) => void
  mode?: Mode; setMode?: (mode: Mode) => void
}) {
  return <div className={'field-grid' + (mode ? ' with-mode' : '')}>
    {mode && setMode && <SelectField label={copy.retrievalMode} value={mode} onChange={(value) => setMode(value as Mode)}>
      {(['hybrid', 'keyword', 'vector'] as const).map((entry) => <option key={entry} value={entry}>{copy.mode[entry]}</option>)}
    </SelectField>}
    <SelectField label={copy.language} value={options.filters.language ?? ''} onChange={(value) => setOptions({
      ...options, filters: { ...options.filters, language: value ? value as Language : null },
    })}>
      <option value="">{copy.all}</option><option value="tr">TR</option><option value="en">EN</option>
    </SelectField>
    <SelectField label={copy.docType} value={options.filters.doc_type ?? ''} onChange={(value) => setOptions({
      ...options, filters: { ...options.filters, doc_type: value ? value as DocType : null },
    })}>
      <option value="">{copy.all}</option>{docTypes.map((entry) => <option key={entry} value={entry}>{copy.types[entry]}</option>)}
    </SelectField>
    <SelectField label={copy.count} value={options.top_k} onChange={(value) => setOptions({ ...options, top_k: Number(value) })}>
      {[3, 5, 8, 10].map((k) => <option key={k} value={k}>{k}</option>)}
    </SelectField>
  </div>
}

export function Timing({ latency, copy }: { latency: Latency; copy: Labels }) {
  return <dl className="timing">
    {([
      [copy.retrieve, latency.retrieval_ms], [copy.generate, latency.generation_ms], [copy.total, latency.total_ms],
    ] as const).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{duration(value)}</dd></div>)}
  </dl>
}

export function SourceLocation({ source, copy }: { source: Location; copy: Labels }) {
  return <span className="source-location">
    {source.page_number != null && <Badge tone="sky">{copy.page} {source.page_number}</Badge>}
    {source.section_title && <span className="muted">{source.section_title}</span>}
  </span>
}

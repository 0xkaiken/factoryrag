import { ChartNoAxesCombined, ClipboardList, FlaskConical, RefreshCw, Terminal } from 'lucide-react'
import { useState } from 'react'
import type { Labels } from '../i18n'
import type { Benchmark, Category, Language, Mode, ModeSummary } from '../types'
import { Badge, Busy, duration, Empty, ErrorLine, modes, percent, SelectField, useResource } from '../ui'

const categories = ['exact_code_standard', 'semantic_paraphrase', 'cross_lingual', 'unanswerable'] as const
const tones = { keyword: 'amber', vector: 'sky', hybrid: 'green' } as const
type AvailableBenchmark = Extract<Benchmark, { available: true }>
const mrr = (value: number | null) => value != null ? value.toFixed(3) : '—'

function Overall({ data, copy }: { data: AvailableBenchmark; copy: Labels }) {
  const metrics: [string, (row: ModeSummary) => string][] = [
    ['Hit@1', (row) => percent(row.hit_at_1)], ['Hit@3', (row) => percent(row.hit_at_3)],
    ['MRR', (row) => mrr(row.mrr)], [copy.locationMatch, (row) => percent(row.location_hit_at_3)],
    [copy.citationAccuracy, (row) => percent(row.citation_accuracy)],
    [copy.abstentionAccuracy, (row) => percent(row.abstention_accuracy)],
    [copy.retrieve + ' p50', (row) => duration(row.retrieval_latency_ms.p50)],
    [copy.retrieve + ' p95', (row) => duration(row.retrieval_latency_ms.p95)],
  ]
  return <section className="panel">
    <header className="panel-heading"><span className="panel-icon"><ChartNoAxesCombined size={18} /></span><h2>{copy.overall}</h2></header>
    <div className="panel-body stack">
      <div className="mode-grid">
        {modes.map((mode) => {
          const result = data.summary[mode]
          return <article key={mode} className={'kpi-card mode-' + tones[mode]}>
            <h3>{copy.mode[mode]}</h3>
            <dl>
              <div><dt>Hit@1</dt><dd>{percent(result.hit_at_1)}</dd></div>
              <div><dt>MRR</dt><dd>{mrr(result.mrr)}</dd></div>
              <div><dt>p95</dt><dd>{duration(result.retrieval_latency_ms.p95)}</dd></div>
            </dl>
          </article>
        })}
      </div>
      <div className="table-wrap">
        <table>
          <thead><tr><th scope="col">{copy.metric}</th>{modes.map((mode) => <th key={mode} scope="col">{copy.mode[mode]}</th>)}</tr></thead>
          <tbody>{metrics.map(([label, value]) => <tr key={label}>
            <th scope="row">{label}</th>{modes.map((mode) => <td className="mono" key={mode}>{value(data.summary[mode])}</td>)}
          </tr>)}</tbody>
        </table>
      </div>
      {!data.metadata.with_llm && <p className="muted text-sm">{copy.benchmarkLlm}</p>}
    </div>
  </section>
}

function CategoryBars({ data, copy }: { data: AvailableBenchmark; copy: Labels }) {
  return <section className="panel">
    <header className="panel-heading"><span className="panel-icon sky"><ChartNoAxesCombined size={18} /></span><h2>{copy.breakdown}</h2></header>
    <div className="panel-body category-grid">
      {categories.map((category) => <article className="category-card" key={category}>
        <h3>{copy.category[category]}</h3>
        <p className="muted mono text-xs">{category === 'unanswerable' ? copy.refusal : 'Hit@3'}</p>
        {modes.map((mode) => {
          const result = data.categories[mode][category]
          const value = category === 'unanswerable' ? result.unanswerable_refusal_rate : result.hit_at_3
          return <div className="bar-row" key={mode}>
            <div><span>{copy.mode[mode]}</span><strong className="mono">{percent(value)}</strong></div>
            <div className="bar-track" aria-hidden="true"><span className={'bar-fill fill-' + tones[mode]}
              style={{ width: Math.max(0, Math.min(1, value ?? 0)) * 100 + '%' }} /></div>
          </div>
        })}
      </article>)}
    </div>
  </section>
}

function QuestionTable({ data, copy }: { data: AvailableBenchmark; copy: Labels }) {
  const [mode, setMode] = useState<Mode>('hybrid')
  const [category, setCategory] = useState<Category | ''>('')
  const [language, setLanguage] = useState<Language | ''>('')
  const [search, setSearch] = useState('')
  const query = search.trim().toLocaleLowerCase()
  const rows = data.per_question[mode].filter((row) =>
    (!category || row.category === category) && (!language || row.language === language) &&
    (!query || [row.query, row.id, row.expected_doc ?? ''].some((value) => value.toLocaleLowerCase().includes(query))),
  )
  return <section className="panel">
    <header className="panel-heading"><span className="panel-icon sky"><ClipboardList size={18} /></span><h2>{copy.questionResults}</h2><Badge>{rows.length} / {data.per_question[mode].length}</Badge></header>
    <div className="panel-body stack">
      <div className="benchmark-filters">
        <SelectField label={copy.retrievalMode} value={mode} onChange={(value) => setMode(value as Mode)}>
          {modes.map((entry) => <option key={entry} value={entry}>{copy.mode[entry]}</option>)}
        </SelectField>
        <SelectField label={copy.categoryLabel} value={category} onChange={(value) => setCategory(value as Category | '')}>
          <option value="">{copy.all}</option>
          {categories.map((entry) => <option key={entry} value={entry}>{copy.category[entry]}</option>)}
        </SelectField>
        <SelectField label={copy.language} value={language} onChange={(value) => setLanguage(value as Language | '')}>
          <option value="">{copy.all}</option><option value="tr">TR</option><option value="en">EN</option>
        </SelectField>
        <label className="field"><span>{copy.question}</span><input type="search" placeholder={copy.filterQuestions} value={search} onChange={(event) => setSearch(event.target.value)} /></label>
      </div>
      {rows.length > 0 ? <div className="table-wrap">
        <table className="questions-table">
          <thead><tr>
            {[copy.question, copy.expected, copy.rankMatch, copy.locationMatch, copy.outcome, copy.latency].map((label) => <th key={label} scope="col">{label}</th>)}
          </tr></thead>
          <tbody>{rows.map((row) => <tr key={row.id}>
            <td><div className="chips mb-2"><Badge tone="sky">{row.language.toUpperCase()}</Badge><Badge>{copy.category[row.category]}</Badge></div>{row.query}</td>
            <td className="mono">{row.expected_doc ?? '—'}{row.expected_page != null && <><br /><span className="muted">{copy.page} {row.expected_page}</span></>}</td>
            <td className="mono">{row.scores.hit_at_3 ?? '—'}</td>
            <td className="mono">{row.scores.location_hit_at_3 ?? '—'}</td>
            <td><Badge tone={row.abstained === row.expected_abstention ? 'green' : 'amber'}>{row.abstained ? copy.refused : copy.responded}</Badge></td>
            <td className="mono whitespace-nowrap">{duration(row.latency_ms.retrieval_ms)}</td>
          </tr>)}</tbody>
        </table>
      </div> : <p className="muted text-sm">{copy.noQuestionMatch}</p>}
    </div>
  </section>
}

export function BenchmarkScreen({ copy, language }: { copy: Labels; language: Language }) {
  const resource = useResource<Benchmark>('/eval/latest')
  const data = resource.data
  return <div className="stack">
    <section className="panel">
      <header className="panel-heading">
        <span className="panel-icon"><FlaskConical size={18} /></span><h2>{copy.benchmarkRun}</h2>
        <button type="button" className="button secondary small" onClick={resource.refresh}><RefreshCw size={15} />{copy.refresh}</button>
      </header>
      {resource.pending ? <div className="panel-body"><Busy>{copy.loading}</Busy></div> : resource.error ? (
        <div className="panel-body"><ErrorLine>{copy.error}</ErrorLine></div>
      ) : data?.available ? (
        <div className="panel-body chips">
          <Badge tone="green">{data.metadata.with_llm ? copy.withLlm : copy.retrievalOnly}</Badge>
          <Badge>{data.metadata.embedding_model}</Badge>
          {data.metadata.with_llm && <Badge>{data.metadata.chat_model}</Badge>}
          <Badge>{new Date(data.metadata.timestamp).toLocaleString(language === 'tr' ? 'tr-TR' : 'en-US')}</Badge>
        </div>
      ) : <Empty icon={<Terminal size={28} />} title={copy.benchmarkEmpty}>
        <p>{copy.benchmarkHint}</p>
        <div className="chips justify-center mt-3"><Badge>fabrikarag ingest</Badge><Badge tone="amber">fabrikarag eval</Badge></div>
        <p className="mt-3">{copy.benchmarkLlm}</p>
      </Empty>}
    </section>
    {!resource.error && data?.available && <>
      <Overall data={data} copy={copy} /><CategoryBars data={data} copy={copy} /><QuestionTable data={data} copy={copy} />
    </>}
  </div>
}

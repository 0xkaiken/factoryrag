import { Activity, ArrowUpRight, ChartNoAxesCombined, ChevronDown, Database, Factory, Files, GitCompareArrows, Layers3, ScanSearch } from 'lucide-react'
import { useEffect, useState } from 'react'
import { words, type Labels } from './i18n'
import { Ask } from './screens/Ask'
import { Compare } from './screens/Compare'
import { Documents } from './screens/Documents'
import { BenchmarkScreen } from './screens/Benchmark'
import type { Health, Language } from './types'
import { Badge, useResource } from './ui'

const icons = [ScanSearch, GitCompareArrows, Files, ChartNoAxesCombined]

function readLanguage(): Language {
  try { return localStorage.getItem('fabrikarag-language') === 'en' ? 'en' : 'tr' }
  catch { return 'tr' }
}

function HealthControl({ health, pending, error, copy }: {
  health: Health | null; pending: boolean; error: boolean; copy: Labels
}) {
  const label = error ? copy.offline : pending ? copy.checking : health?.status === 'ok' ? copy.systemOnline : copy.degraded
  const state = error ? 'down' : pending ? 'waiting' : health?.status === 'ok' ? 'up' : 'waiting'
  return <details className="health-menu">
    <summary className="health-toggle"><span className={'status-dot ' + state} />{label}<ChevronDown size={13} /></summary>
    <div className="health-details">
      <dl className="grid gap-2">
        {([['PostgreSQL', health?.database], ['pgvector', health?.pgvector], ['Ollama', health?.ollama]] as const).map(([name, up]) =>
          <div key={name} className="flex items-center justify-between gap-5">
            <dt>{name}</dt><dd><Badge tone={up ? 'green' : 'neutral'}>{up == null ? '—' : up ? copy.ready : copy.down}</Badge></dd>
          </div>
        )}
      </dl>
      {health && health.models.length > 0 && <div className="health-models">
        <p className="muted text-xs">{copy.models}</p><div className="chips">{health.models.map((model) => <Badge key={model}>{model}</Badge>)}</div>
      </div>}
    </div>
  </details>
}

export function App() {
  const [language, setLanguage] = useState<Language>(readLanguage)
  const [active, setActive] = useState(0)
  const [visited, setVisited] = useState([0])
  const health = useResource<Health>('/health', 15_000)
  const live = health.error ? null : health.data
  const copy = words[language]
  const [eyebrow, title, description] = copy.hero[active]

  useEffect(() => {
    document.documentElement.lang = language
    try { localStorage.setItem('fabrikarag-language', language) } catch { /* storage can be unavailable */ }
  }, [language])

  function open(index: number) {
    setActive(index)
    setVisited((previous) => previous.includes(index) ? previous : [...previous, index])
  }

  return <div className="app">
    <header className="topbar">
      <div className="frame topbar-inner">
        <button type="button" className="brand" onClick={() => open(0)}>
          <span className="brand-icon"><Factory size={23} strokeWidth={1.8} /></span>
          <span><span className="brand-name">Fabrika<span>RAG</span></span><span className="brand-caption">{copy.product}</span></span>
        </button>
        <div className="topbar-controls">
          <HealthControl health={live} pending={health.pending} error={health.error} copy={copy} />
          <div className="language-switch" role="group" aria-label={copy.language}>
            {(['tr', 'en'] as const).map((entry) => <button key={entry} type="button" aria-pressed={language === entry} onClick={() => setLanguage(entry)}>{entry.toUpperCase()}</button>)}
          </div>
        </div>
      </div>
    </header>

    <main className="frame main-frame">
      <div className="hero">
        <div className="hero-content">
          <p className="eyebrow"><span />{eyebrow}</p>
          <h1>{title}</h1>
          <p className="hero-description">{description}</p>
        </div>
        <div className="hero-status">
          <div className="hero-status-header"><Activity size={14} />{copy.local}<ArrowUpRight size={14} className="ml-auto" /></div>
          <div className="hero-numbers">
            <div><span><Database size={13} />{copy.docs}</span><strong>{live?.document_count ?? '—'}</strong></div>
            <div><span><Layers3 size={13} />{copy.chunks}</span><strong>{live?.chunk_count ?? '—'}</strong></div>
          </div>
        </div>
      </div>

      <nav className="tabs" aria-label="FabrikaRAG">
        {icons.map((Icon, index) => <button key={index} type="button" aria-current={active === index ? 'page' : undefined} onClick={() => open(index)}>
          <Icon size={17} />{copy.nav[index]}
        </button>)}
      </nav>

      <div className="workspace">
        {visited.includes(0) && <div hidden={active !== 0}><Ask copy={copy} /></div>}
        {visited.includes(1) && <div hidden={active !== 1}><Compare copy={copy} /></div>}
        {visited.includes(2) && <div hidden={active !== 2}><Documents copy={copy} onIndexChange={health.refresh} /></div>}
        {visited.includes(3) && <div hidden={active !== 3}><BenchmarkScreen copy={copy} language={language} /></div>}
      </div>
      <footer className="footer"><span>FabrikaRAG</span><span>pgvector / Ollama / TR + EN</span></footer>
    </main>
  </div>
}

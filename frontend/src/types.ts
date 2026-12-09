export type Language = 'tr' | 'en'
export type Mode = 'keyword' | 'vector' | 'hybrid'
export type DocType = 'tds' | 'procedure' | 'work_instruction' | 'sop' | 'other'
export type Category = 'exact_code_standard' | 'semantic_paraphrase' | 'cross_lingual' | 'unanswerable'
export type AbstentionReason = 'no_chunks_retrieved' | 'unknown_code_or_standard' | 'low_evidence_score' | 'insufficient_evidence'

export interface Health {
  status: string
  database: boolean
  pgvector: boolean
  ollama: boolean
  models: string[]
  document_count: number | null
  chunk_count: number | null
}

export interface SearchOptions {
  top_k: number
  filters: { language: Language | null; doc_type: DocType | null }
}

export interface Location {
  filename: string
  page_number: number | null
  section_title: string | null
}

export interface Chunk extends Location {
  chunk_id: number
  document_id: number
  title: string
  content: string
  score: number
  keyword_score: number | null
  vector_score: number | null
  matched_codes: string[]
}

export interface Citation extends Location {
  index: number
  chunk_id: number
  score: number
  snippet: string
}

export interface Latency {
  retrieval_ms: number
  generation_ms: number
  total_ms: number
}

export interface QueryResult {
  query: string
  mode: Mode
  language: Language
  answer: string | null
  abstained: boolean
  abstention_reason: AbstentionReason | null
  citations: Citation[]
  citation_verified: boolean
  chunks: Chunk[]
  latency: Latency
}

export interface Comparison {
  query: string
  top_k: number
  results: Record<Mode, QueryResult>
  document_overlap: Record<string, number>
}

export interface DocumentInfo {
  id: number
  filename: string
  title: string
  doc_type: DocType
  language: Language
  file_format: string
  page_count: number | null
  chunk_count: number
  product_codes: string[]
  standards: string[]
}

export interface IngestResult {
  document_id: number
  filename: string
  chunk_count: number
  skipped: boolean
}

export interface ReindexResult {
  documents: IngestResult[]
  failures?: { filename: string; error: string; ocr_max_pages?: number }[]
}

export interface ModeSummary {
  question_count: number
  hit_at_1: number | null
  hit_at_3: number | null
  mrr: number | null
  location_hit_at_3: number | null
  citation_accuracy?: number | null
  abstention_accuracy: number | null
  unanswerable_refusal_rate: number | null
  retrieval_latency_ms: { n: number; mean: number | null; p50: number | null; p95: number | null }
}

export interface BenchmarkQuestion {
  id: string
  category: Category
  language: Language
  query: string
  expected_doc: string | null
  expected_page: number | null
  expected_abstention: boolean
  abstained: boolean
  latency_ms: Latency
  scores: Partial<Record<'hit_at_1' | 'hit_at_3' | 'location_hit_at_3' | 'citation_accuracy', number>>
  chunks: Location[]
}

export type Benchmark = { available: false } | {
  available: true
  metadata: {
    timestamp: string
    question_count: number
    top_k: number
    with_llm: boolean
    embedding_model: string
    chat_model: string
  }
  summary: Record<Mode, ModeSummary>
  categories: Record<Mode, Record<Category, ModeSummary>>
  per_question: Record<Mode, BenchmarkQuestion[]>
}

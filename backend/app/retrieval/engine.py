import re
from collections.abc import Sequence
from enum import StrEnum
from math import isfinite

from pgvector import Vector
from psycopg import Connection
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from backend.app.config import Settings
from backend.app.embeddings.provider import EmbeddingProvider
from backend.app.ingestion.parsers import extract_identifiers
from backend.app.retrieval.reranker import CrossEncoderReranker, Reranker


class RetrievalMode(StrEnum):
    KEYWORD = "keyword"
    VECTOR = "vector"
    HYBRID = "hybrid"


class RetrievalFilter(BaseModel):
    language: str | None = None
    doc_type: str | None = None
    document_ids: list[int] | None = None


class RetrievedChunk(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    title: str
    doc_type: str
    language: str
    page_number: int | None = None
    section_title: str | None = None
    is_table: bool = False
    content: str
    contextual_text: str
    score: float
    keyword_score: float | None = None
    vector_score: float | None = None
    keyword_rank: int | None = None
    vector_rank: int | None = None
    matched_codes: list[str] = Field(default_factory=list)
    product_codes: list[str] = Field(default_factory=list)
    standards: list[str] = Field(default_factory=list)


def extract_query_codes(query: str) -> list[str]:
    products, standards = extract_identifiers(query)
    return products + standards


def fuse_rrf(
    keyword_results: Sequence[RetrievedChunk],
    vector_results: Sequence[RetrievedChunk],
    *,
    top_k: int | None = None,
    rrf_k: int = 60,
    keyword_weight: float = 0.45,
    vector_weight: float = 0.55,
    query_codes: Sequence[str] = (),
) -> list[RetrievedChunk]:
    keyword = {
        hit.chunk_id: (rank, hit) for rank, hit in enumerate(keyword_results, start=1)
    }
    vector = {
        hit.chunk_id: (rank, hit) for rank, hit in enumerate(vector_results, start=1)
    }
    codes = set(query_codes)
    fused = []
    for chunk_id in keyword.keys() | vector.keys():
        kr, kh = keyword.get(chunk_id, (None, None))
        vr, vh = vector.get(chunk_id, (None, None))
        source = kh if kh is not None else vh
        matches = sorted(
            codes.intersection(
                (kh.matched_codes if kh else []) + (vh.matched_codes if vh else [])
            )
        )
        score = (keyword_weight / (rrf_k + kr) if kr else 0) + (
            vector_weight / (rrf_k + vr) if vr else 0
        )
        if codes:
            score += (
                0.1
                * (keyword_weight + vector_weight)
                / (rrf_k + 1)
                * len(matches)
                / len(codes)
            )
        fused.append(
            source.model_copy(
                update={
                    "score": score,
                    "keyword_rank": kr,
                    "vector_rank": vr,
                    "keyword_score": kh.keyword_score if kh else source.keyword_score,
                    "vector_score": vh.vector_score if vh else source.vector_score,
                    "matched_codes": matches,
                }
            )
        )
    return sorted(fused, key=lambda hit: (-hit.score, hit.chunk_id))[:top_k]


_STOP_WORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "be",
        "can",
        "for",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "to",
        "what",
        "which",
        "with",
        "acaba",
        "bir",
        "bu",
        "da",
        "de",
        "göre",
        "hangi",
        "ile",
        "için",
        "mi",
        "nasıl",
        "ne",
        "nedir",
        "ve",
        "veya",
    ]
)


def _terms(query: str) -> list[str]:
    tokens = re.findall(r"[^\W_]+", query.replace("İ", "i").lower())
    return list(dict.fromkeys(token for token in tokens if token not in _STOP_WORDS))


def _exact_pattern(code: str) -> str:
    pattern = (
        code.replace("-", "[-‐‑–−]").replace(" ", "[[:space:]]+").replace(".", r"\.")
    )
    if re.fullmatch(r"AS\d+", code):
        pattern = "AS[[:space:]]*" + code[2:]
    return "(^|[^[:alnum:]_/-])" + pattern + "($|[^[:alnum:]_/-])"


_COLUMNS = """
    c.id AS chunk_id, c.document_id, d.filename, d.title, d.doc_type, d.language,
    c.page_number, c.section_title, c.is_table, c.content, c.contextual_text,
    d.product_codes, d.standards
"""
_FILTERS = """
    (%(language)s::text IS NULL OR d.language = %(language)s)
    AND (%(doc_type)s::text IS NULL OR d.doc_type = %(doc_type)s)
    AND (%(document_ids)s::bigint[] IS NULL OR c.document_id = ANY(%(document_ids)s))
"""
_LEXICAL_ARGS = """
    lex AS (SELECT to_tsquery('simple', nullif(%(tsquery)s, '')) AS query),
    codes AS (SELECT * FROM unnest(%(codes)s::text[], %(patterns)s::text[]) AS p(code, pattern))
"""
_MATCHES = """
    CROSS JOIN LATERAL (
        SELECT
            coalesce(array_agg(code ORDER BY code) FILTER (WHERE local_match OR metadata_match),
                     ARRAY[]::text[]) AS matched_codes,
            count(*) FILTER (WHERE local_match) AS local_count,
            count(*) FILTER (WHERE metadata_match AND NOT local_match) AS metadata_count
        FROM (
            SELECT code, (c.content ~* pattern OR coalesce(c.section_title ~* pattern, false))
                AS local_match,
                (code = ANY(d.product_codes) OR code = ANY(d.standards)) AS metadata_match
            FROM codes
        ) AS evidence
    ) AS exact
"""
_FUZZY_SCORE = """
    CROSS JOIN LATERAL (
        SELECT coalesce(max(word_similarity(term, c.content)), 0) AS similarity
        FROM unnest(%(fuzzy_terms)s::text[]) AS terms(term)
    ) AS fuzzy
"""
_KEYWORD_SCORE = """
    (coalesce(ts_rank_cd(c.tsv, lex.query), 0) +
     CASE WHEN fuzzy.similarity >= 0.6 THEN 0.12 * fuzzy.similarity ELSE 0 END +
     1.0 * exact.local_count + 0.25 * exact.metadata_count)
"""
_HYBRID_COSINE_TIE_MARGIN = 0.01

_KEYWORD_SQL = f"""
    WITH {_LEXICAL_ARGS}, ranked AS MATERIALIZED (
        SELECT {_COLUMNS}, exact.matched_codes, {_KEYWORD_SCORE} AS score
        FROM chunks c JOIN documents d ON d.id = c.document_id
        CROSS JOIN lex {_MATCHES} {_FUZZY_SCORE}
        WHERE {_FILTERS} AND (
            c.tsv @@ lex.query OR cardinality(exact.matched_codes) > 0
            OR (NOT %(hybrid)s AND fuzzy.similarity >= 0.6)
        )
        ORDER BY score DESC, c.id
        LIMIT %(limit)s
    )
    SELECT ranked.*, 1 - (c.embedding <=> %(vector)s::vector) AS vector_score
    FROM ranked JOIN chunks c ON c.id = ranked.chunk_id
    WHERE %(vector_floor)s::float8 IS NULL OR cardinality(ranked.matched_codes) > 0
        OR 1 - (c.embedding <=> %(vector)s::vector) >= %(vector_floor)s::float8
    ORDER BY ranked.score DESC, ranked.chunk_id
"""
_VECTOR_SQL = f"""
    WITH {_LEXICAL_ARGS}, nearest AS MATERIALIZED (
        SELECT chunks.id, chunks.embedding <=> %(vector)s::vector AS distance
        FROM chunks JOIN documents ON documents.id = chunks.document_id
        WHERE (%(language)s::text IS NULL OR documents.language = %(language)s)
            AND (%(doc_type)s::text IS NULL OR documents.doc_type = %(doc_type)s)
            AND (%(document_ids)s::bigint[] IS NULL OR chunks.document_id = ANY(%(document_ids)s))
        ORDER BY chunks.embedding <=> %(vector)s::vector
        LIMIT %(limit)s
    )
    SELECT {_COLUMNS}, exact.matched_codes, 1 - nearest.distance AS score,
        {_KEYWORD_SCORE} AS keyword_score
    FROM nearest JOIN chunks c ON c.id = nearest.id
    JOIN documents d ON d.id = c.document_id
    CROSS JOIN lex {_MATCHES} {_FUZZY_SCORE}
    ORDER BY nearest.distance, c.id
"""


class RetrievalEngine:
    def __init__(
        self,
        conn: Connection,
        embedder: EmbeddingProvider,
        settings: Settings | None = None,
        *,
        reranker: Reranker | None = None,
    ) -> None:
        self.conn = conn
        self.embedder = embedder
        self.settings = settings or Settings()
        self.reranker = reranker if reranker is not None else CrossEncoderReranker()

    def _parameters(
        self, query: str, top_k: int | None, filters: RetrievalFilter | None
    ) -> dict:
        limit = self.settings.retrieval_top_k if top_k is None else top_k
        if limit <= 0:
            raise ValueError("top_k must be positive")
        terms = _terms(query)
        codes = extract_query_codes(query)
        return {
            **(filters or RetrievalFilter()).model_dump(),
            "codes": codes,
            "patterns": [_exact_pattern(code) for code in codes],
            "tsquery": " | ".join(terms),
            "fuzzy_terms": [
                term for term in terms if len(term) >= 4 and term.isalpha()
            ],
            "limit": limit,
            "vector": None,
            "hybrid": False,
            "vector_floor": None,
        }

    def _query_vector(self, query: str) -> str:
        (vector,) = self.embedder.embed([query])
        if len(vector) != self.settings.embedding_dim:
            raise ValueError("Query embedding dimension does not match settings")
        return Vector(vector).to_text()

    def _run(self, statement: str, parameters: dict) -> list[dict]:
        with self.conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(statement, parameters)
            return cursor.fetchall()

    def _ranked(
        self, statement: str, parameters: dict, leg: str
    ) -> list[RetrievedChunk]:
        return [
            RetrievedChunk(**row, **{f"{leg}_score": row["score"], f"{leg}_rank": rank})
            for rank, row in enumerate(self._run(statement, parameters), start=1)
        ]

    def search_keyword(
        self,
        query: str,
        top_k: int | None = None,
        filters: RetrievalFilter | None = None,
    ) -> list[RetrievedChunk]:
        parameters = self._parameters(query, top_k, filters)
        if not (parameters["tsquery"] or parameters["codes"]):
            return []
        return self._ranked(_KEYWORD_SQL, parameters, "keyword")

    def search_vector(
        self,
        query: str,
        top_k: int | None = None,
        filters: RetrievalFilter | None = None,
    ) -> list[RetrievedChunk]:
        parameters = self._parameters(query, top_k, filters)
        if not query.strip():
            return []
        parameters["vector"] = self._query_vector(query)
        return self._ranked(_VECTOR_SQL, parameters, "vector")

    def search_hybrid(
        self,
        query: str,
        top_k: int | None = None,
        filters: RetrievalFilter | None = None,
    ) -> list[RetrievedChunk]:
        parameters = self._parameters(query, top_k, filters)
        if not query.strip():
            return []
        limit = parameters["limit"]
        pool_size = (
            self.settings.hybrid_rerank_candidates if self.settings.hybrid_rerank else 0
        )
        parameters["limit"] = max(limit * 4, 20, pool_size)
        parameters["vector"] = self._query_vector(query)
        vector = self._ranked(_VECTOR_SQL, parameters, "vector")
        parameters["hybrid"] = True
        if vector and self.settings.hybrid_vector_weight:
            # OR-based FTS may match generic terms; let it break semantic ties,
            # but keep exact identifiers eligible regardless of cosine distance.
            parameters["vector_floor"] = vector[0].score - _HYBRID_COSINE_TIE_MARGIN
        keyword = (
            self._ranked(_KEYWORD_SQL, parameters, "keyword")
            if parameters["tsquery"] or parameters["codes"]
            else []
        )
        fused = fuse_rrf(
            keyword,
            vector,
            top_k=max(limit, pool_size),
            rrf_k=self.settings.rrf_k,
            keyword_weight=self.settings.hybrid_keyword_weight,
            vector_weight=self.settings.hybrid_vector_weight,
            query_codes=parameters["codes"],
        )
        if pool_size and fused:
            pool = fused[:pool_size]
            scores = self.reranker.score(query, [hit.contextual_text for hit in pool])
            if len(scores) != len(pool) or not all(map(isfinite, scores)):
                raise ValueError("Reranker must return one finite score per candidate")
            leading = sorted(zip(scores, pool, strict=True), key=lambda pair: -pair[0])
            fused[:pool_size] = [hit for _, hit in leading]
        return fused[:limit]

    def search(
        self,
        query: str,
        mode: RetrievalMode = RetrievalMode.HYBRID,
        top_k: int | None = None,
        filters: RetrievalFilter | None = None,
    ) -> list[RetrievedChunk]:
        return {
            RetrievalMode.KEYWORD: self.search_keyword,
            RetrievalMode.VECTOR: self.search_vector,
            RetrievalMode.HYBRID: self.search_hybrid,
        }[mode](query, top_k, filters)

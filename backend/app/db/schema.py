from psycopg import Connection, connect, sql

from backend.app.config import Settings


def _create_schema(conn: Connection, embedding_dim: int) -> None:
    with conn.transaction(), conn.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('fabrikarag:schema'))")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                filename text NOT NULL UNIQUE,
                sha256 text NOT NULL UNIQUE,
                title text NOT NULL,
                doc_type text NOT NULL,
                language text NOT NULL,
                file_format text NOT NULL,
                page_count integer,
                product_codes text[] NOT NULL,
                standards text[] NOT NULL
            )
            """
        )
        cursor.execute(
            sql.SQL(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    chunk_index integer NOT NULL,
                    page_number integer,
                    section_title text,
                    is_table boolean NOT NULL,
                    content text NOT NULL,
                    contextual_text text NOT NULL,
                    embedding vector({dimension}) NOT NULL,
                    tsv tsvector GENERATED ALWAYS AS
                        (to_tsvector('simple'::regconfig, contextual_text)) STORED,
                    UNIQUE (document_id, chunk_index)
                )
                """
            ).format(dimension=sql.Literal(embedding_dim))
        )
        cursor.execute(
            """
            SELECT atttypmod FROM pg_attribute
            WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'
            """
        )
        if cursor.fetchone()[0] != embedding_dim:
            raise ValueError(
                "Existing chunks table uses a different embedding dimension"
            )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw "
            "ON chunks USING hnsw (embedding vector_cosine_ops)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS chunks_content_trgm "
            "ON chunks USING gin (content gin_trgm_ops)"
        )


def init_db(
    conn: Connection | None = None, *, settings: Settings | None = None
) -> None:
    settings = settings or Settings()
    if conn is None:
        with connect(settings.database_url) as connection:
            _create_schema(connection, settings.embedding_dim)
    else:
        _create_schema(conn, settings.embedding_dim)

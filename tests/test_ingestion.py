import json
import math
import os
from pathlib import Path
from unittest.mock import Mock, call

import httpx
import pytest
from pydantic import ValidationError

from backend.app.config import Settings
from backend.app.embeddings.provider import (
    HashEmbeddingProvider,
    OllamaEmbeddingProvider,
)
from backend.app.ingestion import parsers
from backend.app.ingestion.chunker import chunk_document
from backend.app.ingestion.parsers import (
    ParsedDocument,
    ParsedSegment,
    extract_identifiers,
    parse_document,
)

CORPUS = Path(__file__).resolve().parents[1] / "data" / "documents"
SCAN = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"


def test_ul94_classes_are_not_part_identifiers():
    assert extract_identifiers("PA66-GF30-BK: HB, v‑0, V-1, V-2, V-20, or UL 94 V-0?") == (
        ["PA66-GF30-BK", "V-20"],
        ["UL 94 V-0"],
    )


@pytest.mark.parametrize(
    ("text", "products", "standards"),
    [
        ("What is the pressure limit for valve model V-2?", ["V-2"], []),
        ("Compare valve models V-1 or V-2", ["V-1", "V-2"], []),
        ("V-2", ["V-2"], []),
        ("Is XP-100 classified as V-0 or HB?", ["XP-100"], []),
        ("XP-100: V-0 or HB?", ["XP-100"], []),
        ("Is PA66-GF30-BK rated as V-0 or V-2?", ["PA66-GF30-BK"], []),
        ("PA66-GF30-BK alevlenebilirlik sınıfı V-0 veya V-2", ["PA66-GF30-BK"], []),
        ("UL 94 V-0 or V-2 for valve model V-2?", ["V-2"], ["UL 94 V-0"]),
    ],
)
def test_ul94_class_tokens_are_ignored_only_in_rating_context(text, products, standards):
    assert extract_identifiers(text) == (products, standards)


def test_flammability_table_rows_do_not_add_spurious_part_codes():
    document = parse_document(
        "TDS-XP100-EN.md",
        data=(
            b"# XP-100 Resin\n\n"
            b"| Property | Value |\n"
            b"| --- | --- |\n"
            b"| Flammability | V-0 |\n"
            b"| Pressure | 4 bar |\n"
        ),
    )
    assert document.product_codes == ["XP-100"]
    assert document.segments[0].is_table
    assert "| Flammability | V-0 |" in document.segments[0].text


@pytest.mark.parametrize(
    ("filename", "language", "doc_type", "pages", "code", "standards"),
    [
        ("TDS-EPX420-EN.pdf", "en", "tds", 3, "EPX-420", {"ASTM D1002"}),
        (
            "TDS-PA66GF30-TR.pdf",
            "tr",
            "tds",
            3,
            "PA66-GF30-BK",
            {"ISO 527-2", "ISO 178", "UL 94 HB"},
        ),
        (
            "TDS-AL6061T6-EN.pdf",
            "en",
            "tds",
            2,
            "AL-6061-T6",
            {"AMS 4027", "ASTM B209", "MIL-A-8625"},
        ),
        (
            "QP-851-TR.docx",
            "tr",
            "procedure",
            None,
            "QP-851",
            {"ISO 9001:2015", "ISO 2859-1", "IATF 16949:2016"},
        ),
        ("WI-304-TR.docx", "tr", "work_instruction", None, "WI-304", {"AS9102"}),
        ("SOP-CAL-102-EN.md", "en", "sop", None, "SOP-CAL-102", {"ISO/IEC 17025"}),
        (
            "WI-WLD-209-TR.md",
            "tr",
            "work_instruction",
            None,
            "WI-WLD-209",
            {"ISO 5817", "ISO 3452-1"},
        ),
        (
            "TDS-SIL750-TR.md",
            "tr",
            "tds",
            None,
            "SIL-750-RD",
            {"FDA 21 CFR 177.2600", "ASTM D2240", "ISO 37"},
        ),
    ],
)
def test_all_corpus_metadata_and_chunks(
    filename, language, doc_type, pages, code, standards
):
    document = parse_document(CORPUS / filename)
    assert (
        document.filename,
        document.language,
        document.doc_type,
        document.page_count,
    ) == (
        filename,
        language,
        doc_type,
        pages,
    )
    assert document.file_format == filename.rsplit(".", 1)[1]
    assert document.title and document.segments
    assert code in document.product_codes
    assert set(document.standards) == standards
    if pages:
        assert {segment.page_number for segment in document.segments} == set(
            range(1, pages + 1)
        )

    chunks = chunk_document(document, 220, 30)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    for chunk in chunks:
        assert 0 < len(chunk.content) <= 220
        assert any(
            chunk.content in segment.text
            and chunk.page_number == segment.page_number
            and chunk.section_title == segment.section_title
            and chunk.is_table == segment.is_table
            for segment in document.segments
        )
        assert chunk.contextual_text.startswith(
            f"[Doc: {filename} | Title: {document.title}"
        )
        assert f"| Codes: {', '.join(document.product_codes)}" in chunk.contextual_text
        if chunk.page_number:
            assert f"| Page: {chunk.page_number}" in chunk.contextual_text
        assert chunk.contextual_text.endswith("]\n" + chunk.content)


def test_pdf_extracts_turkish_glyphs_and_page_sections():
    parsed = parse_document(CORPUS / "TDS-PA66GF30-TR.pdf")
    first, second, third = parsed.segments
    assert first.section_title == "Ürün tanımı ve kullanım sınırları"
    assert second.section_title == "Mekanik özellikler ve alevlenebilirlik"
    assert third.section_title == "İşleme koşulları ve depolama"
    assert "-30 °C ile +140 °C" in first.text
    assert "< %0.20" in third.text
    text = " ".join(segment.text + segment.section_title for segment in parsed.segments)
    assert set("ğşıİöüç") <= set(text)
    assert "\ufffd" not in text


def test_pdf_ocr_runs_only_on_textless_pages_and_preserves_chunk_provenance(monkeypatch):
    tr = "Ölçüm sıcaklığı 23 derece."
    en = "Record the pressure at 120 kPa."
    engine = Mock(side_effect=[tr, " \n", en])
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)

    data = SCAN.read_bytes()
    no_ocr = parse_document(SCAN, data=data)
    engine.assert_not_called()
    assert [
        (segment.page_number, segment.text) for segment in no_ocr.segments
    ] == [(1, "This page uses embedded text.")]

    parsed = parse_document(SCAN, data=data, pdf_ocr=True)
    assert parsed.page_count == 4
    assert engine.call_args_list == [call(data, 1), call(data, 2), call(data, 3)]
    chunks = chunk_document(parsed, 220, 30)
    assert [(chunk.page_number, chunk.content) for chunk in chunks] == [
        (1, "This page uses embedded text."),
        (2, tr),
        (4, en),
    ]


@pytest.mark.skipif(os.environ.get("RUN_PDF_OCR_TEST") != "1", reason="requires Tesseract")
def test_pdf_ocr_with_real_tesseract():
    parsed = parse_document(SCAN, pdf_ocr=True)
    assert parsed.page_count == 4
    pages = {segment.page_number: segment.text for segment in parsed.segments}
    assert pages.keys() == {1, 2, 4}
    assert "Ölçüm sıcaklığı 23 derece" in pages[2]
    assert "Record the pressure at 120 kPa" in pages[4]


def test_docx_keeps_tables_in_body_order_and_under_correct_headings():
    parsed = parse_document(CORPUS / "QP-851-TR.docx")
    first_table_index = next(index for index, segment in enumerate(parsed.segments) if segment.is_table)
    sample, table, acceptance = parsed.segments[first_table_index - 1 : first_table_index + 2]
    assert "Seviye II" in sample.text
    assert table.is_table and "Majör | AQL 1.0" in table.text
    assert "Kritik kusurda kabul" in acceptance.text
    assert sample.section_title == table.section_title == acceptance.section_title
    assert "Numune alma ve kabul" in table.section_title
    assert parsed.segments[-1].is_table
    assert (
        "D4-D5 | Kök neden ve kalıcı aksiyon | 10 iş günü" in parsed.segments[-1].text
    )
    assert "D4-D5" not in parsed.product_codes


def test_markdown_hierarchy_tables_and_fenced_headings(tmp_path):
    source = tmp_path / "manual.md"
    source.write_text(
        "# İş Talimatı\n## Ölçüm\n### Sınırlar\n\n"
        "| Ölçü | Değer |\n| --- | --- |\n| A | 1 |\n\n"
        "~~~md\n## not a section\n~~~\n\n## Sonuç\nTamam.",
        encoding="utf-8",
    )
    parsed = parse_document(source)
    table, code, conclusion = parsed.segments
    assert (parsed.doc_type, parsed.language) == ("work_instruction", "tr")
    assert table.is_table
    assert table.section_title == code.section_title == "İş Talimatı > Ölçüm > Sınırlar"
    assert "## not a section" in code.text
    assert conclusion.section_title == "İş Talimatı > Sonuç"


def test_chunking_prefers_paragraph_then_sentence_boundaries_and_keeps_overlap():
    first = "First sentence. Next sentence is slightly longer."
    second = "Another paragraph starts here. Finishing sentence follows this one."
    doc = ParsedDocument(
        "x.md",
        "X",
        "other",
        "en",
        "md",
        None,
        [],
        [],
        [
            ParsedSegment(f"{first}\n\n{second}", section_title="X"),
            ParsedSegment("Separate"),
        ],
    )
    chunks = chunk_document(doc, 61, 19)
    assert chunks[0].content == first
    assert chunks[1].content.startswith("slightly longer.\n\n")
    assert chunks[1].content.endswith("starts here.")
    assert chunks[-1].content == "Separate"
    assert chunks[-1].section_title is None
    assert all("Separate" not in chunk.content for chunk in chunks[:-1])
    with pytest.raises(ValueError, match="chunk_overlap"):
        chunk_document(doc, 5, 5)


def test_settings_load_dotenv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CHUNK_SIZE", raising=False)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    (tmp_path / ".env").write_text(
        'CHUNK_SIZE=512\nCORS_ORIGINS=["http://example.test"]\nUNRELATED=true\n',
        encoding="utf-8",
    )
    settings = Settings()
    assert settings.chunk_size == 512
    assert settings.cors_origins == ["http://example.test"]
    with pytest.raises(ValidationError, match="chunk_overlap"):
        Settings(chunk_size=8, chunk_overlap=9)


@pytest.mark.parametrize("legacy", [False, True])
def test_ollama_embeds_in_order_and_falls_back_only_on_404(legacy):
    requests = []

    def server(request):
        body = json.loads(request.content)
        requests.append((request.url.path, body))
        if request.url.path == "/api/embed":
            return httpx.Response(
                404 if legacy else 200, json={"embeddings": [[1, 0], [0, 1]]}
            )
        return httpx.Response(
            200, json={"embedding": [1, 0] if body["prompt"] == "bir" else [0, 1]}
        )

    with httpx.Client(transport=httpx.MockTransport(server)) as client:
        provider = OllamaEmbeddingProvider(Settings(embedding_dim=2), client=client)
        assert provider.embed(["bir", "two"]) == [[1, 0], [0, 1]]

    expected = [("/api/embed", {"model": "bge-m3", "input": ["bir", "two"]})]
    if legacy:
        expected.extend(
            ("/api/embeddings", {"model": "bge-m3", "prompt": text})
            for text in ("bir", "two")
        )
    assert requests == expected


def test_hash_embeddings_are_deterministic_and_normalized():
    texts = ["İş ölçümü", "EPX-420", ""]
    vectors = HashEmbeddingProvider(64).embed(texts)
    assert vectors == HashEmbeddingProvider(64).embed(texts)
    assert vectors[0] != vectors[1]
    assert all(
        len(vector) == 64 and math.isclose(math.hypot(*vector), 1.0)
        for vector in vectors
    )

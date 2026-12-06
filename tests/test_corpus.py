from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfReader

CORPUS = Path(__file__).resolve().parents[1] / "data" / "documents"


@pytest.mark.parametrize(
    ("filename", "facts_by_page"),
    [
        (
            "TDS-EPX420-EN.pdf",
            [
                ("EPX-420", "2:1 by weight", "45 min at 23 °C", "24 h at 23 °C or 2 h at 80 °C"),
                ("-40 °C to +180 °C", "+210 °C (up to 1 hour)", "28.5 MPa (ASTM D1002)", "165 °C"),
                ("12 months at 5 °C to 25 °C", "Surface preparation", "safety data sheet"),
            ],
        ),
        (
            "TDS-PA66GF30-TR.pdf",
            [
                ("PA66-GF30-BK", "Sürekli çalışma sıcaklığı", "-30 °C ile +140 °C", "+200 °C"),
                ("Çekme dayanımı", "185 MPa (ISO 527-2)", "8500 MPa (ISO 178)", "UL 94 HB"),
                ("İşleme koşulları", "80 °C sıcaklıkta 4 saat", "< %0.20", "280–300 °C", "80–100 °C"),
            ],
        ),
        (
            "TDS-AL6061T6-EN.pdf",
            [
                ("AL-6061-T6", "AMS 4027", "ASTM B209", "276 MPa", "310 MPa", "12%", "95 HB"),
                ("150 °C", "MIL-A-8625 Type III", "ER4043 or ER5356", "heat-affected zone (HAZ)"),
            ],
        ),
    ],
)
def test_pdf_page_content(filename, facts_by_page):
    pages = PdfReader(CORPUS / filename).pages
    assert len(pages) == len(facts_by_page)
    all_text = []
    for number, (page, facts) in enumerate(zip(pages, facts_by_page, strict=True), start=1):
        text = " ".join(page.extract_text().split())
        assert f"{number} / {len(pages)}" in text
        assert "\ufffd" not in text
        for fact in facts:
            assert fact in text
        all_text.append(text)
    if filename.endswith("-TR.pdf"):
        assert set("ğşıİöüç") <= set(" ".join(all_text))


@pytest.mark.parametrize(
    ("filename", "expected_sections", "paragraph_facts", "table_cells"),
    [
        (
            "QP-851-TR.docx",
            4,
            (
                "QP-851", "Rev 04", "ISO 9001:2015 Madde 8.7", "IATF 16949:2016",
                "ISO 2859-1 Seviye II", "kırmızı etiketle", "karantina alanına", "NCR formuna",
            ),
            [
                [
                    ("Kritik", "AQL 0.0"),
                    ("Majör", "AQL 1.0"),
                    ("Minör", "AQL 2.5"),
                ],
                [("D3", "24 saat"), ("D4-D5", "10 iş günü"), ("D8", "30 takvim günü")],
            ],
        ),
        (
            "WI-304-TR.docx",
            3,
            ("WI-304", "Rev 02", "AS9102", "PPAP", "kalibrasyon etiketi", "anında durdurun"),
            [
                [
                    ("Vardiya başı", "İlk 3 parçada %100 ölçüm"),
                    ("Seri üretim", "Her 25 parçada 1 örnekleme"),
                    ("Kritik boyut yeterliliği", "Cpk >= 1.33; Ppk >= 1.67"),
                ],
            ],
        ),
    ],
)
def test_docx_structure_and_content(filename, expected_sections, paragraph_facts, table_cells):
    document = Document(CORPUS / filename)
    assert sum(p.style.name == "Heading 1" for p in document.paragraphs) == expected_sections
    text = " ".join(p.text for p in document.paragraphs)
    assert "\ufffd" not in text
    for fact in paragraph_facts:
        assert fact in text
    assert len(document.tables) == len(table_cells)
    for table, expected_rows in zip(document.tables, table_cells, strict=True):
        rows = [{cell.text for cell in row.cells} for row in table.rows]
        for expected in expected_rows:
            assert any(set(expected) <= row for row in rows)


@pytest.mark.parametrize(
    ("filename", "facts"),
    [
        (
            "SOP-CAL-102-EN.md",
            (
                "Rev 03", "ISO/IEC 17025", "6 months", "12 months",
                "3 months or 5,000 cycles", "20 ± 1 °C", "45 ± 10% RH", "48 hours",
            ),
        ),
        (
            "WI-WLD-209-TR.md",
            (
                "Rev 01", "ISO 5817 Kalite Seviyesi B", "%99.99 saf Argon", "10–14 L/dk",
                "90–130 A DCEN", "2–4 mm", "AISI 304L", "WL15 2.4 mm",
                "ISO 3452-1", "Çatlak ve ergime noksanlığına sıfır tolerans",
            ),
        ),
        (
            "TDS-SIL750-TR.md",
            (
                "SIL-750-RD", "-60 °C ile +260 °C", "+300 °C (maks. 2 saat)", "55 ± 5",
                "ASTM D2240", "%320", "ISO 37", "<= %25", "200 °C / 22 saat",
                "FDA 21 CFR 177.2600", "Mineral yağlar ve yakıtlarda şişme",
            ),
        ),
    ],
)
def test_markdown_facts(filename, facts):
    text = (CORPUS / filename).read_text(encoding="utf-8")
    for fact in facts:
        assert fact in text

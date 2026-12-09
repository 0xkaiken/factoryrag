import re
from collections.abc import Iterable
from dataclasses import dataclass
from io import BytesIO
from itertools import pairwise
from pathlib import Path

from docx import Document
from docx.table import Table
from pypdf import PdfReader

from backend.app.ingestion.ocr import DEFAULT_OCR_MAX_PAGES, ocr_pdf_page

SUPPORTED_FORMATS = frozenset({".pdf", ".docx", ".md"})

_DASHES = str.maketrans({"‐": "-", "‑": "-", "–": "-", "−": "-"})
_STANDARD = re.compile(
    r"(?<![\w/-])(?:ISO(?:/IEC)?[ \t]+\d+(?:-\d+)*(?::\d{4})?"
    r"|(?:ASTM[ \t]+[A-Z]\d+[A-Z]?|AMS[ \t]+\d+[A-Z]?)(?:-\d{2,4})?"
    r"|MIL-[A-Z]-\d+[A-Z]?|IATF[ \t]+\d+(?::\d{4})?"
    r"|AS[ \t]*\d{4}|UL[ \t]+\d+(?:[ \t]+(?:HB|V-[012]|5V[AB]))?"
    r"|FDA[ \t]+\d+[ \t]+CFR[ \t]+\d+(?:\.\d+)+)(?![\w/-])",
    re.IGNORECASE,
)
_PRODUCT = re.compile(
    r"(?<![\w/-])[A-Z][A-Z0-9]{0,14}(?:-[A-Z0-9]{1,14})+"
    r"(?![\w/-])",
    re.IGNORECASE,
)
_UL94_V_CLASSES = frozenset({"v-0", "v-1", "v-2"})
_UL94_CLASSES = _UL94_V_CLASSES | {"hb", "5va", "5vb"}
_RATING_CUES = frozenset(
    {
        "classified", "rated", "rating", "flammability", "yanıcılık",
        "alevlenebilirlik", "sınıf", "sınıfı",
    }
)
_MODEL_CUES = frozenset({"model", "models", "modeli", "modelleri"})
_MODEL_LIST_WORDS = _UL94_V_CLASSES | {"and", "or", "ve", "veya", "ya", "da"}
_IDENTIFIER_CLAUSE = re.compile(r"[^.!?;\r\n]+")
_IDENTIFIER_TOKEN = re.compile(r"\w+(?:-\w+)*")
_MD_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*#*\s*$")
_MD_FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})(.*)$")
_MD_TABLE_RULE = re.compile(r"\|?\s*:?-{3,}:?(?:\s*\|\s*:?-{3,}:?)*\s*\|?")
_PDF_HEADING = re.compile(
    r"^(?:\d{1,2}(?:\.\d+)*\s*[|.)]\s+|\d{1,2}\.\d+(?:\.\d+)*\s+)(.+)$"
)
_PDF_PAGE = re.compile(
    r"^(?:\S+\s+)?(?:Page|Sayfa)\s+\d+\s*(?:[/]\s*\d+)?$", re.IGNORECASE
)


@dataclass(frozen=True, slots=True)
class ParsedSegment:
    text: str
    page_number: int | None = None
    section_title: str | None = None
    is_table: bool = False


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    filename: str
    title: str
    doc_type: str
    language: str
    file_format: str
    page_count: int | None
    product_codes: list[str]
    standards: list[str]
    segments: list[ParsedSegment]


class PdfOcrLimitError(ValueError):
    def __init__(self, max_pages: int) -> None:
        self.max_pages = max_pages
        super().__init__(f"PDF exceeds the OCR page limit ({max_pages})")


def _rating_positions(text: str) -> set[int]:
    positions = set()
    for clause in _IDENTIFIER_CLAUSE.finditer(text):
        matches = list(_IDENTIFIER_TOKEN.finditer(clause.group()))
        tokens = [match.group().casefold() for match in matches]
        classes = _UL94_CLASSES.intersection(tokens)
        for index, token in enumerate(tokens):
            if token not in _UL94_V_CLASSES:
                continue
            before = tokens[max(0, index - 4) : index]
            if any(
                word in _MODEL_CUES and all(item in _MODEL_LIST_WORDS for item in before[i + 1 :])
                for i, word in enumerate(before)
            ):
                continue
            nearby = tokens[max(0, index - 4) : index + 5]
            if (
                classes - {token}
                or _RATING_CUES.intersection(nearby)
                or ("ul", "94") in pairwise(nearby)
            ):
                positions.add(clause.start() + matches[index].start())
    return positions


def extract_identifiers(text: str) -> tuple[list[str], list[str]]:
    normalized = text.translate(_DASHES)
    standards = [
        re.sub(r"^AS\s+", "AS", " ".join(match.group().upper().split()))
        for match in _STANDARD.finditer(normalized)
    ]
    rating_positions = _rating_positions(normalized)
    product_text = _STANDARD.sub(lambda match: " " * len(match.group()), normalized)
    products = [
        match.group().upper()
        for match in _PRODUCT.finditer(product_text)
        if any(char.isdigit() for char in match.group())
        and match.start() not in rating_positions
        and not re.fullmatch(r"(?:EN|TR)-\d+", match.group(), flags=re.IGNORECASE)
        and not re.fullmatch(r"D[1-8](?:-D[1-8])+", match.group(), flags=re.IGNORECASE)
    ]
    return list(dict.fromkeys(products)), list(dict.fromkeys(standards))


def _classify(filename: str, title: str) -> str:
    stem = Path(filename).stem.upper()
    for prefix, doc_type in (
        ("TDS-", "tds"),
        ("QP-", "procedure"),
        ("WI-", "work_instruction"),
        ("SOP-", "sop"),
    ):
        if stem.startswith(prefix):
            return doc_type
    normalized = _lower(title)
    for phrase, doc_type in (
        ("technical data sheet", "tds"),
        ("teknik veri föyü", "tds"),
        ("standard operating procedure", "sop"),
        ("standart işletim prosedürü", "sop"),
        ("iş talimatı", "work_instruction"),
        ("work instruction", "work_instruction"),
        ("procedure", "procedure"),
        ("prosedür", "procedure"),
    ):
        if phrase in normalized:
            return doc_type
    return "other"


def _lower(text: str) -> str:
    return text.replace("İ", "i").lower()


def _language(filename: str, text: str) -> str:
    marker = re.search(r"[-_](tr|en)$", Path(filename).stem, flags=re.IGNORECASE)
    if marker:
        return marker[1].lower()
    words = re.findall(r"[^\W\d_]+", _lower(text))
    turkish = sum(
        word in {"ve", "bir", "için", "ile", "olarak", "göre", "veya"}
        or any(char in word for char in "ğşıöüç")
        for word in words
    )
    english = sum(
        word in {"the", "and", "of", "or", "is", "for", "with", "to"} for word in words
    )
    return "tr" if turkish > english else "en"


def _paragraph(block: Iterable[str]) -> str:
    return "\n".join(line.rstrip() for line in block).strip()


def _pdf(
    path: Path, data: bytes, *, ocr: bool, max_ocr_pages: int
) -> tuple[str, int, list[ParsedSegment]]:
    reader = PdfReader(BytesIO(data))
    title = reader.metadata.title if reader.metadata else None
    if not title or title.strip().lower() in {"untitled", "anonymous"}:
        title = None
    segments = []
    section = None
    ocr_pages = 0
    for page_number, page in enumerate(reader.pages, start=1):
        extracted_text = page.extract_text() or ""
        if ocr and not extracted_text.strip():
            if ocr_pages >= max_ocr_pages:
                raise PdfOcrLimitError(max_ocr_pages)
            ocr_pages += 1
            if text := ocr_pdf_page(data, page_number - 1).strip():
                segments.append(ParsedSegment(text, page_number))
            continue
        block = []
        for raw_line in extracted_text.splitlines():
            line = raw_line.strip()
            if _PDF_PAGE.fullmatch(line) or line.startswith("FabrikaRAG | "):
                continue
            if not title and line:
                title = line
            if line == title:
                continue
            match = _PDF_HEADING.match(line)
            heading = match[1] if match else None
            if not heading and line.isupper() and 2 <= len(line.split()) <= 10:
                heading = line
            if heading:
                if text := _paragraph(block):
                    segments.append(ParsedSegment(text, page_number, section))
                block.clear()
                section = heading
            else:
                block.append(line)
        if text := _paragraph(block):
            segments.append(ParsedSegment(text, page_number, section))
    return title or path.stem, len(reader.pages), segments


def _docx(path: Path, data: bytes) -> tuple[str, None, list[ParsedSegment]]:
    document = Document(BytesIO(data))
    title = None
    first_heading = None
    section = None
    segments = []
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            rows = [
                " | ".join(" ".join(cell.text.split()) for cell in row.cells)
                for row in block.rows
            ]
            if any(row.strip(" |") for row in rows):
                segments.append(
                    ParsedSegment("\n".join(rows), section_title=section, is_table=True)
                )
            continue
        text = block.text.strip()
        if not text:
            continue
        style = block.style.name
        if style == "Title":
            title = title or text
            section = text
        elif style.startswith("Heading "):
            first_heading = first_heading or text
            section = text
        else:
            segments.append(ParsedSegment(text, section_title=section))
    return (
        title or document.core_properties.title or first_heading or path.stem,
        None,
        segments,
    )


def _markdown(path: Path, data: bytes) -> tuple[str, None, list[ParsedSegment]]:
    lines = data.decode("utf-8-sig").splitlines()
    segments = []
    headings: list[tuple[int, str]] = []
    title = None
    block: list[str] = []
    fence = None

    def flush(*, is_table: bool = False) -> None:
        if text := _paragraph(block):
            breadcrumb = " > ".join(heading for _, heading in headings)
            segments.append(
                ParsedSegment(text, section_title=breadcrumb or None, is_table=is_table)
            )
        block.clear()

    index = 0
    while index < len(lines):
        line = lines[index]
        marker = _MD_FENCE.match(line)
        if fence:
            block.append(line)
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
            block.append(line)
        elif match := _MD_HEADING.match(line):
            flush()
            depth, heading = len(match[1]), match[2]
            if depth == 1 and title is None:
                title = heading
            while headings and headings[-1][0] >= depth:
                headings.pop()
            headings.append((depth, heading))
        elif (
            "|" in line
            and index + 1 < len(lines)
            and _MD_TABLE_RULE.fullmatch(lines[index + 1].strip())
        ):
            flush()
            block.extend((line, lines[index + 1]))
            index += 1
            while index + 1 < len(lines) and "|" in lines[index + 1]:
                index += 1
                block.append(lines[index])
            flush(is_table=True)
        else:
            block.append(line)
        index += 1
    flush()
    return title or (headings[0][1] if headings else path.stem), None, segments


def parse_document(
    path: str | Path,
    *,
    data: bytes | None = None,
    pdf_ocr: bool = False,
    pdf_ocr_max_pages: int = DEFAULT_OCR_MAX_PAGES,
) -> ParsedDocument:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported file format: {suffix or '(none)'}")
    data = path.read_bytes() if data is None else data
    if suffix == ".pdf":
        title, page_count, segments = _pdf(
            path, data, ocr=pdf_ocr, max_ocr_pages=pdf_ocr_max_pages
        )
    elif suffix == ".docx":
        title, page_count, segments = _docx(path, data)
    else:
        title, page_count, segments = _markdown(path, data)
    headings = dict.fromkeys(
        segment.section_title for segment in segments if segment.section_title
    )
    metadata_text = "\n".join(
        [title, *headings, *(segment.text for segment in segments)]
    )
    products, standards = extract_identifiers(metadata_text)
    return ParsedDocument(
        path.name,
        title,
        _classify(path.name, title),
        _language(path.name, metadata_text),
        suffix[1:],
        page_count,
        products,
        standards,
        segments,
    )

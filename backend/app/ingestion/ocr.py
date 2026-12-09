from contextlib import closing
from threading import Lock

DEFAULT_OCR_MAX_PAGES = 8
_PDFIUM_LOCK = Lock()


def ocr_pdf_page(data: bytes, page_index: int) -> str:
    try:
        import pypdfium2
        import pytesseract
    except ImportError as error:
        raise RuntimeError("PDF OCR requires pip install '.[ocr]'") from error

    with (
        _PDFIUM_LOCK,
        closing(pypdfium2.PdfDocument(data)) as document,
        closing(document[page_index]) as page,
    ):
        scale = min(300 / 72, 5000 / max(page.get_size()))
        with closing(page.render(scale=scale)) as bitmap:
            image = bitmap.to_pil().copy()

    with image:
        try:
            return pytesseract.image_to_string(image, lang="tur+eng", timeout=30)
        except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError) as error:
            raise RuntimeError(f"PDF OCR failed on page {page_index + 1}: {error}") from error

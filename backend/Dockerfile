FROM python:3.12-slim

ARG PDF_OCR=false
WORKDIR /app
COPY pyproject.toml ./
COPY backend ./backend
COPY eval ./eval
COPY data/documents ./data/documents
RUN if [ "$PDF_OCR" = "true" ]; then \
        apt-get update \
        && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-tur \
        && rm -rf /var/lib/apt/lists/* \
        && pip install --no-cache-dir '.[ocr]'; \
    else \
        pip install --no-cache-dir .; \
    fi

EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]

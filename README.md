# Medical De-identification Pipeline

## Overview
A containerized batch pipeline that de-identifies DICOM images and PDF reports.

- **DICOM**: Follows DICOM PS3.15 Annex E (Basic Application Level).
- **PDF**: Uses Microsoft Presidio (NER) for PHI detection, with Tesseract OCR fallback for scanned documents.
- **Observability**: Structured JSON logs, database audit trail.

## Setup
1. Place DICOM files in `./data/input/dicom/`
2. Place PDF files in `./data/input/pdf/`
3. Run: `docker-compose up --build`
4. Execute: `docker-compose run --rm pipeline`

## Configuration
Edit `config/config.yml` to adjust:
- `max_workers`: Parallel threads.
- `dicom.preserve_tags`: Which non-PHI tags to keep.
- `pdf.ocr_enabled`: Enable/disable OCR fallback for scanned PDFs.

## Design Decisions
- **GitFlow** is used for multi-developer collaboration.
- **Python logging with JSON formatter** for structured observability (no external Prometheus dependency for simplicity, but easily extensible).
- **Parallel batch processing** with ThreadPoolExecutor for throughput.
- **Idempotency** via file hashing to avoid re-processing.

## Output
- De-identified files go to `./data/output/`
- Metadata is stored in PostgreSQL (run `docker-compose up postgres` first).
- Logs go to `./data/logs/pipeline.log` (JSON format).
# Medical De-identification Pipeline

A production-ready, containerized batch pipeline for de-identifying DICOM medical images and PDF reports, built for Origin Medical Research Lab.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              INPUT LAYER                                    │
│   ┌──────────────────┐              ┌──────────────────┐                   │
│   │   DICOM Files    │              │    PDF Files      │                   │
│   │     (.dcm)       │              │     (.pdf)        │                   │
│   └────────┬─────────┘              └────────┬─────────┘                   │
└────────────┼───────────────────────────────────┼───────────────────────────┘
             │                                   │
             ▼                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          ORCHESTRATION LAYER                                │
│              ┌─────────────────────────┐                                   │
│              │   PipelineOrchestrator  │                                   │
│              │   - Batch Processing    │                                   │
│              │   - Parallel Execution  │                                   │
│              │   - Idempotency Check   │                                   │
│              └───────────┬─────────────┘                                   │
│                          │                                                  │
│        ┌─────────────────┼─────────────────┐                               │
│        ▼                 ▼                 ▼                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐               │
│  │    DICOM    │  │     PDF     │  │     Metadata        │               │
│  │  Processor  │  │  Processor  │  │     Extractor       │               │
│  └──────┬──────┘  └──────┬──────┘  └─────────────────────┘               │
└─────────┼───────────────────┼─────────────────────────────────────────────┘
          │                   │
          ▼                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DE-IDENTIFICATION LAYER                              │
│  ┌───────────────────────────────────────────────────────────────────┐      │
│  │                    De-identification Engine                       │     │
│  │  ┌─────────────────────────┐  ┌─────────────────────────────────┐ │      │
│  │  │   DICOM De-identifier   │  │      PDF De-identifier          │ │      │
│  │  │   • PS3.15 Annex E      │  │  • Positional Index Redaction   │ │      │
│  │  │   • Tag replacement     │  │  • Black rectangle overlay      │ │      │
│  │  │   • UID hashing         │  │  • Deterministic & fast         │ │      │
│  │  └─────────────────────────┘  └─────────────────────────────────┘ │      │
│  └───────────────────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             OUTPUT LAYER                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐               │
│  │ De-identified│  │ De-identified│  │     MySQL            │               │
│  │    DICOMs    │  │     PDFs     │  │  (Metadata Storage)  │               │
│  └──────────────┘  └──────────────┘  └──────────────────────┘               │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────┐       │
│  │         Structured JSON Logs (./data/logs/pipeline.log)          │       │
│  └──────────────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Key Components

| Component | Description |
|-----------|-------------|
| **Pipeline Orchestrator** | Manages batch processing, parallel execution, and idempotency |
| **DICOM De-identifier** | Implements DICOM PS3.15 Annex E (Basic Application Level) – removes/replaces PHI tags, hashes UIDs |
| **PDF De-identifier** | Uses positional index‑based redaction – fast, deterministic, and auditable for fixed‑format reports |
| **Metadata Extractor** | Stores non‑PHI metadata (modality, manufacturer, study date, etc.) in MySQL |
| **Structured Logger** | JSON‑formatted logs for observability and auditing |

---

## Setup and Execution Instructions

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- 4GB+ RAM recommended

### Quick Start

1. **Clone the repository**
```bash
   git clone https://github.com/your-org/medical-deid-pipeline.git
   cd medical-deid-pipeline
```

2. **Place input files**
```bash
   # DICOM files
   ./data/input/dicom/*.dcm

   # PDF files
   ./data/input/pdf/*.pdf
```

3. **Configure environment (optional)**
```bash
   cp .env.example .env
   # Edit .env with your database password

**And create `.env.example` in your project root:**

```bash
    # Database credentials
    MYSQL_ROOT_PASSWORD=change_me
    MYSQL_DATABASE=deid
    MYSQL_USER=deid_user
    MYSQL_PASSWORD=change_me
    MYSQL_ROOT_HOST=%
```

4. **Build and run the container**
```bash
   docker-compose up --build -d
   docker-compose up -d mysql
```

5. **Execute the pipeline**
```bash
   docker-compose run --rm pipeline
```

6. **Check output**
```bash
   # De-identified files
   ls ./data/output/dicom/
   ls ./data/output/pdf/

   # Logs
   cat ./data/logs/pipeline.log
```

### Running with Custom Configuration
```bash
docker-compose run --rm pipeline --config /path/to/custom/config.yml run
```

### Development Mode (Local)
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run locally
python -m src.main --config config/config.yml run
```

---

## Configuration Explanation

### Configuration File Structure

`config/config.yml` controls all pipeline behavior:

```yaml
# ──────────────────────────────────────────────────────────────
# PIPELINE SETTINGS
# ──────────────────────────────────────────────────────────────
pipeline:
  batch_size: 100           # Files per batch
  max_workers: 4            # Parallel threads (CPU-bound tasks)
  retry:
    max_attempts: 3         # Retry failed files
    backoff_factor: 2.0     # Exponential backoff

# ──────────────────────────────────────────────────────────────
# INPUT / OUTPUT PATHS
# ──────────────────────────────────────────────────────────────
input:
  dicom_path: "/data/input/dicom/"
  pdf_path: "/data/input/pdf/"
  supported_extensions:
    - ".dcm"
    - ".pdf"

output:
  dicom_path: "/data/output/dicom/"
  pdf_path: "/data/output/pdf/"
  overwrite: false          # Prevent accidental overwrites

# ──────────────────────────────────────────────────────────────
# DE-IDENTIFICATION SETTINGS
# ──────────────────────────────────────────────────────────────
deidentification:
  # ─── DICOM ─────────────────────────────────────────────────
  dicom:
    profile: "PS3.15"               # DICOM Basic Application Level
    keep_private_tags: false        # Remove all private tags
    replace_with_dummy: true        # Replace PHI with dummy values
    hash_uids: true                 # Hash UIDs consistently
    preserve_tags:                  # Keep non-PHI tags
      - "StudyDate"
      - "Modality"
      - "Manufacturer"
      - "InstitutionName"

  # ─── PDF ──────────────────────────────────────────────────
  pdf:
    # POSITIONAL MODE: Redact specific word indices
    positional_indices: [35, 38]    # 0‑based indices to redact
    ocr_enabled: false              # Disable OCR for text-based PDFs

# ──────────────────────────────────────────────────────────────
# METADATA STORAGE
# ──────────────────────────────────────────────────────────────
metadata:
  database:
    driver: "mysql"                # mysql | postgresql | sqlite
    host: "mysql"
    port: 3306
    database: "deid"
    username: "deid_user"
    password: "${MYSQL_PASSWORD}"     # Use environment variable

# ──────────────────────────────────────────────────────────────
# LOGGING
# ──────────────────────────────────────────────────────────────
logging:
  level: "INFO"                    # DEBUG | INFO | WARNING | ERROR
  format: "json"                   # json | console
  output: "/data/logs/pipeline.log"
```

### Finding the Right PDF Indices

To determine which word indices to redact for your reports:

1. Run the pipeline once (it logs the full word list for each page)
2. Look for lines like:
```
   Page has 80 words
   [0]: 'Patient'
   [1]: 'ID'
   [2]: ':'
   [3]: '10785'    # <-- Patient ID
   [4]: '33'
   [5]: 'years'
   ...
```
3. Note the indices of PHI values (Patient ID, Patient Name, etc.)
4. Update `positional_indices` in `config.yml`

---

## Design Decisions and Trade-offs

### 1. PDF De‑identification: Positional vs. NER

| Approach | Decision | Rationale |
|----------|----------|-----------|
| Positional Redaction |  Chosen | Reports follow a fixed template. This is faster, more accurate (zero false positives), and auditable. You know exactly which positions are redacted. |
| NER (Presidio/spaCy) |  Rejected | Over‑engineered for this use case. Requires heavy ML models, has false positives/negatives, and adds complexity without benefit. |

**Trade‑off:** Positional redaction is brittle if the report format changes – but for a stable report template, it's the optimal solution. If new report formats appear, simply update the indices.

### 2. DICOM De‑identification

**Choice:** DICOM PS3.15 Annex E (Basic Application Level) via `pydicom` + `deid` library.

**Trade‑off:** Conservative approach may over‑redact some tags, but ensures HIPAA Safe Harbor compliance. Tags like `StudyDate` and `Modality` are preserved for clinical utility.

### 3. Parallel Processing

**Choice:** `ThreadPoolExecutor` for concurrent file processing.

**Trade‑off:** Increases throughput but requires memory management for large files. `max_workers=4` is conservative – can be tuned based on available RAM.

### 4. Idempotency

**Choice:** File‑hash based tracking (SHA256) to prevent re‑processing.

**Trade‑off:** Slightly slower startup (hashing files) but prevents duplicate entries in the database and wasted compute.

### 5. Database Storage

**Choice:** MySQL for metadata storage.

**Trade‑off:** MySQL ensures ACID compliance and supports future analytics queries. SQLite is available for development.

### 6. Logging

**Choice:** JSON‑structured logging with `structlog`.

**Trade‑off:** JSON logs are machine‑readable (ELK/Splunk ready) but less human‑friendly. The console format is available for local development.

### 7. Containerization

**Choice:** Docker + Docker Compose.

**Trade‑off:** Adds build complexity but ensures consistent execution across development, staging, and production environments.

### 8. Git Workflow

**Choice:** GitFlow.

**Rationale:**
- Multi‑developer collaboration: Feature branches isolate work
- Production stability: `main` is always production‑ready
- Release management: `release` branches for testing before deployment
- Hotfix support: Quick patches for critical issues (e.g., PHI leaks)

---

## Output and Observability

### De‑identified Files

- **DICOM:** Saved to `./data/output/dicom/` (anonymized, PS3.15 compliant)
- **PDF:** Saved to `./data/output/pdf/` (PHI redacted with black rectangles)

### Metadata Storage

- `dicom_metadata`: Modality, manufacturer, study date, patient sex/age, image dimensions
- `pdf_metadata`: File name, redaction count, redacted indices
- `pipeline_runs`: Run ID, timestamps, status, file counts, errors

### Logs

- **Location:** `./data/logs/pipeline.log`
- **Format:** JSON (structured)
- **Example:**
```json
  {
    "timestamp": "2026-07-12T10:30:00Z",
    "level": "INFO",
    "run_id": "20260712_103000",
    "message": "PDF deidentified",
    "file": "report.pdf",
    "redactions": 2,
    "indices": [35, 38]
  }
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ValueError: positional_indices must be set in config` | Add `positional_indices` to `deidentification.pdf` in `config.yml` |
| `Index X out of range` | Your PDF has fewer words than the specified index. Check logs for actual word list and adjust indices. |
| OCR / Tesseract errors | Set `ocr_enabled: false` in config (not needed for text‑based reports) |
| Database connection error | Ensure PostgreSQL/MySQL is running: `docker-compose up postgres -d` |
| Permission denied (volume mounts) | Check `./data/` directory permissions (`chmod 755`) |
| DICOM read errors | Ensure files are valid DICOM (`.dcm` extension, proper format) |

---
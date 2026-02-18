# PDF Document Splitter & Status Mapping Tool

## Program Name
**PDF Document Splitter** (`pdf-splitter-main`)

---

## Overview

The PDF Document Splitter is an internal automation tool designed to process a large library of product document PDFs and intelligently split them into category-specific files. It scans each PDF for keyword-based content classification (Nutrition Facts, Product Formulation Sheets, and Product Specification Sheets), extracts the relevant pages, and organizes the output into a structured folder hierarchy. A companion **Status Mapping** module cross-references the extracted documents against a master item list to identify active items, track processing coverage, and report on missing categories.

---

## Architecture

The tool is built using a modular Python-based architecture:

- **Language:** Python 3.x
- **PDF Processing:** `PyMuPDF` (`fitz`) for reading, parsing, and splitting PDF documents.
- **OCR Fallback:** `pytesseract` + `Pillow` for extracting text from scanned/image-based PDF pages.
- **Data Handling:** `pandas` for reading Excel/CSV data sources and performing filtering operations.
- **Parallelism:** `concurrent.futures.ProcessPoolExecutor` for multi-core batch processing.
- **Storage:** Local filesystem-based organization for source documents, processed outputs, and reports.

---

## Business Use Case

**End Users:** Quality Assurance, Compliance, and Product Documentation Teams.

**The Challenge (Manual Work Style):**  
Previously, an employee had to manually open each product PDF (7,600+ documents), identify which pages contained Nutrition labels, Product Formulation Sheets (PFS), or Product Specification Sheets (PSS), extract those pages into separate files, and organize them by item number.

**Time Consumed:** ~2–3 minutes per document.

**Total Workload:** 7,600+ documents = **~250+ hours** of manual labor.

**The Solution (Automated Efficiency):**  
The script replaces manual page-by-page review with keyword-based content detection, OCR fallback for scanned pages, and automated PDF splitting.

**Performance:** Processes and splits all 7,600+ documents in batch using multi-core parallelism.

**Time Savings:** A **99%+ reduction** in processing time.

---

## Data Flow

```
  ┌────────────────────────┐
  │  Docs_Mar_2024__Feb_2026/  │  (Source PDFs)
  └──────────┬─────────────┘
             │
             ▼
  ┌──────────────────────┐
  │      main.py         │  (PDF Splitter Engine)
  │  - Date filtering    │
  │  - Food/Non-Food     │
  │  - Keyword matching  │
  │  - OCR fallback      │
  └──────┬───────┬───────┘
         │       │
         ▼       ▼
  ┌────────┐ ┌──────────────┐
  │Items_  │ │Manual_Review/│
  │Processed│ │  No_Keywords │
  │  /     │ │  Needs_OCR   │
  └───┬────┘ │  Corrupt     │
      │      └──────────────┘
      ▼
  ┌──────────────────────────┐
  │  Status_Mapping/         │
  │  - status_mapping.py     │  (Cross-reference with item list)
  │  - active_items.py       │  (Filter active items)
  │  - active_items_processed│  (Copy active item documents)
  └──────────────────────────┘
```

### Phase 1: PDF Splitting (`main.py`)

1. **Initialization:** Identifies source PDF folder (`Docs_Mar_2024__Feb_2026/`) and loads the Non-Food Items list.
2. **Date Filtering:** Skips any PDF with a modification date before March 2024.
3. **Food vs. Non-Food Logic:** Determines if the item is food or non-food. Non-food items skip PFS category extraction.
4. **Content Classification:** For each page, extracts text and matches against category keywords:
   - **Nutrition:** `nutrition`, `cholesterol`, `total fat`, `sodium`, `protein`, etc.
   - **PSS:** `specification`, `packing`, `packaging`, `case`, `pallet`, `dimensions`, etc.
   - **PFS:** `formulation`, `cn`, `creditable`
5. **OCR Fallback:** If a page has minimal extractable text (<20 chars), OCR is applied via Tesseract.
6. **Output:** Matched pages are extracted into category-specific PDFs under `Items_Processed/<item_no>/<Category>/`.
7. **Manual Review Routing:** Items with no keyword matches are copied to `Manual_Review/` for human review.
8. **Reporting:** Generates `processing_manifest.csv` and `extraction_report.txt`.

### Phase 2: Status Mapping (`Status_Mapping/src/status_mapping.py`)

1. Loads the master item list (`items_list_mapping.xlsx`) and `processing_manifest.csv`.
2. Adds `Processed`, `Categories`, and `Missing Categories` columns.
3. Outputs `items_list_mapping_processed.xlsx` and an extraction report.

### Phase 3: Active Items (`Status_Mapping/src/active_items.py` & `active_items_processed.py`)

1. Filters for items where `Status == "Active"` and `Processed == "Yes"`.
2. Copies the split category documents into `Active_Items_Processed/` — containing only active items with their Nutrition, PFS, and PSS PDFs.

---

## Environment

- **Operating System:** Windows or macOS (OCR requires Tesseract installed).
- **Software:**
  - Python 3.x
  - Tesseract OCR (external binary — must be installed separately)

### Dependencies

Installed inside a Virtual Environment (`venv/` folder):

| Package       | Purpose                                  |
|---------------|------------------------------------------|
| `PyMuPDF`     | PDF reading, parsing, and splitting      |
| `pytesseract` | OCR text extraction from image-based PDFs|
| `Pillow`      | Image processing for OCR pipeline        |
| `pandas`      | Data handling, Excel/CSV read/write      |
| `openpyxl`    | Excel `.xlsx` file support for pandas    |
| `tqdm`        | Progress bar for batch processing        |

---

## Credentials and Secrets

The tool does not require external API credentials or secrets. It operates locally on files provided in the project directory. Ensure that the source PDF documents are stored in a secure location if they contain sensitive product or compliance information.

---

## Operation / Runbook

### Step 1 — PDF Splitting

**Preparation:**

- Place all source PDF documents in `Docs_Mar_2024__Feb_2026/`.
- Ensure `Non_Food_Items.xlsx` is present in the project root.

**Configuration** (in `main.py`):

```python
DOCS_FOLDER = "Docs_Mar_2024__Feb_2026"
OUTPUT_BASE_FOLDER = "Items_Processed"
REVIEW_FOLDER = "Manual_Review"
LOG_FILE = "extraction_report.txt"
CSV_MANIFEST = "processing_manifest.csv"
START_DATE = datetime(2024, 3, 1)
```

**Execution:**

```bash
python main.py
```

**Monitoring:**
The terminal will display a progress bar showing the number of PDFs processed out of the total.

**Output:**
- `Items_Processed/<item_no>/Nutrition/`, `PFS/`, `PSS/` — split PDFs by category.
- `Manual_Review/` — items requiring human review.
- `processing_manifest.csv` — full processing log.
- `extraction_report.txt` — summary statistics.

---

### Step 2 — Status Mapping

**Preparation:**

- Place the master item list in `Status_Mapping/data/raw/items_list_mapping.xlsx`.
- Copy `processing_manifest.csv` to `Status_Mapping/data/raw/`.

**Execution:**

```bash
cd Status_Mapping
python src/status_mapping.py
```

**Output:**
- `data/processed/items_list_mapping_processed.xlsx` — enriched item list with processing status and missing categories.
- `data/processed/extraction_report.txt` — extraction coverage report.

---

### Step 3 — Active Items Extraction

**Execution:**

```bash
# From project root
python Status_Mapping/src/active_items_processed.py
```

**Output:**
- `Active_Items_Processed/` — folder containing only active items and their split category PDFs (Nutrition, PFS, PSS).

---

## Security

- **Local Execution:** The script runs entirely on the user's machine. No data is transmitted over the network.
- **Non-Destructive:** The script performs read-only operations on source PDFs. It creates copies of extracted pages — original documents are never modified.
- **OCR Processing:** Image data from scanned pages is processed locally in-memory and is not persisted beyond the extracted text.
- **File Integrity:** Source documents in `Docs_Mar_2024__Feb_2026/` remain untouched. All outputs are written to separate directories.

---

## Internal Change Log

### v1.0.0 — Initial Release
- Implemented PDF splitting engine with keyword-based content classification.
- Added OCR fallback for scanned/image-based pages.
- Multi-core batch processing via `ProcessPoolExecutor`.
- Generates `processing_manifest.csv` and `extraction_report.txt`.
- Supports `.pdf` files only.

### v1.1.0 — Status Mapping Module
- Added `Status_Mapping/` module to cross-reference processed items with master item list.
- Tracks `Processed`, `Categories`, and `Missing Categories` per item.
- Generates enriched Excel output and extraction coverage report.

### v1.2.0 — Active Items Extraction
- Added `active_items_processed.py` to filter and copy only active item documents.
- Creates `Active_Items_Processed/` folder with category-specific split PDFs for active items only.

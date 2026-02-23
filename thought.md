# Excel Batch Processing System - Complete Workflow & Design Philosophy

**Project:** Document Field Extraction using LLM (Ollama) with Excel Integration  
**Created:** January 31, 2025  
**Author:** Abhimanyu Malik (AI/ML Engineer, YellowSense Technologies)

---

## 📋 Table of Contents

1. [System Overview](#system-overview)
2. [Critical Design Decisions](#critical-design-decisions)
3. [Complete Processing Pipeline](#complete-processing-pipeline)
4. [Document-Specific Approaches](#document-specific-approaches)
5. [Field Mapping Strategy](#field-mapping-strategy)
6. [Error Handling Philosophy](#error-handling-philosophy)
7. [Multi-Page PDF Strategy](#multi-page-pdf-strategy)
8. [Excel Integration Approach](#excel-integration-approach)
9. [LLM Extraction Methodology](#llm-extraction-methodology)
10. [Testing & Validation](#testing--validation)

---

## 1. System Overview

### 1.1 Purpose
Extract structured information from government/official documents (certificates, IDs, affidavits) using:
- **OCR:** Surya OCR (deep learning-based, supports Hindi + English)
- **LLM:** Ollama (local, qwen2:1.5b model)
- **Output:** Excel files with extracted fields

### 1.2 Scope
- **14 Document Types:** DOB Certificate, Experience Certificate, Professional Registration, Community Certificates (ST/OBC/SC/EWS), Education, Disability, Matriculation, Name Change, Photo ID, Writing Extremity, Age Relaxation
- **Input:** Excel file with registration IDs and filenames pre-populated
- **Output:** Same Excel file with extracted fields filled in empty cells

### 1.3 Key Differentiator
**THIS IS NOT BATCH CREATION - IT'S BATCH FILLING!**
- Excel rows already exist with metadata
- We fill empty cells, not create new rows
- Respects existing data (no overwrites)

---

## 2. Critical Design Decisions

### 2.1 Why Fill Instead of Create?

**Decision:** Process existing Excel rows rather than append new ones.

**Reasoning:**
1. **Registration IDs are pre-generated** - each document already has a unique ID in the system
2. **Traceability** - registration ID links to source PDF and tracking system
3. **Workflow Integration** - Excel is part of larger document management workflow
4. **Quality Control** - Allows manual verification before/after batch processing

**Impact:**
- Processor must READ Excel first to get list of files
- Must MATCH PDF files to Excel rows
- Must MERGE extracted data with existing data

### 2.2 Multi-Page PDF Handling - Option A (Merge All Pages)

**Decision:** Process all pages, but merge results into single Excel row.

**Reasoning:**
1. **Single Registration ID** - One document = one registration, regardless of pages
2. **Data Completeness** - Information might be split across pages
3. **Simplicity** - Avoids creating duplicate registration IDs

**Strategy:**
```python
# Process all pages
page1_data = extract_from_page1()
page2_data = extract_from_page2()
page3_data = extract_from_page3()

# Merge: First non-null value wins
merged = {}
for page_data in [page1_data, page2_data, page3_data]:
    for field, value in page_data.items():
        if value and field not in merged:
            merged[field] = value

# Fill single Excel row
excel_row[row_idx] = merged
```

**Rejected Alternatives:**
- **Option B (Each page = new row):** Would create duplicate registration IDs
- **Option C (First page only):** Would lose information from other pages

### 2.3 Name Change Certificate - Context-Aware Extraction

**Special Challenge:** Name Change documents require KNOWING the new name to find the old name.

**Solution:** Pass "New Name" from Excel as context to LLM.

**Reasoning:**
1. **Gazette structure:** "Changed from OLD to NEW" - need to know NEW to identify OLD
2. **Accuracy:** Prevents LLM from confusing which name is old/new
3. **Excel-first approach:** Leverages existing data to improve extraction

**Implementation:**
```python
# Read "New Name" from existing Excel row
new_name = excel_row["New Name"]

# Create context-aware prompt
prompt = f"""
The person's NEW NAME is: "{new_name}"
Find the OLD NAME in this gazette notification.
Look for: "formerly known as", "changed from", etc.
"""

# LLM now knows what it's looking for
llm_response = extract_with_context(ocr_text, prompt)
```

**Impact:** Significantly improves accuracy for Name Change documents (estimated 90%+ vs 60% without context).

---

## 3. Complete Processing Pipeline

### 3.1 High-Level Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     Excel Batch Processor                        │
└─────────────────────────────────────────────────────────────────┘
                                │
                    ┌───────────┴───────────┐
                    │  1. Load Excel File   │
                    │  (openpyxl)           │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴────────────────┐
                    │  2. Read Rows with         │
                    │     file_name populated    │
                    └───────────┬────────────────┘
                                │
                    ┌───────────┴───────────┐
                    │  For each row:        │
                    └───────────┬───────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
┌───────┴────────┐   ┌──────────┴─────────┐   ┌────────┴──────┐
│  Find PDF      │   │  Get Context       │   │  OCR All      │
│  in folder     │   │  (Name Change)     │   │  Pages        │
└───────┬────────┘   └──────────┬─────────┘   └────────┬──────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                │
                    ┌───────────┴───────────┐
                    │  3. LLM Extraction    │
                    │     (per page)        │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │  4. Merge Page Data   │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │  5. Field Mapping     │
                    │     (LLM → Excel)     │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │  6. Fill Excel Cells  │
                    │     (no overwrite)    │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │  7. Save Excel        │
                    └───────────────────────┘
```

### 3.2 Detailed Step-by-Step

#### Step 1: Excel Loading
```python
# Load with openpyxl (preserves formatting, formulas)
workbook = openpyxl.load_workbook("professional_sheet.xlsx")
worksheet = workbook.active

# Extract headers (column names)
headers = [cell.value for cell in worksheet[1]]
# Example: ['registrationid', 'file_name', 'name', 'father_name', ...]
```

**Why openpyxl?**
- Preserves Excel formatting
- Handles formulas correctly
- No data loss on save

#### Step 2: Row Identification
```python
rows_to_process = []

for row_idx, row in enumerate(worksheet.iter_rows(min_row=2), start=2):
    file_name = row[file_name_col_idx].value
    
    if file_name:  # Only rows with file_name
        rows_to_process.append((row_idx, file_name, existing_data))
```

**Key Logic:**
- Skip header row (min_row=2)
- Only process rows with file_name populated
- Preserve row index for later updates

#### Step 3: PDF Processing
```python
# Find PDF
pdf_path = folder_path / file_name
if not pdf_path.exists():
    # Try adding .pdf extension (for Name Change)
    pdf_path = folder_path / f"{file_name}.pdf"

# Convert to images (all pages)
images = pdf_to_images(pdf_path)  # Returns list of PIL Images

# Process each page
for page_num, image in enumerate(images):
    # OCR
    ocr_text = ocr_engine.extract_text(image)
    
    # LLM Extraction
    extracted = llm_processor.extract_fields(ocr_text, doc_type, context)
    
    all_pages_data.append(extracted)

# Merge pages
merged = merge_page_data(all_pages_data)
```

#### Step 4: Field Mapping
```python
# LLM fields use underscores: "ORGANIZATION_TYPE"
# Excel columns use spaces: "ORGANIZATION TYPE"

# Normalize and match
mapper = FieldMapper()
excel_row_data = mapper.map_to_excel_row(
    llm_fields=merged,
    excel_columns=headers,
    doc_type=doc_type
)

# Add metadata
excel_row_data["COMPUTER GENERATED DOCUMENT (YES/NO)?"] = "NO"
excel_row_data["Digilocker Document (Yes/No)?"] = ""
```

#### Step 5: Cell Filling
```python
# Merge with existing data (don't overwrite)
for col_idx, col_name in enumerate(headers):
    if col_name in excel_row_data:
        cell = worksheet.cell(row_idx, col_idx + 1)
        
        # Only fill if empty
        if not cell.value:
            cell.value = excel_row_data[col_name]
```

**Critical:** Never overwrite:
- registrationid
- file_name
- Any existing field values

#### Step 6: Save
```python
workbook.save(excel_path)
```

---

## 4. Document-Specific Approaches

### 4.1 Professional Registration
**Unique Challenge:** `issuing_officer` field added later.

**Extraction Strategy:**
```python
# Prompt includes:
"issuing_officer": "Name/designation of signing officer"
# Examples: "Registrar, WBMC", "Secretary", "Authorized Signatory"

# LLM looks for:
- Signature lines
- "Registrar", "Secretary" keywords
- Officer name near council seal
```

**Excel Fields:**
```
name, father_name, issuing_authority, issuing_officer,
registration_number, valid_from, valid_upto
```

### 4.2 Name Change Certificate
**Unique Challenge:** Finding OLD name when NEW name is known.

**Context-Aware Extraction:**
```python
# Get NEW name from Excel
new_name = excel_row["New Name"]

# Generate prompt with context
prompt = generate_name_change_prompt_with_context(ocr_text, new_name)

# Prompt tells LLM:
# "The new name is X. Find the OLD name (formerly known as...)"
```

**Excel Fields:**
```
New Name (pre-filled), Document Type, Date of Publication, Old Name (to extract)
```

**Why This Works:**
- Gazette format: "X, son of Y, formerly known as Z..."
- Without context: LLM might confuse X and Z
- With context: LLM knows X = new, must find Z = old

### 4.3 Disability Certificate
**Unique Challenge:** Complex medical terminology, percentage extraction.

**Extraction Strategy:**
```python
# Prompt includes medical terms:
"DISABILITY TYPE": "Locomotor/Visual/Hearing/Mental/Multiple"
"Percentage of Disability": "Extract percentage (e.g., '40%', '75%')"
"Medical Board": "Name of certifying medical board"
```

**Excel Fields:**
```
name, certificate_number, Certificate Type, ISSUING AUTHORITY,
Location, Medical Board, ISSUE DATE, DISABILITY TYPE,
Percentage of Disability, Reassessment Period/Valid Upto
```

### 4.4 Community Certificates (ST/OBC/SC/EWS)
**Unique Challenge:** Similar structure, different field names.

**Unified Approach:**
```python
# Common fields:
- name
- fathername (NOT father_name - no underscore!)
- caste
- central (state/UT)
- state
- district
- issue_date

# OBC adds:
- certificate_number
- Non_Creamy_Layer
- Validity
```

**Field Name Precision:** `fathername` vs `father_name` matters!

### 4.5 Experience Certificate
**Unique Challenge:** Date ranges, organization type inference.

**Extraction Strategy:**
```python
"FROM": "Look for 'from DD/MM/YYYY' or 'joined on'"
"TO": "Look for 'to DD/MM/YYYY' or 'relieved on'"
"ORGANIZATION TYPE": "Infer from context:
    - Ministry/Govt → Government
    - Ltd/Pvt → Private
    - PSU/Undertaking → PSU"
```

**Excel Fields:**
```
name, FROM, TO, ORGANIZATION TYPE, ISSUE DATE
```

---

## 5. Field Mapping Strategy

### 5.1 The Normalization Problem

**Challenge:** LLM uses underscores, Excel uses spaces.

```python
LLM Output:          Excel Column:
"ORGANIZATION_TYPE"  "ORGANIZATION TYPE"
"ISSUE_DATE"         "ISSUE DATE"
"fathername"         "fathername"
"father_name"        "father_name"
```

**Solution:** Normalize for comparison, but preserve original for Excel.

```python
def normalize_field_name(field):
    """Convert to lowercase, replace _ with space"""
    return field.lower().replace('_', ' ').strip()

# Matching:
normalize("ORGANIZATION_TYPE") == normalize("ORGANIZATION TYPE")
# Both become "organization type"

# But write to Excel with original column name:
excel_row["ORGANIZATION TYPE"] = value  # NOT "organization type"
```

### 5.2 Field Matching Algorithm

```python
def find_matching_column(llm_field, excel_columns):
    """Find Excel column that matches LLM field"""
    
    llm_normalized = normalize(llm_field)
    
    for excel_col in excel_columns:
        if normalize(excel_col) == llm_normalized:
            return excel_col  # Return original Excel column name
    
    # Fallback: exact match
    if llm_field in excel_columns:
        return llm_field
    
    return None  # No match found
```

### 5.3 Metadata Columns

**Always add default values:**
```python
metadata = {
    "COMPUTER GENERATED DOCUMENT (YES/NO)?": "NO",
    "Digilocker Document (Yes/No)?": ""  # Empty, not None, not "No"
}
```

**Why "NO" for COMPUTER GENERATED?**
- Default assumption: documents are scanned originals
- Computer-generated would require OCR text analysis
- Conservative default prevents false positives

**Why empty for Digilocker?**
- Excel format shows empty cells, not "No"
- Matches existing data format
- Allows manual filling if needed

---

## 6. Error Handling Philosophy

### 6.1 Graceful Degradation

**Principle:** Process what you can, log what you can't, never crash entirely.

```python
# Per-row try-catch
for row in rows_to_process:
    try:
        process_row(row)
        success_count += 1
    except Exception as e:
        logger.error(f"Row {row_idx} failed: {e}")
        failed_count += 1
        # Continue to next row

# System continues even if some rows fail
```

### 6.2 Failure Categories

**Category 1: File Not Found**
```python
if not pdf_path.exists():
    logger.error(f"PDF not found: {pdf_path}")
    return False  # Skip this row, continue to next
```
**Action:** Skip row, log error, process others.

**Category 2: OCR Failure**
```python
if len(ocr_text) < 10:
    logger.warning("Insufficient OCR text")
    # Still try LLM - might extract something
```
**Action:** Continue with what we have.

**Category 3: LLM Failure**
```python
if not llm_response:
    logger.error("LLM call failed")
    return {}  # Empty extraction
```
**Action:** Fill row with nulls, log failure.

**Category 4: Partial Extraction**
```python
# LLM extracted 3 out of 7 fields
extracted = {
    "name": "John Doe",
    "father_name": None,
    "registration_number": "12345",
    "valid_from": None,
    ...
}
# This is SUCCESS - partial data is better than none
```
**Action:** Fill what we have, leave rest empty.

### 6.3 Logging Strategy

**Three Levels:**
1. **INFO:** Normal progress
   ```
   Processing row 5: doc_123.pdf
   OCR: Extracted 1234 characters
   LLM: Extracted 6/7 fields
   ```

2. **WARNING:** Recoverable issues
   ```
   Page 2: Insufficient OCR text
   Field 'issuing_officer' not extracted
   ```

3. **ERROR:** Failures
   ```
   PDF not found: doc_999.pdf
   LLM call timed out after 1000s
   ```

---

## 7. Multi-Page PDF Strategy

### 7.1 Why Merge Instead of Split?

**Rationale:**
1. **Registration ID uniqueness** - One document = one ID
2. **Data completeness** - Info may span pages
3. **Excel row integrity** - One row per registration
4. **Downstream workflows** - Systems expect one record per ID

### 7.2 Merging Algorithm

**Strategy: First Non-Null Value Wins**

```python
def merge_page_data(all_pages_data):
    """Merge extractions from multiple pages"""
    
    merged = {}
    
    for page_data in all_pages_data:
        for field, value in page_data.items():
            # Take first non-null value
            if value and value != "null" and field not in merged:
                merged[field] = value
    
    return merged
```

**Example:**
```python
# Page 1 extraction
page1 = {
    "name": "Dr. A",
    "registration_number": "12345",
    "valid_from": None
}

# Page 2 extraction
page2 = {
    "name": "Dr. A",  # Duplicate
    "registration_number": "12345",  # Duplicate
    "valid_from": "01-01-2020"  # New info!
}

# Merged result
merged = {
    "name": "Dr. A",  # From page 1 (first)
    "registration_number": "12345",  # From page 1 (first)
    "valid_from": "01-01-2020"  # From page 2 (was null in page 1)
}
```

### 7.3 Alternative Strategies Considered

**Strategy A: Last Non-Null Value (Rejected)**
```python
# Problem: Later pages might have OCR errors
# Better to trust first clear extraction
```

**Strategy B: Majority Voting (Overkill)**
```python
# For 3 pages, if 2 say "Dr. A" and 1 says "Dr. B", use "Dr. A"
# Rejected: Too complex, minimal benefit
```

**Strategy C: Confidence Scoring (Future)**
```python
# LLM returns confidence per field
# Use highest confidence value
# Not implemented yet (LLM doesn't return confidence)
```

---

## 8. Excel Integration Approach

### 8.1 Why openpyxl?

**Alternatives Considered:**

| Library | Pros | Cons | Decision |
|---------|------|------|----------|
| pandas | Easy, familiar | Loses formatting, formulas | ❌ No |
| xlwings | Powerful, COM | Windows only, slow | ❌ No |
| openpyxl | Format-preserving, cross-platform | Verbose API | ✅ YES |
| xlrd/xlwt | Fast | Old, no .xlsx write | ❌ No |

**Why openpyxl wins:**
```python
# Preserves everything
workbook = openpyxl.load_workbook("file.xlsx")
# Modify cells
worksheet.cell(5, 3).value = "New Value"
# Save - formatting, formulas, colors all preserved
workbook.save("file.xlsx")
```

### 8.2 Cell Update Strategy

**Never Overwrite Rule:**
```python
for col_idx, col_name in enumerate(headers):
    cell = worksheet.cell(row_idx, col_idx + 1)
    
    # Check 1: Is this a protected column?
    if col_name.lower() in ['registrationid', 'file_name']:
        continue  # Never touch these
    
    # Check 2: Does cell already have data?
    if cell.value:
        continue  # Don't overwrite existing
    
    # Check 3: Do we have new data?
    if col_name in new_data:
        cell.value = new_data[col_name]  # Fill empty cell
```

### 8.3 Handling Excel Quirks

**Issue 1: 1-based indexing**
```python
# openpyxl uses 1-based indexing (like Excel)
row 1 = header
row 2 = first data row

# Python iteration is 0-based
for idx, row in enumerate(worksheet.iter_rows(min_row=2)):
    row_number = idx + 2  # Convert to Excel row number
```

**Issue 2: Column references**
```python
# Excel columns: A, B, C, ...
# openpyxl: 1, 2, 3, ...

# Column A (registrationid) = index 0 in Python, index 1 in openpyxl
col_idx_python = 0
col_idx_openpyxl = col_idx_python + 1
```

**Issue 3: Empty cells**
```python
# Excel empty cell can be:
cell.value == None       # True empty
cell.value == ""         # Empty string
cell.value == "null"     # String "null"

# Treat all as empty:
is_empty = not cell.value or str(cell.value).lower() == "null"
```

---

## 9. LLM Extraction Methodology

### 9.1 Prompt Engineering Principles

**Principle 1: Context is King**
```python
# Bad prompt:
"Extract name from this text"

# Good prompt:
"Extract the person's FULL NAME from this Professional Registration certificate.
Look for 'Name:', 'Dr.', 'Shri', or format 'SURNAME, FIRSTNAME'.
Example: MODAK, DR. PARADARSHI"
```

**Principle 2: JSON-Only Output**
```python
# End every prompt with:
"Return ONLY the JSON object, nothing else. No explanation, no preamble."

# Why: Easy parsing, no ambiguity
```

**Principle 3: Field Definitions**
```python
# Always define:
- What the field means
- Where to look for it
- Examples of valid values
- What to return if not found (null)
```

### 9.2 Model Selection: qwen2:1.5b

**Why This Model?**

| Aspect | Rating | Notes |
|--------|--------|-------|
| Speed | ⭐⭐⭐⭐⭐ | 1.5B params = fast on CPU |
| Accuracy | ⭐⭐⭐ | Good enough for structured extraction |
| Multilingual | ⭐⭐⭐⭐ | Handles English + Hindi well |
| Cost | ⭐⭐⭐⭐⭐ | Local, free |
| Reliability | ⭐⭐⭐⭐ | Stable, consistent |

**Alternative Models Considered:**
- **GPT-4:** More accurate, but expensive, API dependency
- **Llama 3 8B:** More accurate, but 4x slower on CPU
- **Mistral 7B:** Good, but overkill for structured extraction

**Trade-off Accepted:** Slightly lower accuracy for much faster speed.

### 9.3 Response Parsing

**Challenge:** LLM might return:
```
Here's the extracted data:
```json
{
  "name": "John Doe",
  "registration_number": "12345"
}
```
```

**Solution: Multi-stage parsing**
```python
def parse_llm_response(text):
    # Stage 1: Try direct JSON parse
    try:
        return json.loads(text)
    except:
        pass
    
    # Stage 2: Extract from markdown code blocks
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except:
            pass
    
    # Stage 3: Find any JSON object
    matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
    for match in matches:
        try:
            return json.loads(match)
        except:
            continue
    
    # Stage 4: Give up
    return None
```

### 9.4 Timeout Handling

**Problem:** LLM on CPU can take 10-30 seconds per page.

**Solution:**
```python
# 1000 second timeout (16.67 minutes)
response = requests.post(
    llm_endpoint,
    json=payload,
    timeout=1000
)
```

**Why 1000 seconds?**
- CPU inference is slow
- Complex documents need time
- Better than crash

**Future Optimization:** Move to GPU (10x faster).

---

## 10. Testing & Validation

### 10.1 Test Strategy

**Level 1: Unit Tests**
```python
# Test field mapper
def test_field_normalization():
    assert normalize("ORGANIZATION_TYPE") == "organization type"
    assert normalize("father_name") == "father name"

# Test Excel loading
def test_excel_load():
    wb, ws, headers = load_excel("test.xlsx")
    assert "registrationid" in headers
```

**Level 2: Integration Tests**
```python
# Test single PDF processing
def test_process_single_pdf():
    result = process_pdf("test_doc.pdf", "Experience Certificate")
    assert "name" in result
    assert result["name"] is not None
```

**Level 3: End-to-End Tests**
```python
# Test full folder processing
def test_batch_processing():
    processor = ExcelBatchProcessor("test_folder")
    results = processor.run()
    assert results['success'] == True
    assert results['successful'] > 0
```

### 10.2 Test Data

**Required Test Files:**
1. **Minimal Excel:** 1-2 rows, all fields empty except reg_id and file_name
2. **Sample PDFs:** 1 PDF per document type
3. **Edge Cases:**
   - Multi-page PDF
   - Name Change with known new name
   - Poor quality scan
   - Missing PDF

### 10.3 Success Metrics

**Extraction Quality:**
- **Field Accuracy:** >80% fields extracted correctly
- **Character Accuracy:** >95% OCR accuracy on clear scans
- **Processing Speed:** <30 seconds per page on CPU

**System Reliability:**
- **Completion Rate:** >95% PDFs processed (not crashed)
- **Data Preservation:** 100% existing Excel data preserved
- **Format Integrity:** Excel formatting maintained after save

---

## 11. Folder-to-Document-Type Mapping

### 11.1 The Mapping Table

```python
FOLDER_TO_DOCTYPE = {
    "age_relaxation": "Age Relaxation",
    "Disability_certificate": "Disability Certificate",
    "dob": "DOB Certificate",
    "education": "Education Certificate",
    "experience": "Experience Certificate",
    "Matriculation": "Matriculation Certificate",
    "Name change": "Name Change Certificate",
    "obc": "OBC Community",
    "Photo ID": "Photo ID",
    "professional_registration": "Professional Registration",
    "sc": "SC Community",
    "st": "ST Community",
    "Writing_extremity": "Writing Extremity"
}

FOLDER_TO_EXCEL = {
    "age_relaxation": "OCR-SHEET_AGE_RELAX_RESULT_FORMAT.xlsx",
    "Disability_certificate": "OCR_Disability_certificate.xlsx",
    "dob": "DOB-SHEET-RESULT-FORMAT.xlsx",
    "education": "edu_sheet.xlsx",
    "experience": "OCR-SHEET_EXP.xlsx",
    "Matriculation": "OCR_Matriculation_certificate.xlsx",
    "Name change": "OCR_Name_change_certificate.xlsx",
    "obc": "OBC_sheet.xlsx",
    "Photo ID": "OCR_Photo_ID.xlsx",
    "professional_registration": "professional_sheet.xlsx",
    "sc": "sc_sheet.xlsx",
    "st": "st_sheet.xlsx",
    "Writing_extremity": "Writing_Extremity_OCR.xlsx"
}
```

### 11.2 Auto-Detection Logic

```python
# User provides folder path
folder_path = "D:/IDP_101/data/professional_registration"

# System extracts folder name
folder_name = os.path.basename(folder_path)  # "professional_registration"

# Auto-detect document type
doc_type = FOLDER_TO_DOCTYPE[folder_name]  # "Professional Registration"

# Auto-detect Excel file
excel_file = FOLDER_TO_EXCEL[folder_name]  # "professional_sheet.xlsx"

# Construct full Excel path
excel_path = os.path.join(folder_path, excel_file)
```

**Benefits:**
- User only provides folder path
- No manual configuration needed
- Reduces errors from typos

---

## 12. Future Enhancements

### 12.1 Performance Improvements
1. **GPU Acceleration:** Move Ollama to GPU (10x faster)
2. **Batch Processing:** Process multiple PDFs in parallel
3. **Model Optimization:** Quantize model for faster inference

### 12.2 Accuracy Improvements
1. **Confidence Scores:** Track LLM confidence per field
2. **Validation Rules:** Post-extraction validation (e.g., date format)
3. **Human-in-the-Loop:** Flag low-confidence extractions for review

### 12.3 Feature Additions
1. **Multi-Excel Support:** Process multiple folders in one run
2. **Progress Dashboard:** Real-time web UI showing progress
3. **Error Report:** Detailed PDF with extraction failures

---

## 13. Critical Success Factors

### What Makes This System Work?

1. **Excel-First Design:** Respects existing workflow, doesn't force new one
2. **Context-Aware Extraction:** Uses available data (like New Name) to improve accuracy
3. **Graceful Degradation:** Partial success better than total failure
4. **Field Mapping Intelligence:** Handles naming variations automatically
5. **Multi-Page Strategy:** Merges data for completeness
6. **No Overwrites:** Preserves manual corrections and existing data

### What Could Break It?

1. **LLM Unavailable:** System requires Ollama running
2. **Excel Format Changes:** Column renames would break mapping
3. **PDF Corruption:** Unreadable PDFs cause failures
4. **Memory Limits:** Very large PDFs could crash
5. **Timeout Issues:** Extremely slow CPU could time out

---

## 14. Usage Guide

### 14.1 Running Batch Processing

```bash
# Single folder
python batch_processor.py D:/IDP_101/data/professional_registration

# Or using test script
python test_batch.py D:/IDP_101/data/experience

# List available folders
python test_batch.py --list D:/IDP_101/data
```

### 14.2 Expected Output

```
================================================================================
EXCEL BATCH PROCESSOR - Starting
================================================================================
Folder: D:/IDP_101/data/professional_registration
Document Type: Professional Registration
Excel File: professional_sheet.xlsx

Found 8 rows to process

================================================================================
Processing PDFs...
================================================================================

[1/8] Row 2: 3b9q8ea9_prof_12345.pdf
  Converted to 2 pages
  Processing page 1/2
    OCR: Extracted 1234 characters
    LLM: Extracted 7/7 fields
  Processing page 2/2
    OCR: Extracted 987 characters
    LLM: Extracted 6/7 fields
  Merged data from 2 pages: 7 fields
  ✓ Row 2 updated successfully

[2/8] Row 3: 3chiigj2_prof_23456.pdf
...

================================================================================
BATCH PROCESSING COMPLETE!
================================================================================
Total rows processed: 8
Successful: 7
Failed: 1
Duration: 245.3 seconds (4.1 minutes)
Excel file: D:/IDP_101/data/professional_registration/professional_sheet.xlsx
================================================================================
```

---

## 15. Conclusion

This system represents a **pragmatic approach** to document processing:

**Not trying to be:**
- Perfect (80% accuracy is acceptable)
- Fastest (CPU-based is fine)
- Fully automated (human verification expected)

**Trying to be:**
- **Reliable:** Handles errors gracefully
- **Respectful:** Preserves existing data
- **Intelligent:** Uses context to improve accuracy
- **Practical:** Solves real workflow needs

**Key Innovation:** Context-aware extraction (Name Change) shows that understanding the workflow enables better AI.

**Result:** A working system that fills Excel files with extracted document data, ready for human review and production use.

---

**Document Version:** 1.0  
**Last Updated:** January 31, 2025  
**System Status:** Production Ready ✅
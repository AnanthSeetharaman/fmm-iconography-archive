# FMM System Rules & User Directives

## 1. Download Policy: Strict PDF Only (NO DIRECT IMAGES)
> [!IMPORTANT]
> **USER DIRECTIVE / HARD SYSTEM CONSTRAINT:**
> **All downloads across the application must strictly and exclusively be PDF format. Direct image downloads (.png, .jpg, etc.) are strictly forbidden.**

### Detailed Rules:
1. **Never offer or allow direct image downloads** (.png, .jpeg, etc.) to users anywhere in the UI or API.
2. **Individual Plates:** Must always be downloaded as a **single-plate PDF** (e.g. `panchaloha_primer_plate_01_foundations.pdf`), containing the high-res 300 DPI plate image rendered into a clean, unwatermarked archival PDF folio.
3. **Studies & Series:** Download as structured or images-only PDFs.
4. **UI Labels:** Buttons must clearly state "Plate PDF", "Download Plate PDF", "Series PDF", or "Download as PDF". Never display "Download Image".
5. **Backend Guard:** In `/api/plates/{plate_id}/download`, always force `format_type="pdf"` regardless of client request parameters.

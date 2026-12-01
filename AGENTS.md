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


## 2. Mandatory Acceptance Testing & Multi-Viewport QA Policy
> [!IMPORTANT]
> **USER DIRECTIVE / QUALITY GATE:**
> **For every specification with acceptance test cases and every major deployment involving new screens or functions:**
> 1. **Never skip acceptance test cases:** Execute and record Pass/Fail/N/A evidence for *all* acceptance scenarios provided in the specification before signing off.
> 2. **Multi-Viewport & Dual-Theme QA:** Verify all new or modified screens across:
>    - **Desktop:** `1440×900`
>    - **Tablet:** iPad Portrait (`768×1024`), iPad Air Portrait (`820×1180`), and iPad / Surface Landscape (`1024×768`)
>    - **Mobile:** `390×844` (and `320px`/`375px` where specified)
>    in **both Light Mode and Dark Mode**, confirming zero horizontal overflow, clean header/grid layout, legible contrast, and zero console errors.

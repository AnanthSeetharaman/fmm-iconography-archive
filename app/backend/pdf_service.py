import io
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

STORAGE_DIR = Path(__file__).resolve().parent / "storage"
PDF_CACHE_DIR = STORAGE_DIR / "pdf_cache"
# Versioned cache dirs: bumping WATERMARK_CACHE_VERSION guarantees older cached PDFs are never served
WATERMARK_CACHE_VERSION = "wm2"
SERIES_PDF_CACHE_DIR = PDF_CACHE_DIR / f"series_{WATERMARK_CACHE_VERSION}"
PLATES_CACHE_DIR = PDF_CACHE_DIR / f"plates_{WATERMARK_CACHE_VERSION}"
RAW_IMAGES_CACHE_DIR = PDF_CACHE_DIR / "raw_images"

# Ensure cache directories exist
for _dir in [SERIES_PDF_CACHE_DIR, PLATES_CACHE_DIR, RAW_IMAGES_CACHE_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)

MAX_DIMENSION = 2200  # Cap very large images to keep PDF size reasonable

# Mandatory watermark carried on every page of every downloaded PDF
PDF_WATERMARK_TEXT = "Indian Iconography Archives | \u00a9 Five Metal Masonry"

_WATERMARK_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

_WATERMARK_BOLD_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _load_watermark_font(size: int, bold: bool = False):
    candidates = _WATERMARK_BOLD_FONT_CANDIDATES + _WATERMARK_FONT_CANDIDATES if bold else _WATERMARK_FONT_CANDIDATES
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def apply_pdf_watermark(img: Image.Image) -> Image.Image:
    """
    Stamps the archival watermark onto a page image: a subtle footer band
    (bottom-right) plus a faint diagonal centre mark, so the attribution
    survives cropping without obscuring the plate.
    """
    base = img.convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Footer band watermark (legible attribution)
    foot_size = max(14, int(min(w, h) * 0.022))
    f_foot = _load_watermark_font(foot_size)
    bbox = draw.textbbox((0, 0), PDF_WATERMARK_TEXT, font=f_foot)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = max(8, int(foot_size * 0.6))
    margin = max(12, int(min(w, h) * 0.02))
    x1, y1 = w - margin, h - margin
    x0, y0 = x1 - tw - pad * 2, y1 - th - pad * 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=pad, fill=(20, 16, 12, 150))
    draw.text((x0 + pad - bbox[0], y0 + pad - bbox[1]), PDF_WATERMARK_TEXT, font=f_foot, fill=(245, 235, 215, 235))

    # 2. Diagonal centre watermark (clearly visible & crop-resistant), auto-sized to fit within the page
    diag_size = max(20, int(min(w, h) * 0.052))
    while True:
        f_diag = _load_watermark_font(diag_size, bold=True)
        dbox = draw.textbbox((0, 0), PDF_WATERMARK_TEXT, font=f_diag)
        dw, dh = dbox[2] - dbox[0], dbox[3] - dbox[1]
        stamp = Image.new("RGBA", (dw + 24, dh + 24), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        # Subtle light offset + rich dark bronze fill so watermark reads cleanly on both parchment and dark plates
        sd.text((13 - dbox[0], 13 - dbox[1]), PDF_WATERMARK_TEXT, font=f_diag, fill=(255, 248, 234, 65))
        sd.text((12 - dbox[0], 12 - dbox[1]), PDF_WATERMARK_TEXT, font=f_diag, fill=(56, 38, 18, 118))
        stamp = stamp.rotate(30, expand=True, resample=Image.BICUBIC)
        if (stamp.width <= w * 0.88 and stamp.height <= h * 0.88) or diag_size <= 14:
            break
        diag_size = int(diag_size * 0.9)
    sx, sy = (w - stamp.width) // 2, (h - stamp.height) // 2
    overlay.alpha_composite(stamp, (max(0, sx), max(0, sy)))

    return Image.alpha_composite(base, overlay).convert("RGB")


def sanitize_filename_part(text: str, default: str = "item") -> str:
    """Produce a clean, lowercased snake_case string for filenames."""
    if not text:
        return default
    cleaned = text.lower()
    cleaned = re.sub(r'[\s\-—_]+', '_', cleaned)
    cleaned = re.sub(r'[^a-z0-9_]', '', cleaned)
    cleaned = cleaned.strip('_')
    return cleaned or default


def _resolve_image_path(image_url: Optional[str]) -> Optional[Path]:
    """
    Map an image_url to a local file on disk.
    If it is a remote HTTP/HTTPS URL (e.g. Google Cloud Storage), download and cache it locally in RAW_IMAGES_CACHE_DIR.
    """
    if not image_url:
        return None

    # Absolute path already on disk
    try:
        p = Path(image_url)
        if p.is_absolute() and p.exists() and p.is_file():
            return p
    except Exception:
        pass

    # Remote URL (GCS / Cloud Storage)
    if image_url.startswith("http://") or image_url.startswith("https://"):
        parsed = urllib.parse.urlparse(image_url)
        path_part = urllib.parse.unquote(parsed.path).lstrip("/")
        if "images/" in path_part:
            path_part = path_part.split("images/", 1)[-1]
        
        # Build local cached target
        cached_file = RAW_IMAGES_CACHE_DIR / path_part
        if cached_file.exists() and cached_file.is_file() and cached_file.stat().st_size > 1000:
            return cached_file

        # Download from GCS / web
        try:
            cached_file.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(
                image_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FMM-Iconography/1.0"}
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
                if data and len(data) > 100:
                    cached_file.write_bytes(data)
                    return cached_file
        except Exception as e:
            print(f"[pdf] Error downloading remote image {image_url}: {e}")
            return None

    # Local relative storage paths
    clean = image_url.lstrip("/")
    if clean.startswith("storage/"):
        clean = clean.replace("storage/", "", 1)

    candidates = [
        STORAGE_DIR / clean,
        STORAGE_DIR / "images" / clean,
        Path(__file__).resolve().parent.parent / "frontend" / image_url.lstrip("/").split("?", 1)[0],
    ]
    for c in candidates:
        if c.exists() and c.is_file():
            return c

    return None


def _load_image_for_pdf(path: Path) -> Optional[Image.Image]:
    """Open an image, flatten transparency onto white, convert to RGB, downscale if huge."""
    try:
        img = Image.open(path)
        img.load()
    except Exception as e:
        print(f"[pdf] Could not open image {path}: {e}")
        return None

    # Flatten alpha / palette transparency onto white
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    # Downscale oversized images
    if max(img.size) > MAX_DIMENSION:
        img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.LANCZOS)

    return img


def stamp_pdf_license_footer(img: Image.Image, footer_text: str) -> Image.Image:
    """Appends a clean, subtle archival license footer strip to the bottom margin of a PDF page."""
    if not footer_text or not str(footer_text).strip():
        return img
    import os
    from PIL import ImageDraw, ImageFont
    base = img.convert("RGB")
    w, h = base.size
    bar_h = max(32, int(h * 0.026))
    canvas = Image.new("RGB", (w, h + bar_h), (20, 16, 12))
    canvas.paste(base, (0, 0))
    draw = ImageDraw.Draw(canvas)
    font_size = max(12, int(bar_h * 0.44))
    font = None
    for fpath in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
    ]:
        if os.path.exists(fpath):
            try:
                font = ImageFont.truetype(fpath, font_size)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()
    draw.line([(0, h), (w, h)], fill=(180, 140, 74), width=1)
    try:
        bbox = draw.textbbox((0, 0), footer_text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except Exception:
        tw, th = len(footer_text) * 7, 14
    tx = max(12, (w - tw) // 2)
    ty = h + max(4, (bar_h - th) // 2)
    draw.text((tx, ty), footer_text, fill=(212, 198, 174), font=font)
    return canvas


def generate_image_only_pdf(
    image_urls: List[str],
    target_path: Optional[Path] = None,
    license_footer: Optional[str] = None,
) -> io.BytesIO:
    """
    Build a PDF containing the plate images — one image per page, each page sized
    to its image — with the mandatory archival watermark and optional license footer stamped on every page.
    Optionally saves directly to target_path on disk for persistent caching.
    """
    pages: List[Image.Image] = []
    for url in image_urls:
        path = _resolve_image_path(url)
        if not path:
            print(f"[pdf] Skipping missing image: {url}")
            continue
        img = _load_image_for_pdf(path)
        if img is not None:
            stamped = apply_pdf_watermark(img)
            if license_footer:
                stamped = stamp_pdf_license_footer(stamped, license_footer)
            pages.append(stamped)

    buffer = io.BytesIO()
    if not pages:
        # Nothing resolved — emit a single blank (watermarked) page so the response is a valid PDF
        blank = apply_pdf_watermark(Image.new("RGB", (1240, 1754), (255, 255, 255)))
        if target_path:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            blank.save(str(target_path), format="PDF")
        blank.save(buffer, format="PDF")
        buffer.seek(0)
        return buffer

    if target_path:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        pages[0].save(
            str(target_path),
            format="PDF",
            save_all=True,
            append_images=pages[1:],
            resolution=150.0,
        )

    pages[0].save(
        buffer,
        format="PDF",
        save_all=True,
        append_images=pages[1:],
        resolution=150.0,
    )
    buffer.seek(0)
    return buffer


def get_or_create_series_pdf(series_slug: str, image_urls: List[str], force_rebuild: bool = False) -> Tuple[Path, str]:
    """
    Returns the cached series PDF path and its canonical filename.
    Format: {series_slug}.pdf (e.g. panchaloha_primer.pdf, tala.pdf, mythics.pdf)
    """
    safe_name = sanitize_filename_part(series_slug, "series")
    canonical_filename = f"{safe_name}.pdf"
    cached_pdf = SERIES_PDF_CACHE_DIR / canonical_filename

    # If cached and healthy (> 50KB for multi-page PDF), serve immediately
    if not force_rebuild and cached_pdf.exists() and cached_pdf.is_file() and cached_pdf.stat().st_size > 50000:
        return cached_pdf, canonical_filename

    print(f"[pdf] Generating and caching full series PDF: {canonical_filename} ({len(image_urls)} plates)...")
    generate_image_only_pdf(image_urls, target_path=cached_pdf)
    return cached_pdf, canonical_filename


def get_or_create_plate_file(
    plate_id: str,
    series_slug: str,
    slide_number: int,
    slide_title: str,
    image_url: str,
    format_type: str = "image"
) -> Tuple[Path, str, str]:
    """
    Download/retrieve individual plate with canonical naming convention:
    {series_slug}_plate_{slide_number:02d}_{sanitized_title}.{ext}
    Returns (file_path, filename, media_type).
    """
    clean_series = sanitize_filename_part(series_slug, "series")
    clean_title = sanitize_filename_part(slide_title, f"plate_{slide_number:02d}")
    
    series_plates_dir = PLATES_CACHE_DIR / clean_series
    series_plates_dir.mkdir(parents=True, exist_ok=True)

    local_img_path = _resolve_image_path(image_url)
    if not local_img_path or not local_img_path.exists():
        raise FileNotFoundError(f"Could not resolve plate image from {image_url}")

    if format_type == "pdf":
        canonical_filename = f"{clean_series}_plate_{slide_number:02d}_{clean_title}.pdf"
        target_pdf = series_plates_dir / canonical_filename
        if not target_pdf.exists() or target_pdf.stat().st_size < 1000:
            generate_image_only_pdf([str(local_img_path)], target_path=target_pdf)
        return target_pdf, canonical_filename, "application/pdf"
    else:
        # Default high-res image format (.png / .jpeg)
        ext = local_img_path.suffix.lower() or ".png"
        canonical_filename = f"{clean_series}_plate_{slide_number:02d}_{clean_title}{ext}"
        target_img = series_plates_dir / canonical_filename
        if not target_img.exists() or target_img.stat().st_size < 1000:
            target_img.write_bytes(local_img_path.read_bytes())
        
        media_type = "image/png" if ext == ".png" else "image/jpeg"
        return target_img, canonical_filename, media_type


def generate_study_pdf(study_data: Dict[str, Any], user_email: str = "") -> io.BytesIO:
    """
    Images-only PDF for a single study: every slide/plate image, one per page,
    in slide order. No captions, OCR text, metadata tables, or watermarks.
    """
    slides = study_data.get("slides", []) or []
    image_urls = [sl.get("image_url") for sl in slides if sl.get("image_url")]
    return generate_image_only_pdf(image_urls)

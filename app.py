import streamlit as st
import pymupdf
import pikepdf
import pandas as pd
import io
import re
import json
from datetime import datetime
from collections import Counter

try:
    from spellchecker import SpellChecker
except ImportError:
    SpellChecker = None


st.set_page_config(
    page_title="AccessMate",
    page_icon="♿",
    layout="wide"
)

st.markdown("""

<style>
:root {
  --am-bg: __AM_BG__;
  --am-accent: __AM_ACCENT__;
  --am-text: __AM_TEXT__;
  --am-panel: #14223A;
  --am-line: rgba(145, 190, 235, .24);
}
.stApp {
  background:
    radial-gradient(ellipse at 8% 2%, color-mix(in srgb, var(--am-accent) 18%, transparent), transparent 36%),
    radial-gradient(ellipse at 92% 8%, rgba(126, 78, 214, .16), transparent 32%),
    linear-gradient(145deg, var(--am-bg), #0A1527 58%, #11162B);
  color: var(--am-text);
}
[data-testid="stHeader"] { background: rgba(5, 12, 24, .35); }
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0B1830 0%, #10152B 100%);
  border-right: 1px solid var(--am-line);
}
[data-testid="stSidebar"] * { color: #EAF2FF; }
.block-container { max-width: 1450px; padding-top: 2rem; padding-bottom: 3rem; }
h1, h2, h3 { color: var(--am-text) !important; letter-spacing: -.025em; }
h2 { margin-top: 1.35rem !important; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stCaptionContainer"] { color: var(--am-text); opacity: .88; }

.am-hero {
  position: relative; overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--am-accent) 34%, transparent);
  border-radius: 26px; padding: 30px 34px; margin: 0 0 20px 0;
  background: linear-gradient(125deg, rgba(21, 48, 82, .96), rgba(36, 29, 75, .90));
  box-shadow: 0 22px 55px rgba(0,0,0,.32), inset 0 1px 0 rgba(255,255,255,.10);
  transform: perspective(1000px) rotateX(1deg);
}
.am-hero:before {
  content: ""; position: absolute; width: 260px; height: 260px; right: -65px; top: -110px;
  border-radius: 50%; background: radial-gradient(circle, color-mix(in srgb, var(--am-accent) 34%, transparent), transparent 70%);
  filter: blur(5px); pointer-events: none;
}
.am-kicker { text-transform: uppercase; letter-spacing: .18em; font-size: .72rem; font-weight: 700; color: #A8E8FF; margin-bottom: 10px; }
.am-title { font-size: clamp(2.1rem, 4vw, 3.6rem); line-height: 1.03; font-weight: 850; color: #FFFFFF; text-shadow: 0 5px 22px rgba(70,160,255,.24); margin: 0; }
.am-subtitle { color: #E0EBFA; font-size: 1.02rem; margin-top: 12px; max-width: 760px; }
.am-chip { display: inline-block; margin-top: 16px; padding: 7px 12px; border-radius: 999px; border: 1px solid color-mix(in srgb, var(--am-accent) 40%, transparent); background: rgba(103,213,255,.10); color: #D6F5FF; font-size: .78rem; }

[data-testid="stFileUploader"] section {
  border: 1px dashed color-mix(in srgb, var(--am-accent) 68%, transparent) !important;
  border-radius: 20px !important;
  background: linear-gradient(145deg, rgba(20, 42, 69, .90), rgba(18, 24, 48, .88)) !important;
  box-shadow: 0 14px 35px rgba(0,0,0,.20), inset 0 1px 0 rgba(255,255,255,.06);
  transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}
[data-testid="stFileUploader"] section:hover {
  transform: translateY(-2px); border-color: var(--am-accent) !important;
  box-shadow: 0 18px 42px rgba(37, 143, 224, .17);
}
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p { color: #EAF2FF !important; opacity: 1 !important; }
[data-testid="stFileUploader"] button {
  background: linear-gradient(135deg, var(--am-accent), #6556C8) !important;
  color: #07111F !important; border: 1px solid rgba(190, 235, 255, .55) !important;
  border-radius: 12px !important; font-weight: 700 !important;
}
[data-testid="stFileUploader"] button:hover { filter: brightness(1.08); transform: translateY(-1px); }

.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] button {
  border: 1px solid color-mix(in srgb, var(--am-accent) 48%, transparent);
  border-radius: 13px; color: #07111F;
  background: linear-gradient(135deg, var(--am-accent), #9A8CFF);
  box-shadow: 0 8px 22px rgba(36, 100, 190, .22), inset 0 1px 0 rgba(255,255,255,.18);
  font-weight: 700; transition: transform .18s ease, box-shadow .18s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] button:hover {
  transform: translateY(-2px); box-shadow: 0 14px 30px rgba(54, 123, 222, .32);
}
[data-testid="stMetric"] {
  border: 1px solid var(--am-line); border-radius: 18px; padding: 17px 18px;
  background: linear-gradient(145deg, rgba(26, 45, 72, .92), rgba(16, 24, 45, .90));
  box-shadow: 0 12px 28px rgba(0,0,0,.22), inset 0 1px 0 rgba(255,255,255,.07);
  transition: transform .18s ease, box-shadow .18s ease;
}
[data-testid="stMetric"]:hover { transform: translateY(-3px); box-shadow: 0 20px 36px rgba(0,0,0,.30); }
[data-testid="stMetricLabel"] { color: #C5D7F0 !important; }
[data-testid="stMetricValue"] { color: #F6FBFF !important; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border: 1px solid var(--am-line); border-radius: 15px; overflow: hidden; }
[data-testid="stExpander"] { border: 1px solid var(--am-line); border-radius: 15px; background: rgba(14, 26, 46, .48); }

/* Light info/warning boxes with high-contrast dark text */
[data-testid="stAlert"] {
  background: #EAF2FF !important;
  border: 1px solid #C4D6F0 !important;
  border-radius: 15px !important;
}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
[data-testid="stAlert"] p,
[data-testid="stAlert"] div,
[data-testid="stAlert"] span {
  color: #101827 !important; opacity: 1 !important;
}
[data-testid="stAlert"] svg { color: #263A58 !important; }

.stSelectbox label, .stTextInput label, .stCheckbox label, .stRadio label,
.stMultiSelect label, .stNumberInput label, .stDateInput label { color: var(--am-text) !important; }
input, textarea, [data-baseweb="select"] > div { border-radius: 11px !important; }
hr { border-color: rgba(157,190,255,.20) !important; }
@media (max-width: 700px) {
  .block-container { padding: 1rem .8rem 2rem; }
  .am-hero { padding: 23px 20px; border-radius: 22px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *:before, *:after { transition: none !important; animation: none !important; transform: none !important; }
}
</style>

""".replace("__AM_BG__", "#0B1425")
  .replace("__AM_ACCENT__", "#54C8F5")
  .replace("__AM_TEXT__", "#EAF2FF"), unsafe_allow_html=True)



# ============================================================
# PDF HELPERS
# ============================================================

def safe_get(obj, key, default=None):
    try:
        return obj.get(key, default)
    except Exception:
        return default


def obj_key(obj):
    try:
        og = obj.objgen
        if og and og != (0, 0):
            return f"{og[0]}:{og[1]}"
    except Exception:
        pass
    return str(id(obj))


def pdf_string(value):
    if value is None:
        return ""
    try:
        return str(value)
    except Exception:
        return ""


def page_number_from_ref(pg, page_lookup):
    if pg is None:
        return None
    return page_lookup.get(obj_key(pg))


def add_finding(
    findings,
    code,
    area,
    severity,
    page,
    element,
    finding,
    action,
    confidence="Automated / heuristic"
):
    findings.append({
        "Code": code,
        "Area": area,
        "Severity": severity,
        "Page": page if page is not None else "Document",
        "Element": element,
        "Finding": finding,
        "Suggested action": action,
        "Confidence": confidence
    })


# ============================================================
# PDF INSPECTION
# ============================================================

def inspect_pdf(data, filename="PDF"):

    findings = []
    page_rows = []
    headings = []
    tag_counts = Counter()
    metadata = {}

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
        qpdf = pikepdf.open(io.BytesIO(data))
    except Exception as error:
        return {"error": str(error)}

    root = qpdf.Root
    info = qpdf.docinfo

    metadata = {
        "Title": pdf_string(safe_get(info, "/Title")),
        "Author": pdf_string(safe_get(info, "/Author")),
        "Subject": pdf_string(safe_get(info, "/Subject")),
        "Language": pdf_string(safe_get(root, "/Lang")),
    }

    # Metadata checks
    if not metadata["Title"].strip():
        add_finding(
            findings,
            "META_TITLE",
            "Metadata",
            "High",
            None,
            "Document title",
            "PDF document title is missing.",
            "Add a meaningful document title in PDF properties."
        )

    if not metadata["Language"].strip():
        add_finding(
            findings,
            "META_LANG",
            "Metadata",
            "High",
            None,
            "Document language",
            "PDF language is missing.",
            "Set the document's primary language."
        )

    marked_info = safe_get(root, "/MarkInfo")
    marked = bool(safe_get(marked_info, "/Marked", False))

    if not marked:
        add_finding(
            findings,
            "PDF_NOT_MARKED",
            "Structure",
            "High",
            None,
            "Tagged PDF",
            "PDF does not indicate that it is marked/tagged.",
            "Create or repair the PDF tag structure."
        )

    struct_root = safe_get(root, "/StructTreeRoot")

    if struct_root is None:
        add_finding(
            findings,
            "NO_STRUCTURE_TREE",
            "Structure",
            "High",
            None,
            "Structure tree",
            "PDF structure tree is missing.",
            "Add a logical structure tree to the PDF."
        )

    # Page object lookup
    page_lookup = {}

    try:
        for page_no, page in enumerate(qpdf.pages, start=1):
            page_lookup[obj_key(page.obj)] = page_no
    except Exception:
        pass

    # Page-by-page analysis
    for page_no, page in enumerate(doc, start=1):

        text = page.get_text("text") or ""
        word_count = len(re.findall(r"\S+", text))

        images = page.get_images(full=True)
        image_area = 0

        for image_info in images:
            try:
                xref = image_info[0]
                for rect in page.get_image_rects(xref):
                    image_area += max(0, rect.width) * max(0, rect.height)
            except Exception:
                pass

        page_area = max(1, page.rect.width * page.rect.height)
        image_coverage = min(1, image_area / page_area)

        if word_count < 5 and image_coverage > 0.70:
            page_type = "Likely scanned page"

            add_finding(
                findings,
                "PAGE_SCAN",
                "OCR",
                "Review",
                page_no,
                "Page content",
                "Page has very little extractable text and high image coverage.",
                "Check whether OCR is needed and verify OCR reading order.",
                "Heuristic"
            )

        elif word_count < 5:
            page_type = "Very little text"

            add_finding(
                findings,
                "PAGE_LOW_TEXT",
                "Content",
                "Review",
                page_no,
                "Page content",
                "Very little extractable text was found on this page.",
                "Check whether the page is blank, image-only, or text extraction failed.",
                "Heuristic"
            )

        else:
            page_type = "Selectable text"

        # Table detection
        try:
            table_count = len(page.find_tables().tables)
        except Exception:
            table_count = 0

        if table_count:
            add_finding(
                findings,
                "TABLE_REVIEW",
                "Tables",
                "Review",
                page_no,
                "Table",
                f"Approximately {table_count} table(s) detected on this page.",
                "Check table tags, header cells, and header associations.",
                "Heuristic"
            )

        page_rows.append({
            "Page": page_no,
            "Extractable words": word_count,
            "Images": len(images),
            "Image coverage": f"{image_coverage:.0%}",
            "Tables detected": table_count,
            "Page type": page_type
        })

        # Reading order always needs human verification
        add_finding(
            findings,
            "READING_ORDER_REVIEW",
            "Reading order",
            "Review",
            page_no,
            "Page reading order",
            "Reading order cannot be fully confirmed automatically.",
            "Read the page with a screen reader and verify the order.",
            "Human review"
        )

    # ========================================================
    # STRUCTURE TREE CHECKS
    # ========================================================

    tagged_pages = set()
    structure_headings = []

    def descendant_pages(node, depth=0, visited=None):

        if node is None or depth > 80:
            return set()

        if visited is None:
            visited = set()

        if isinstance(node, pikepdf.Array):
            result = set()
            for child in node:
                result.update(
                    descendant_pages(child, depth + 1, visited)
                )
            return result

        if not isinstance(node, pikepdf.Dictionary):
            return set()

        key = obj_key(node)

        if key in visited:
            return set()

        visited.add(key)

        result = set()

        pg = safe_get(node, "/Pg")

        if pg is not None:
            page_no = page_number_from_ref(pg, page_lookup)
            if page_no:
                result.add(page_no)

        kids = safe_get(node, "/K")

        if kids is not None:
            result.update(
                descendant_pages(kids, depth + 1, visited)
            )

        return result

    visited_nodes = set()

    def walk_structure(node, inherited_page=None, depth=0):

        if node is None or depth > 100:
            return

        if isinstance(node, pikepdf.Array):
            for child in node:
                walk_structure(child, inherited_page, depth + 1)
            return

        if not isinstance(node, pikepdf.Dictionary):
            return

        key = obj_key(node)

        if key in visited_nodes:
            return

        visited_nodes.add(key)

        role_obj = safe_get(node, "/S")
        role = pdf_string(role_obj).lstrip("/") if role_obj else ""

        pg = safe_get(node, "/Pg")
        page_no = page_number_from_ref(pg, page_lookup) or inherited_page

        kids = safe_get(node, "/K")

        if page_no is None and kids is not None:
            pages = descendant_pages(kids)

            if len(pages) == 1:
                page_no = next(iter(pages))

        if role:
            tag_counts[role] += 1

            if page_no:
                tagged_pages.add(page_no)

            if re.fullmatch(r"H[1-6]", role):
                structure_headings.append({
                    "Page": page_no if page_no else "Document",
                    "Tag": role,
                    "Heading level": int(role[1]),
                    "Heading text": pdf_string(
                        safe_get(node, "/ActualText")
                    ) or "(Text not resolved)"
                })

            if role == "Figure":
                alt = pdf_string(safe_get(node, "/Alt"))

                if not alt.strip():
                    add_finding(
                        findings,
                        "FIGURE_ALT",
                        "Images",
                        "High",
                        page_no,
                        "Figure",
                        "Figure has no alternative text.",
                        "Add meaningful alt text or mark it as decorative."
                    )

            if role == "Table":
                table_pages = descendant_pages(node)

                if page_no is None and len(table_pages) == 1:
                    page_no = next(iter(table_pages))

                table_roles = []

                def collect_table_roles(table_node, level=0):
                    if table_node is None or level > 50:
                        return

                    if isinstance(table_node, pikepdf.Array):
                        for child in table_node:
                            collect_table_roles(child, level + 1)

                    elif isinstance(table_node, pikepdf.Dictionary):
                        child_role = safe_get(table_node, "/S")

                        if child_role is not None:
                            table_roles.append(
                                pdf_string(child_role).lstrip("/")
                            )

                        child_kids = safe_get(table_node, "/K")

                        if child_kids is not None:
                            collect_table_roles(child_kids, level + 1)

                if kids is not None:
                    collect_table_roles(kids)

                if "TH" not in table_roles:
                    add_finding(
                        findings,
                        "TABLE_NO_TH",
                        "Tables",
                        "High",
                        page_no,
                        "Table",
                        "Table structure contains no TH header cells.",
                        "Identify table header cells and mark them as TH."
                    )

                add_finding(
                    findings,
                    "TABLE_HEADER_REVIEW",
                    "Tables",
                    "Review",
                    page_no,
                    "Table",
                    "Table header-to-data associations need verification.",
                    "Test table navigation with a screen reader.",
                    "Human review"
                )

        if kids is not None:
            walk_structure(kids, page_no, depth + 1)

    if struct_root is not None:
        walk_structure(safe_get(struct_root, "/K"))

    # Content not confidently associated with tags
    for row in page_rows:
        page_no = row["Page"]

        if (
            row["Extractable words"] >= 5
            and page_no not in tagged_pages
            and struct_root is not None
        ):
            add_finding(
                findings,
                "PAGE_TAG_REVIEW",
                "Structure",
                "Review",
                page_no,
                "Page text",
                "Page text was not confidently associated with structure tags.",
                "Check whether meaningful content on this page is tagged.",
                "Heuristic"
            )

    doc.close()
    qpdf.close()

    return {
        "findings": pd.DataFrame(findings),
        "pages": pd.DataFrame(page_rows),
        "tags": pd.DataFrame([
            {"Tag": tag, "Count": count}
            for tag, count in sorted(tag_counts.items())
        ]),
        "headings": pd.DataFrame(structure_headings),
        "metadata": metadata
    }


# ============================================================
# VISUAL HEADING DETECTION
# ============================================================

def extract_heading_candidates(data):

    doc = pymupdf.open(stream=data, filetype="pdf")
    rows = []

    for page_no, page in enumerate(doc, start=1):

        page_dict = page.get_text("dict")
        text_sizes = []

        lines = []

        for block in page_dict.get("blocks", []):

            if block.get("type") != 0:
                continue

            for line in block.get("lines", []):

                spans = line.get("spans", [])

                text = "".join(
                    span.get("text", "")
                    for span in spans
                ).strip()

                if not text:
                    continue

                sizes = [
                    float(span.get("size", 0) or 0)
                    for span in spans
                ]

                font_names = " ".join(
                    span.get("font", "")
                    for span in spans
                ).lower()

                flags = [
                    int(span.get("flags", 0) or 0)
                    for span in spans
                ]

                size = max(sizes) if sizes else 0

                bold = (
                    "bold" in font_names
                    or any((flag & 16) != 0 for flag in flags)
                )

                text_sizes.extend(sizes)

                lines.append({
                    "text": re.sub(r"\s+", " ", text),
                    "size": size,
                    "bold": bold
                })

        sorted_sizes = sorted(
            size for size in text_sizes if size > 0
        )

        median_size = (
            sorted_sizes[len(sorted_sizes) // 2]
            if sorted_sizes
            else 0
        )

        for line in lines:

            text = line["text"]

            if len(text) < 3 or len(text) > 180:
                continue

            if len(text.split()) > 24:
                continue

            if re.fullmatch(r"[\W\d_]+", text):
                continue

            if text.endswith((".", ";", ",")):
                continue

            larger = (
                median_size > 0
                and line["size"] >= median_size * 1.15
            )

            if larger or line["bold"]:

                rows.append({
                    "Page": page_no,
                    "Heading": text,
                    "Font size": round(line["size"], 1),
                    "Bold": line["bold"]
                })

    doc.close()

    return pd.DataFrame(
        rows,
        columns=["Page", "Heading", "Font size", "Bold"]
    )


def compare_headings(before_data, after_data):

    before_df = extract_heading_candidates(before_data)
    after_df = extract_heading_candidates(after_data)

    def normalize(text):
        return re.sub(
            r"\s+",
            " ",
            str(text)
        ).strip().casefold()

    before_map = {}
    after_map = {}

    for _, row in before_df.iterrows():
        key = normalize(row["Heading"])
        before_map.setdefault(key, []).append(row)

    for _, row in after_df.iterrows():
        key = normalize(row["Heading"])
        after_map.setdefault(key, []).append(row)

    all_keys = list(
        dict.fromkeys(
            list(before_map.keys()) + list(after_map.keys())
        )
    )

    results = []

    for key in all_keys:

        before_rows = before_map.get(key, [])
        after_rows = after_map.get(key, [])

        total = max(
            len(before_rows),
            len(after_rows)
        )

        for i in range(total):

            b = before_rows[i] if i < len(before_rows) else None
            a = after_rows[i] if i < len(after_rows) else None

            if b is not None and a is not None:
                status = "Found in both PDFs"

            elif b is not None:
                status = "Missing in After PDF"

            else:
                status = "New in After PDF"

            heading_row = b if b is not None else a

            results.append({
                "Status": status,
                "Before page": int(b["Page"]) if b is not None else "—",
                "After page": int(a["Page"]) if a is not None else "—",
                "Heading": heading_row["Heading"],
                "Detection": "Font/style heuristic"
            })

    return before_df, after_df, pd.DataFrame(results)


# ============================================================
# SPELLING CHECK
# ============================================================

def spelling_check(data):

    if SpellChecker is None:
        return None, "pyspellchecker package is not installed."

    spell = SpellChecker(language="en")

    doc = pymupdf.open(stream=data, filetype="pdf")

    rows = []
    seen = set()

    word_pattern = re.compile(
        r"[A-Za-z][A-Za-z'’-]{2,}"
    )

    for page_no, page in enumerate(doc, start=1):

        text = page.get_text("text") or ""

        for line in text.splitlines():

            line = re.sub(r"\s+", " ", line).strip()

            if not line:
                continue

            words = word_pattern.findall(line)

            for word in words:

                if word.isupper():
                    continue

                if (
                    len(word) > 1
                    and any(char.isupper() for char in word[1:])
                ):
                    continue

                if word.lower() in spell:
                    continue

                key = (
                    page_no,
                    word.casefold(),
                    line.casefold()
                )

                if key in seen:
                    continue

                seen.add(key)

                suggestions = spell.candidates(
                    word.lower()
                ) or set()

                rows.append({
                    "Page": page_no,
                    "Possible spelling issue": word,
                    "Suggestions": ", ".join(
                        sorted(suggestions)[:5]
                    ),
                    "Context": line[:250],
                    "Confidence": "Possible spelling issue — verify"
                })

    doc.close()

    return pd.DataFrame(
        rows,
        columns=[
            "Page",
            "Possible spelling issue",
            "Suggestions",
            "Context",
            "Confidence"
        ]
    ), None


def compare_spelling(before_df, after_df):

    if before_df is None:
        before_df = pd.DataFrame()

    if after_df is None:
        after_df = pd.DataFrame()

    def make_key(row):
        word = str(
            row.get("Possible spelling issue", "")
        ).casefold()

        context = re.sub(
            r"\s+",
            " ",
            str(row.get("Context", ""))
        ).strip().casefold()

        return word + "|" + context

    before_map = {}
    after_map = {}

    for _, row in before_df.iterrows():
        key = make_key(row)
        before_map.setdefault(key, []).append(row)

    for _, row in after_df.iterrows():
        key = make_key(row)
        after_map.setdefault(key, []).append(row)

    keys = list(
        dict.fromkeys(
            list(before_map.keys()) + list(after_map.keys())
        )
    )

    results = []

    for key in keys:

        bs = before_map.get(key, [])
        aas = after_map.get(key, [])

        for i in range(max(len(bs), len(aas))):

            b = bs[i] if i < len(bs) else None
            a = aas[i] if i < len(aas) else None

            if b is not None and a is not None:
                status = "Still flagged in After"

            elif b is not None:
                status = "No longer flagged in After"

            else:
                status = "New spelling flag in After"

            row = a if a is not None else b

            results.append({
                "Status": status,
                "Before page": int(b["Page"]) if b is not None else "—",
                "After page": int(a["Page"]) if a is not None else "—",
                "Word": row["Possible spelling issue"],
                "Suggestions": row.get("Suggestions", ""),
                "Context": row.get("Context", "")
            })

    return pd.DataFrame(results)


# ============================================================
# BEFORE / AFTER FINDINGS COMPARISON
# ============================================================

MANUAL_CODES = {
    "READING_ORDER_REVIEW",
    "TABLE_HEADER_REVIEW"
}


def compare_findings(before_df, after_df):

    if before_df.empty:
        before_df = pd.DataFrame(
            columns=[
                "Code", "Area", "Severity", "Page",
                "Element", "Finding", "Suggested action",
                "Confidence"
            ]
        )

    if after_df.empty:
        after_df = pd.DataFrame(
            columns=[
                "Code", "Area", "Severity", "Page",
                "Element", "Finding", "Suggested action",
                "Confidence"
            ]
        )

    def row_key(row):
        return "|".join(
            str(row.get(key, ""))
            for key in ["Code", "Page", "Element"]
        )

    before_map = {}
    after_map = {}

    for _, row in before_df.iterrows():
        key = row_key(row)
        before_map.setdefault(key, []).append(row)

    for _, row in after_df.iterrows():
        key = row_key(row)
        after_map.setdefault(key, []).append(row)

    keys = list(
        dict.fromkeys(
            list(before_map.keys()) + list(after_map.keys())
        )
    )

    results = []

    for key in keys:

        bs = before_map.get(key, [])
        aas = after_map.get(key, [])

        for i in range(max(len(bs), len(aas))):

            b = bs[i] if i < len(bs) else None
            a = aas[i] if i < len(aas) else None

            example = a if a is not None else b

            manual = (
                example.get("Code", "") in MANUAL_CODES
                or "human review" in str(
                    example.get("Confidence", "")
                ).lower()
            )

            if b is not None and a is not None:
                result = (
                    "Manual review in both PDFs"
                    if manual
                    else "Still detected"
                )

            elif b is not None:
                result = (
                    "Manual review target only in Before"
                    if manual
                    else "No longer detected in After"
                )

            else:
                result = (
                    "Manual review target only in After"
                    if manual
                    else "New in After"
                )

            results.append({
                "Type": "Manual test" if manual else "Automated / heuristic",
                "Result": result,
                "Code": example.get("Code", ""),
                "Area": example.get("Area", ""),
                "Page": example.get("Page", "Document"),
                "Element": example.get("Element", ""),
                "Before PDF finding": b.get("Finding", "") if b is not None else "—",
                "After PDF finding": a.get("Finding", "") if a is not None else "—",
                "Suggested action": example.get("Suggested action", ""),
                "Confidence": example.get("Confidence", "")
            })

    return pd.DataFrame(results)


# ============================================================
# STREAMLIT APP
# ============================================================

with st.sidebar:
    st.markdown("## Workflow")
    st.markdown(
        "1. Upload the original PDF (optional)\n"
        "2. Upload the remediated PDF\n"
        "3. Review findings and changes\n"
        "4. Complete the screen-reader test checklist\n"
        "5. Export the handoff report"
    )
    st.markdown("---")
    st.caption(
        "For sensitive documents, upload only files you are permitted to process. "
        "Files are handled in this Streamlit session; the app does not intentionally save them to disk."
    )

st.markdown("""
<div class="am-hero">
  <div class="am-kicker">PDF Accessibility • Review • Remediation</div>
  <div class="am-title">AccessMate</div>
  <div class="am-subtitle">Your PDF Accessibility Companion — find potential barriers, verify remediation, and prepare a screen-reader handoff.</div>
  <div class="am-chip">♿ Accessibility pre-screening workspace</div>
</div>
""", unsafe_allow_html=True)

st.info(
    "AccessMate provides automated and heuristic pre-screening. "
    "It does not replace PAC/Acrobat validation or human screen-reader testing."
)

st.markdown("### Upload your documents")
st.caption(
    "Add the original PDF to compare remediation. Upload the updated PDF to run the accessibility pre-screen."
)

original_upload = st.file_uploader(
    "Original PDF · Before remediation (optional)",
    type=["pdf"]
)

remediated_upload = st.file_uploader(
    "Remediated PDF · Ready for review",
    type=["pdf"]
)

if not remediated_upload:
    st.warning("Please upload the After Remediation PDF.")
    st.stop()


with st.spinner("Analyzing the PDF..."):

    after = inspect_pdf(
        remediated_upload.getvalue(),
        remediated_upload.name
    )

    before = (
        inspect_pdf(original_upload.getvalue(), original_upload.name)
        if original_upload
        else None
    )

if after.get("error"):
    st.error(after["error"])
    st.stop()


findings = after["findings"].copy()


# ============================================================
# SUMMARY
# ============================================================

st.header("1. After PDF — Summary")

high_count = (
    int((findings["Severity"] == "High").sum())
    if not findings.empty
    else 0
)

review_count = (
    int((findings["Severity"] == "Review").sum())
    if not findings.empty
    else 0
)

c1, c2, c3 = st.columns(3)

c1.metric("Pages", len(after["pages"]))
c2.metric("High priority", high_count)
c3.metric("Review targets", review_count)


# ============================================================
# FINDINGS
# ============================================================

st.header("2. PDF Issues — With Page Numbers")

if findings.empty:
    st.success("No findings were detected by these automated checks.")
else:
    st.dataframe(
        findings,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Findings CSV Download",
        findings.to_csv(index=False).encode("utf-8-sig"),
        "accessmate_findings.csv",
        "text/csv"
    )


# ============================================================
# BEFORE / AFTER COMPARISON
# ============================================================

st.header("3. Before / After Remediation Comparison")

if before is not None:

    comparison = compare_findings(
        before["findings"],
        after["findings"]
    )

    if comparison.empty:
        st.info("No comparison findings.")
    else:

        automated = comparison[
            comparison["Type"] == "Automated / heuristic"
        ]

        manual = comparison[
            comparison["Type"] == "Manual test"
        ]

        st.subheader("Automated / Heuristic Results")

        if automated.empty:
            st.write("No automated comparison findings.")
        else:
            st.dataframe(
                automated,
                use_container_width=True,
                hide_index=True
            )

        st.subheader("Manual Review Targets")

        if manual.empty:
            st.write("No manual review targets.")
        else:
            st.dataframe(
                manual,
                use_container_width=True,
                hide_index=True
            )

        st.download_button(
            "Before / After Findings CSV",
            comparison.to_csv(index=False).encode("utf-8-sig"),
            "accessmate_before_after_comparison.csv",
            "text/csv"
        )

else:
    st.warning(
        "Upload the Before PDF to view the remediation comparison."
    )


# ============================================================
# HEADING COMPARISON
# ============================================================

st.header("4. Headings — Before / After")

if before is not None:

    with st.spinner("Comparing headings..."):

        before_headings, after_headings, heading_comparison = (
            compare_headings(
                original_upload.getvalue(),
                remediated_upload.getvalue()
            )
        )

    if not heading_comparison.empty:

        missing = heading_comparison[
            heading_comparison["Status"] == "Missing in After PDF"
        ]

        new = heading_comparison[
            heading_comparison["Status"] == "New in After PDF"
        ]

        h1, h2, h3 = st.columns(3)

        h1.metric("Before headings", len(before_headings))
        h2.metric("Missing in After", len(missing))
        h3.metric("New in After", len(new))

        st.dataframe(
            heading_comparison,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Heading Comparison CSV",
            heading_comparison.to_csv(index=False).encode("utf-8-sig"),
            "accessmate_heading_comparison.csv",
            "text/csv"
        )

    else:
        st.info("No heading candidates were detected.")

    st.caption(
        "Heading detection is based on font size and bold style. "
        "This is a heuristic; please verify the results visually."
    )

else:
    st.warning(
        "Upload the Before PDF to compare headings."
    )


# ============================================================
# SPELLING CHECK
# ============================================================

st.header("5. English Spelling Review")

with st.spinner("Checking spelling..."):

    spelling_df, spelling_note = spelling_check(
        remediated_upload.getvalue()
    )

if spelling_note:
    st.warning(spelling_note)

elif spelling_df is not None:

    if spelling_df.empty:
        st.success(
            "The English spelling checker found no possible spelling issues."
        )
    else:
        st.dataframe(
            spelling_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "After PDF Spelling CSV",
            spelling_df.to_csv(index=False).encode("utf-8-sig"),
            "accessmate_spelling_review.csv",
            "text/csv"
        )

    if before is not None:

        before_spelling_df, before_note = spelling_check(
            original_upload.getvalue()
        )

        if not before_note:

            spelling_comparison = compare_spelling(
                before_spelling_df,
                spelling_df
            )

            st.subheader("Before / After Spelling Comparison")

            if spelling_comparison.empty:
                st.success("No spelling comparison flags.")
            else:
                st.dataframe(
                    spelling_comparison,
                    use_container_width=True,
                    hide_index=True
                )

                st.download_button(
                    "Spelling Comparison CSV",
                    spelling_comparison.to_csv(index=False).encode("utf-8-sig"),
                    "accessmate_spelling_comparison.csv",
                    "text/csv"
                )

st.caption(
    "The spelling checker checks English words only. "
    "Names, technical terms, and abbreviations may be flagged incorrectly. "
    "Please verify each suggestion."
)


# ============================================================
# TAG SUMMARY
# ============================================================

st.header("6. PDF Structure Tags")

if after["tags"].empty:
    st.write("No structure tags were found.")
else:
    st.dataframe(
        after["tags"],
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# PAGE DETAILS
# ============================================================

st.header("7. Page-by-Page Details")

st.dataframe(
    after["pages"],
    use_container_width=True,
    hide_index=True
)


# ============================================================
# METADATA
# ============================================================

with st.expander("PDF Metadata"):
    st.json(after["metadata"])


# ============================================================
# SCREEN READER CHECKLIST
# ============================================================

st.header("8. Screen Reader Testing Checklist")

check_items = [
    "Document title and language",
    "Heading navigation",
    "Reading order",
    "Table header announcements",
    "List navigation",
    "Image alternative text",
    "Link text",
    "Form labels and instructions",
    "Page transitions",
    "Content completeness"
]

if "check_results" not in st.session_state:
    st.session_state.check_results = {
        item: "Not tested"
        for item in check_items
    }

if "check_notes" not in st.session_state:
    st.session_state.check_notes = {
        item: ""
        for item in check_items
    }

with st.form("screen_reader_checklist"):

    for item in check_items:

        st.markdown(f"**{item}**")

        col1, col2 = st.columns([1, 2])

        with col1:
            st.session_state.check_results[item] = st.selectbox(
                "Test result",
                [
                    "Not tested",
                    "Pass",
                    "Fail",
                    "Needs review",
                    "Not applicable"
                ],
                key=f"result_{item}"
            )

        with col2:
            st.session_state.check_notes[item] = st.text_input(
                "Tester notes",
                key=f"notes_{item}"
            )

    tester = st.text_input("Tester name / initials")
    screen_reader = st.selectbox(
        "Screen reader",
        ["NVDA", "JAWS", "VoiceOver", "Narrator", "Other"]
    )

    test_date = st.date_input(
        "Test date",
        value=datetime.today().date()
    )

    save_checklist = st.form_submit_button(
        "Save Checklist"
    )

    if save_checklist:
        st.success("Checklist results were saved for this session.")


# ============================================================
# EXPORT REPORT
# ============================================================

st.header("9. Export Report")

report = {
    "tool": "AccessMate",
    "generated": datetime.now().isoformat(),
    "before_pdf": original_upload.name if original_upload else None,
    "after_pdf": remediated_upload.name,
    "findings": findings.fillna("").to_dict(orient="records"),
    "pages": after["pages"].fillna("").to_dict(orient="records"),
    "tags": after["tags"].fillna("").to_dict(orient="records"),
    "metadata": after["metadata"],
    "screen_reader_checklist": {
        "tester": st.session_state.get("tester", ""),
        "screen_reader": st.session_state.get(
            "screen_reader",
            "Not specified"
        ),
        "results": st.session_state.check_results,
        "notes": st.session_state.check_notes
    },
    "limitations": [
        "Automated checks may miss issues or produce false positives.",
        "Spelling checker is English-only.",
        "Heading comparison uses font/style heuristics.",
        "Reading order and table header associations require human testing.",
        "AccessMate does not certify PDF/UA or WCAG conformance."
    ]
}

report_json = json.dumps(
    report,
    ensure_ascii=False,
    indent=2,
    default=str
)

st.download_button(
    "Complete JSON Report",
    report_json.encode("utf-8"),
    "accessmate_report.json",
    "application/json"
)

st.caption(
    "AccessMate is an accessibility pre-screening tool. "
    "Final verification requires a PDF accessibility checker "
    "and screen-reader testing."
)

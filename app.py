import streamlit as st
import pymupdf
import pikepdf
import pandas as pd
import io
import json
import re
from collections import Counter
from datetime import date, datetime

st.set_page_config(
    page_title="AccessMate",
    page_icon="♿",
    layout="wide"
)

FINDING_COLUMNS = [
    "Code", "Area", "Severity", "Page", "Element",
    "Finding", "Suggested action", "Confidence"
]


def safe_str(value):
    if value is None:
        return ""
    try:
        return str(value).strip()
    except Exception:
        return ""


def obj_key(obj):
    try:
        gen = obj.objgen
        if gen and gen != (0, 0):
            return f"{gen[0]}:{gen[1]}"
    except Exception:
        pass
    return str(id(obj))


def get(obj, key, default=None):
    try:
        return obj.get(key, default)
    except Exception:
        return default


def tag_name(value):
    return safe_str(value).lstrip("/")


def is_array(obj):
    return isinstance(obj, pikepdf.Array)


def is_dict(obj):
    return isinstance(obj, pikepdf.Dictionary)


def inspect_pdf(pdf_bytes):
    findings = []
    tag_counts = Counter()
    headings = []
    page_rows = []
    page_text = {}
    nodes = []
    seen = set()

    def add(
        code, area, severity, page, element,
        finding, action, confidence="Automated check"
    ):
        findings.append({
            "Code": code,
            "Area": area,
            "Severity": severity,
            "Page": str(page) if page is not None else "Document",
            "Element": element,
            "Finding": finding,
            "Suggested action": action,
            "Confidence": confidence
        })

    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        return {"error": str(exc)}

    root = pdf.Root
    info = pdf.docinfo

    metadata = {
        "Title": safe_str(get(info, "/Title")),
        "Author": safe_str(get(info, "/Author")),
        "Subject": safe_str(get(info, "/Subject")),
        "Language": safe_str(get(root, "/Lang"))
    }

    marked = bool(get(get(root, "/MarkInfo"), "/Marked", False))
    struct_root = get(root, "/StructTreeRoot")
    structure_present = struct_root is not None

    if not metadata["Title"]:
        add(
            "META_TITLE", "Metadata", "High", None,
            "Document title",
            "Document title metadata is blank or missing.",
            "Set a meaningful title in PDF document properties."
        )

    if not metadata["Language"]:
        add(
            "META_LANGUAGE", "Metadata", "High", None,
            "Document language",
            "Document language (/Lang) is blank or missing.",
            "Set the primary language of the document."
        )

    if not marked:
        add(
            "PDF_NOT_MARKED", "Structure", "High", None,
            "Marked PDF",
            "The PDF catalog does not indicate that the document is tagged.",
            "Create or repair the logical structure tree."
        )

    if not structure_present:
        add(
            "NO_STRUCTURE_TREE", "Structure", "High", None,
            "Structure tree",
            "The PDF structure tree is missing.",
            "Create a logical structure tree before assistive-technology testing."
        )

    # Map PDF page objects to page numbers.
    page_lookup = {}

    try:
        for pno, page in enumerate(pdf.pages, 1):
            page_lookup[obj_key(page.obj)] = pno
    except Exception:
        pass

    # Page text, image coverage and OCR review.
    for pno, page in enumerate(doc, 1):
        text = page.get_text("text") or ""
        page_text[pno] = text
        words = len(re.findall(r"\S+", text))

        image_area = 0
        images = page.get_images(full=True)

        for image in images:
            try:
                for rect in page.get_image_rects(image[0]):
                    image_area += max(0, rect.width) * max(0, rect.height)
            except Exception:
                pass

        page_area = max(1, page.rect.width * page.rect.height)
        coverage = min(1.0, image_area / page_area)

        if words < 5 and coverage >= 0.70:
            page_type = "Likely scanned/image page"
            add(
                "OCR_REVIEW", "OCR", "Review", pno,
                "Page content",
                f"Only {words} extractable words; image coverage estimate is {coverage:.0%}.",
                "Check whether OCR is needed. Verify OCR text, reading order and language.",
                "Heuristic"
            )

        elif words < 5:
            page_type = "Very little extractable text"
            add(
                "LOW_TEXT_REVIEW", "PDF content", "Review", pno,
                "Page content",
                f"Only {words} extractable words were found.",
                "Check whether the page is blank, image-only or has extraction problems.",
                "Heuristic"
            )

        else:
            page_type = "Selectable text"

        page_rows.append({
            "Page": pno,
            "Extractable words": words,
            "Images": len(images),
            "Image coverage estimate": f"{coverage:.0%}",
            "Page type": page_type
        })

    # Repeated header/footer text review.
    if len(page_text) >= 2:
        line_pages = {}

        for pno, text in page_text.items():
            lines = [
                re.sub(r"\s+", " ", line).strip()
                for line in text.splitlines()
            ]
            lines = [line for line in lines if len(line) >= 3]

            candidates = set(lines[:4] + lines[-4:])

            for line in candidates:
                line_pages.setdefault(line, set()).add(pno)

        threshold = max(2, (len(page_text) + 1) // 2)

        for line, pages_seen in line_pages.items():
            if len(pages_seen) >= threshold:
                add(
                    "REPEATED_HEADER_FOOTER_REVIEW",
                    "Repeated content", "Review",
                    None, "Repeated page text",
                    f"Text appears near the top/bottom of {len(pages_seen)} pages: {line[:180]}",
                    "Check whether this is a running header/footer and whether it is correctly tagged as Artifact or meaningful content.",
                    "Heuristic; repeated text is not automatically an error"
                )

    # Generic link text review.
    generic_link_labels = {
        "click here", "here", "more", "read more", "learn more",
        "more info", "link", "this link", "website", "continue"
    }

    for pno, page in enumerate(doc, 1):
        try:
            page_dict = page.get_text("dict")

            for link in page.get_links():
                rect = link.get("from")
                if not rect:
                    continue

                link_rect = pymupdf.Rect(rect)
                text_parts = []

                for block in page_dict["blocks"]:
                    if "lines" not in block:
                        continue

                    for line in block["lines"]:
                        for span in line["spans"]:
                            span_rect = pymupdf.Rect(span["bbox"])

                            if span_rect.intersects(link_rect):
                                text_parts.append(span["text"])

                link_text = " ".join(text_parts).strip()

                normalized = re.sub(
                    r"\s+", " ", link_text
                ).strip().lower().strip(" .,:;!?")

                if (
                    normalized in generic_link_labels
                    or (normalized and len(normalized) <= 4)
                ):
                    add(
                        "LINK_TEXT_REVIEW", "Links", "Review",
                        pno, link_text or "Link annotation",
                        f"Link text may not communicate purpose out of context: {link_text or '[no visible text extracted]'}",
                        "Review the link's accessible name and surrounding context. Use descriptive text where possible.",
                        "Heuristic; context can make short link text meaningful"
                    )
        except Exception:
            pass

    def descendants(node, level=0):
        if node is None or level > 60:
            return

        if is_array(node):
            for child in node:
                yield from descendants(child, level + 1)

        elif is_dict(node):
            yield node
            yield from descendants(get(node, "/K"), level + 1)

    def walk(node, inherited_page=None, parent_tag="", depth=0):
        if node is None or depth > 100:
            return

        if is_array(node):
            for child in node:
                walk(child, inherited_page, parent_tag, depth + 1)
            return

        if not is_dict(node):
            return

        key = obj_key(node)

        if key in seen:
            return

        seen.add(key)

        role_obj = get(node, "/S")
        role = tag_name(role_obj) if role_obj is not None else ""

        page_obj = get(node, "/Pg")

        if page_obj is not None:
            pno = page_lookup.get(obj_key(page_obj), inherited_page)
        else:
            pno = inherited_page

        kids = get(node, "/K")
        alt = safe_str(get(node, "/Alt"))
        actual = safe_str(get(node, "/ActualText"))

        if role:
            tag_counts[role] += 1

            nodes.append({
                "Tag": role,
                "Page": pno,
                "Parent tag": parent_tag,
                "Depth": depth,
                "Alt text": alt,
                "ActualText": actual,
                "Object key": key
            })

            # Heading tags.
            if re.fullmatch(r"H[1-6]", role):
                headings.append({
                    "Heading tag": role,
                    "Level": int(role[1]),
                    "Page": pno if pno else "Unknown",
                    "Text": actual or "Not exposed in structure tree"
                })

            # Figure alt text review.
            if role == "Figure" and not alt:
                add(
                    "FIGURE_ALT_MISSING", "Images", "Review",
                    pno, "Figure",
                    "Figure structure element has no /Alt text.",
                    "Add meaningful alternative text, or confirm that the image is decorative and artifacted.",
                    "Structure check; meaning needs human review"
                )

            # List item structure.
            if role == "LI":
                child_roles = [
                    tag_name(get(x, "/S"))
                    for x in descendants(kids)
                    if get(x, "/S") is not None
                ]

                if "LBody" not in child_roles:
                    add(
                        "LI_LBODY_REVIEW", "Lists", "Review",
                        pno, "LI",
                        "List item does not appear to contain an LBody child.",
                        "Check list item label/body structure and nested list semantics.",
                        "Heuristic"
                    )

            # Table structure.
            if role == "Table":
                table_roles = [
                    tag_name(get(x, "/S"))
                    for x in descendants(kids)
                    if get(x, "/S") is not None
                ]

                if "TR" not in table_roles:
                    add(
                        "TABLE_NO_TR", "Tables", "Review",
                        pno, "Table",
                        "Table structure does not expose a TR row element.",
                        "Review the table structure and row/cell hierarchy.",
                        "Structure check"
                    )

                if "TH" not in table_roles:
                    add(
                        "TABLE_NO_TH_REVIEW", "Tables", "Review",
                        pno, "Table",
                        "No TH header cells were found in this Table structure.",
                        "Check visually whether the table has headers. If so, tag header cells as TH and associate them correctly.",
                        "Heuristic; some tables may have no headers"
                    )

                else:
                    for cell in descendants(kids):
                        if tag_name(get(cell, "/S")) != "TH":
                            continue

                        attrs = get(cell, "/A")
                        scope_found = False
                        headers_found = False

                        for attr in descendants(attrs):
                            if get(attr, "/Scope") is not None:
                                scope_found = True
                            if get(attr, "/Headers") is not None:
                                headers_found = True

                        if not scope_found and not headers_found:
                            add(
                                "TABLE_HEADER_ASSOCIATION_REVIEW",
                                "Tables", "Review", pno,
                                "TH header cell",
                                "Header association attributes were not found on a TH cell; association may still be implicit.",
                                "Verify that data cells announce the correct row/column headers using table navigation.",
                                "Human review"
                            )
                            break

        if kids is not None:
            walk(kids, pno, role or parent_tag, depth + 1)

    if struct_root is not None:
        walk(get(struct_root, "/K"))

    # Heading level sequence review.
    previous = None

    for heading in headings:
        if previous and heading["Level"] > previous["Level"] + 1:
            add(
                "HEADING_LEVEL_SKIP", "Headings", "Review",
                heading["Page"], heading["Heading tag"],
                f"Possible heading-level jump: {previous['Heading tag']} followed by {heading['Heading tag']}.",
                "Review the hierarchy in context; a level jump may or may not be incorrect.",
                "Heuristic"
            )

        previous = heading

    # Visual-looking text that may be an untagged heading.
    for pno, text in page_text.items():
        tagged_heading_texts = {
            re.sub(r"\s+", " ", safe_str(h.get("Text"))).strip().lower()
            for h in headings
            if h.get("Page") == pno
            and h.get("Text")
            and h.get("Text") != "Not exposed in structure tree"
        }

        for line in text.splitlines():
            clean = re.sub(r"\s+", " ", line).strip()

            if not clean or len(clean) < 4 or len(clean) > 100:
                continue

            looks_heading = (
                (
                    clean.isupper()
                    and any(ch.isalpha() for ch in clean)
                    and len(clean.split()) <= 12
                )
                or bool(
                    re.match(
                        r"^(chapter|section|results|conclusion|introduction|appendix)\b",
                        clean,
                        re.I
                    )
                )
            )

            if looks_heading and clean.lower() not in tagged_heading_texts:
                add(
                    "VISUAL_HEADING_TAG_REVIEW",
                    "Headings", "Review", pno,
                    "Possible untagged heading",
                    f"Text may visually function as a heading but was not matched to a tagged H1-H6 element: {clean[:180]}",
                    "Check visual hierarchy and tag it as the appropriate heading level if it is a heading. Verify manually; text extraction cannot reliably identify visual styling.",
                    "Heuristic review target"
                )

    if tag_counts["L"] and not tag_counts["LI"]:
        add(
            "LIST_NO_LI", "Lists", "Review", None,
            "List",
            "L tag exists but no LI tags were found.",
            "Check list structure: L > LI with appropriate Lbl/LBody children.",
            "Structure check"
        )

    # Page-structure association review.
    tagged_pages = {
        node["Page"] for node in nodes
        if node["Page"] is not None
    }

    for row in page_rows:
        if (
            row["Extractable words"] >= 5
            and row["Page"] not in tagged_pages
            and structure_present
        ):
            add(
                "PAGE_TAG_ASSOCIATION_REVIEW",
                "Structure", "Review",
                row["Page"], "Page content",
                "Extractable page text has no structure element confidently linked to this page.",
                "Inspect page content and structure tree; this heuristic can miss valid indirect page associations.",
                "Heuristic"
            )

        add(
            "READING_ORDER_REVIEW", "Reading order", "Review",
            row["Page"], "Page reading order",
            "Reading order cannot be proven from text extraction alone.",
            "Visually inspect columns, sidebars, captions, footnotes, and test linear reading with a screen reader.",
            "Human review"
        )

    pdf.close()
    doc.close()

    return {
        "findings": pd.DataFrame(findings, columns=FINDING_COLUMNS),
        "tags": pd.DataFrame([
            {"Tag": tag, "Count": count}
            for tag, count in sorted(tag_counts.items())
        ]),
        "pages": pd.DataFrame(page_rows),
        "metadata": metadata,
        "headings": pd.DataFrame(headings),
        "tagged": marked,
        "structure_present": structure_present,
        "page_text": page_text
    }


def compare_findings(before, after):
    before_df = before["findings"].copy()
    after_df = after["findings"].copy()

    if before_df.empty and after_df.empty:
        return pd.DataFrame(columns=["Status"] + FINDING_COLUMNS)

    def key(row):
        return (
            str(row.get("Code", "")),
            str(row.get("Page", "")),
            str(row.get("Element", ""))
        )

    before_keys = {
        key(row) for _, row in before_df.iterrows()
    }

    after_keys = {
        key(row) for _, row in after_df.iterrows()
    }

    if not before_df.empty:
        before_df["Status"] = before_df.apply(
            lambda row: "Still detected"
            if key(row) in after_keys
            else "No longer detected",
            axis=1
        )

    if not after_df.empty:
        after_df["Status"] = after_df.apply(
            lambda row: "Still detected"
            if key(row) in before_keys
            else "New in remediated PDF",
            axis=1
        )

    resolved = before_df[
        before_df["Status"] == "No longer detected"
    ]

    return pd.concat(
        [resolved, after_df],
        ignore_index=True
    )


# ============================================================
# ACCESSMATE UI
# ============================================================

st.title("♿ AccessMate")
st.subheader("Your PDF Accessibility Companion")
st.caption("Making every PDF accessible, one document at a time.")

st.info(
    "AccessMate provides automated structure checks and heuristic review targets. "
    "It does not replace PAC/Acrobat validation or human screen-reader testing."
)

with st.sidebar:
    st.header("AccessMate workflow")
    st.markdown(
        "1. Upload original PDF (optional)\n"
        "2. Upload remediated PDF\n"
        "3. Review findings\n"
        "4. Compare remediation\n"
        "5. Complete tester checklist\n"
        "6. Export handoff report"
    )

original_pdf = st.file_uploader(
    "Original PDF (before remediation) — optional",
    type=["pdf"],
    key="original_pdf"
)

remediated_pdf = st.file_uploader(
    "Remediated PDF (ready for testing)",
    type=["pdf"],
    key="remediated_pdf"
)

if not remediated_pdf:
    st.warning("Upload the remediated PDF to begin.")
    st.stop()

with st.spinner("Inspecting PDF structure..."):
    after = inspect_pdf(remediated_pdf.getvalue())

    before = (
        inspect_pdf(original_pdf.getvalue())
        if original_pdf else None
    )

if after.get("error"):
    st.error(f"Could not open PDF: {after['error']}")
    st.stop()

findings = after["findings"]

high_count = (
    int((findings["Severity"] == "High").sum())
    if not findings.empty else 0
)

review_count = (
    int((findings["Severity"] == "Review").sum())
    if not findings.empty else 0
)

# ============================================================
# DOCUMENT INFORMATION
# ============================================================

st.header("1. Document information")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Pages", len(after["pages"]))
col2.metric("High-priority findings", high_count)
col3.metric("Review targets", review_count)
col4.metric(
    "Structure tree",
    "Present" if after["structure_present"] else "Missing"
)

st.write(
    "**Tagged PDF:**",
    "Yes" if after["tagged"] else "No"
)

st.write(
    "**Document language:**",
    after["metadata"].get("Language", "")
)

# ============================================================
# FINDINGS
# ============================================================

st.header("2. Accessibility findings")

if findings.empty:
    st.success("No findings were generated by the current rules.")
    st.warning(
        "This is not an accessibility pass. "
        "Complete the screen-reader checklist."
    )

else:
    areas = sorted(
        findings["Area"].dropna().unique().tolist()
    )

    selected_areas = st.multiselect(
        "Filter by accessibility area",
        areas,
        default=areas
    )

    selected_severity = st.multiselect(
        "Filter by priority",
        ["High", "Review"],
        default=["High", "Review"]
    )

    filtered = findings[
        findings["Area"].isin(selected_areas)
        & findings["Severity"].isin(selected_severity)
    ].copy()

    # Page is always text to avoid Arrow conversion errors.
    filtered["Page"] = filtered["Page"].astype(str)

    st.caption(f"Showing {len(filtered)} of {len(findings)} findings")

    st.dataframe(
        filtered,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download findings CSV",
        filtered.to_csv(index=False).encode("utf-8-sig"),
        "accessmate_findings.csv",
        "text/csv"
    )


with st.expander("Structure tag counts"):
    st.dataframe(
        after["tags"],
        width="stretch",
        hide_index=True
    )


with st.expander("Heading tag sequence"):
    st.dataframe(
        after["headings"],
        width="stretch",
        hide_index=True
    )


with st.expander("Page type and OCR review"):
    st.dataframe(
        after["pages"],
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Image coverage is an estimate. "
        "Confirm scan/OCR decisions visually."
    )


with st.expander("Document metadata"):
    st.json(after["metadata"])


# ============================================================
# REMEDIATION COMPARISON
# ============================================================

st.header("3. Remediation verification")

comparison = pd.DataFrame()

if before:
    if before.get("error"):
        st.error(f"Could not open original PDF: {before['error']}")
    else:
        comparison = compare_findings(before, after)

        st.caption(
            "Before/after matching uses finding code, page, and element. "
            "This is a screening comparison, not proof of correct remediation."
        )

        if comparison.empty:
            st.success(
                "No findings were generated by these rules in either PDF. "
                "Human testing is still required."
            )

        else:
            counts = comparison["Status"].value_counts()

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "No longer detected",
                int(counts.get("No longer detected", 0))
            )

            c2.metric(
                "Still detected",
                int(counts.get("Still detected", 0))
            )

            c3.metric(
                "New findings",
                int(counts.get("New in remediated PDF", 0))
            )

            st.dataframe(
                comparison,
                width="stretch",
                hide_index=True
            )

            st.download_button(
                "Download remediation comparison CSV",
                comparison.to_csv(index=False).encode("utf-8-sig"),
                "accessmate_comparison.csv",
                "text/csv"
            )

else:
    st.warning(
        "Upload the original PDF too to compare before and after remediation."
    )


# ============================================================
# SCREEN-READER TESTER CHECKLIST
# ============================================================

st.header("4. Screen-reader tester checklist")

checklist = [
    (
        "Document title and language",
        "Confirm the title and language are announced correctly."
    ),
    (
        "Heading navigation",
        "Navigate by headings; verify wording, levels, hierarchy, and order."
    ),
    (
        "Reading order",
        "Read linearly; check columns, sidebars, captions, and footnotes."
    ),
    (
        "Tables",
        "Use table navigation; verify row/column headers are announced correctly."
    ),
    (
        "Lists",
        "Check list boundaries, bullets, numbering, and nested levels."
    ),
    (
        "Images",
        "Confirm meaningful images have useful alt text and decorative images are skipped."
    ),
    (
        "Links",
        "Check whether link purpose is clear out of context."
    ),
    (
        "Forms",
        "If present, test labels, instructions, required states, and error messages."
    ),
    (
        "Page transitions",
        "Check page changes, page labels, and repeated headers/footers."
    ),
    (
        "Content completeness",
        "Confirm meaningful visible content is available and not duplicated."
    )
]

result_options = [
    "Not tested",
    "Pass",
    "Fail",
    "Needs review",
    "Not applicable"
]

if "am_results" not in st.session_state:
    st.session_state.am_results = {}

if "am_notes" not in st.session_state:
    st.session_state.am_notes = {}

with st.expander("Record tester results", expanded=True):
    for i, (name, instruction) in enumerate(checklist):
        st.markdown(f"**{name}**")
        st.caption(instruction)

        left, right = st.columns([1, 2])

        current = st.session_state.am_results.get(
            name, "Not tested"
        )

        with left:
            result = st.selectbox(
                "Result",
                result_options,
                index=result_options.index(current),
                key=f"am_result_{i}"
            )

            st.session_state.am_results[name] = result

        with right:
            note = st.text_input(
                "Tester notes",
                value=st.session_state.am_notes.get(name, ""),
                key=f"am_note_{i}",
                placeholder="Page number / issue observed"
            )

            st.session_state.am_notes[name] = note

    st.text_input(
        "Tester name or initials",
        key="am_tester"
    )

    st.selectbox(
        "Screen reader used",
        [
            "Not specified",
            "NVDA",
            "JAWS",
            "VoiceOver",
            "Narrator",
            "Other"
        ],
        key="am_sr"
    )

    st.date_input(
        "Test date",
        value=date.today(),
        key="am_date"
    )


# ============================================================
# SCREEN-READER TEST TARGETS
# ============================================================

st.header("5. Screen-reader test targets")

if findings.empty:
    st.write(
        "No automated targets were generated. "
        "Complete the full checklist and manually sample document content."
    )

else:
    st.dataframe(
        findings[
            [
                "Area", "Severity", "Page", "Element",
                "Finding", "Suggested action"
            ]
        ],
        width="stretch",
        hide_index=True
    )


# ============================================================
# EXPORT HANDOFF REPORT
# ============================================================

st.header("6. Export handoff report")

report = {
    "Tool": "AccessMate",
    "Generated": datetime.now().isoformat(timespec="seconds"),
    "Original PDF": original_pdf.name if original_pdf else None,
    "Remediated PDF": remediated_pdf.name,
    "Findings": findings.fillna("").to_dict(orient="records"),
    "Comparison": (
        comparison.fillna("").to_dict(orient="records")
        if not comparison.empty else []
    ),
    "Screen-reader testing": {
        "Tester": st.session_state.get("am_tester", ""),
        "Screen reader": st.session_state.get(
            "am_sr", "Not specified"
        ),
        "Test date": str(
            st.session_state.get("am_date", date.today())
        ),
        "Results": st.session_state.am_results,
        "Notes": st.session_state.am_notes
    },
    "Limitations": [
        "Automated and heuristic findings can have false positives or miss issues.",
        "Reading order, table header associations, heading appearance, link purpose, repeated headers/footers, and alt-text quality require human review.",
        "AccessMate does not certify PDF/UA or WCAG conformance.",
        "Final screen-reader testing is required."
    ]
}

json_report = json.dumps(
    report,
    ensure_ascii=False,
    indent=2,
    default=str
)

summary = [
    "ACCESSMATE — SCREEN-READER HANDOFF REPORT",
    f"Generated: {report['Generated']}",
    f"Original PDF: {report['Original PDF'] or 'Not supplied'}",
    f"Remediated PDF: {report['Remediated PDF']}",
    "",
    f"High-priority findings: {high_count}",
    f"Review targets: {review_count}",
    "",
    "SCREEN-READER TEST RESULTS"
]

for name, _ in checklist:
    line = (
        f"- {name}: "
        f"{st.session_state.am_results.get(name, 'Not tested')}"
    )

    note = st.session_state.am_notes.get(name, "")

    if note:
        line += f" | Notes: {note}"

    summary.append(line)

summary += ["", "LIMITATIONS"]

summary += [
    f"- {limitation}"
    for limitation in report["Limitations"]
]

col1, col2 = st.columns(2)

with col1:
    st.download_button(
        "Download complete JSON report",
        json_report.encode("utf-8"),
        "accessmate_handoff_report.json",
        "application/json",
        width="stretch"
    )

with col2:
    st.download_button(
        "Download tester summary TXT",
        "\n".join(summary).encode("utf-8"),
        "accessmate_screenreader_handoff.txt",
        "text/plain",
        width="stretch"
    )

st.caption(
    "AccessMate is a PDF accessibility pre-screening and test-preparation aid. "
    "Use PAC/Acrobat and assistive technology for final validation."
)
import streamlit as st
import pymupdf
import pikepdf
import io
import pandas as pd

st.set_page_config(
    page_title="AccessMate",
    page_icon="📄",
    layout="wide"
)

st.title(" AccessMate")
st.subheader("Your PDF Accessibility Companion")

st.write(
    "Upload a PDF once. AccessMate will identify its page types "
    "and begin a preliminary accessibility analysis."
)

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=["pdf"]
)

if uploaded_file:
    file_bytes = uploaded_file.getvalue()

    try:
        document = pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        )

        findings = []
        page_results = []

        # Read basic PDF properties
        with pikepdf.open(io.BytesIO(file_bytes)) as pdf:
            catalog = pdf.Root

            title = str(
                pdf.docinfo.get("/Title", "")
            ).strip()

            language = str(
                catalog.get("/Lang", "")
            ).strip()

            mark_info = catalog.get("/MarkInfo", {})
            is_marked = bool(
                mark_info.get("/Marked", False)
            )

            has_structure = "/StructTreeRoot" in catalog

        # Document title check
        findings.append({
            "Check": "Document title",
            "Status": "Present" if title else "Missing",
            "Details": (
                "Title metadata is present."
                if title
                else "Document title metadata is missing."
            )
        })

        # Document language check
        findings.append({
            "Check": "Document language",
            "Status": "Present" if language else "Missing",
            "Details": (
                f"Language specified: {language}"
                if language
                else "Document language is not specified."
            )
        })

        # Tagged PDF indicator
        findings.append({
            "Check": "Tagged PDF indicator",
            "Status": "Present" if is_marked else "Missing",
            "Details": (
                "The marked-content flag is present. "
                "This does not confirm that tags are correct."
                if is_marked
                else "The marked-content flag is missing."
            )
        })

        # Structure tree check
        findings.append({
            "Check": "Structure tree",
            "Status": "Present" if has_structure else "Missing",
            "Details": (
                "A structure tree exists. Tag quality still needs checking."
                if has_structure
                else "The PDF structure tree is missing."
            )
        })

        # Identify the type of each page
        for page_number, page in enumerate(document, start=1):
            text = page.get_text().strip()
            images = page.get_image_info()

            text_length = len(text)

            # Estimate how much of the page is covered by images
            page_area = page.rect.width * page.rect.height
            image_area = 0

            for image in images:
                bbox = image.get("bbox")

                if bbox:
                    image_rect = pymupdf.Rect(bbox)

                    # Keep image area within page boundaries
                    image_rect = image_rect & page.rect

                    if not image_rect.is_empty:
                        image_area += (
                            image_rect.width * image_rect.height
                        )

            if page_area > 0:
                image_coverage = min(
                    image_area / page_area,
                    1.0
                )
            else:
                image_coverage = 0

            # Preliminary page classification
            if text_length >= 100 and image_coverage < 0.60:
                page_type = "Selectable text"

            elif text_length < 100 and image_coverage >= 0.50:
                page_type = "Scanned/image-based"

            elif text_length >= 100 and image_coverage >= 0.60:
                page_type = "Mixed content"

            else:
                page_type = "Needs review"

            page_results.append({
                "Page": page_number,
                "Page Type": page_type,
                "Extracted Characters": text_length,
                "Images Detected": len(images),
                "Image Coverage (%)": round(
                    image_coverage * 100,
                    1
                )
            })

        page_df = pd.DataFrame(page_results)

        # Overall document classification
        page_types = set(page_df["Page Type"])

        if page_types == {"Selectable text"}:
            document_type = "Selectable PDF"

        elif page_types == {"Scanned/image-based"}:
            document_type = "Scanned/image-based PDF"

        else:
            document_type = "Mixed or needs review"

        findings.append({
            "Check": "PDF type",
            "Status": document_type,
            "Details": (
                "Classification uses extractable text and estimated "
                "image coverage. This is a preliminary check."
            )
        })

        # Find pages that may need OCR
        scanned_pages = page_df[
            page_df["Page Type"] == "Scanned/image-based"
        ]["Page"].tolist()

        review_pages = page_df[
            page_df["Page Type"] == "Needs review"
        ]["Page"].tolist()

        mixed_pages = page_df[
            page_df["Page Type"] == "Mixed content"
        ]["Page"].tolist()

        if scanned_pages:
            findings.append({
                "Check": "OCR recommended",
                "Status": "Recommended",
                "Details": (
                    "Possible scanned pages: "
                    + ", ".join(map(str, scanned_pages))
                )
            })

        if mixed_pages:
            findings.append({
                "Check": "Mixed content pages",
                "Status": "Review",
                "Details": (
                    "Pages with substantial text and image coverage: "
                    + ", ".join(map(str, mixed_pages))
                )
            })

        if review_pages:
            findings.append({
                "Check": "Page needs review",
                "Status": "Review",
                "Details": (
                    "Pages needing review: "
                    + ", ".join(map(str, review_pages))
                )
            })

        # Display results
        st.success("Preliminary PDF analysis completed.")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Pages",
            len(document)
        )

        col2.metric(
            "PDF Type",
            document_type
        )

        col3.metric(
            "Pages for OCR",
            len(scanned_pages)
        )

        st.subheader("Page-by-page PDF Type")

        st.dataframe(
            page_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Preliminary Accessibility Checks")

        results_df = pd.DataFrame(findings)

        st.dataframe(
            results_df,
            use_container_width=True,
            hide_index=True
        )

        # Document preview
        st.subheader("Document Preview")

        selected_page = st.selectbox(
            "Select page",
            range(1, len(document) + 1)
        )

        page_text = document[
            selected_page - 1
        ].get_text()

        if page_text.strip():
            st.text_area(
                "Extracted text",
                page_text,
                height=250
            )
        else:
            st.warning(
                "No extractable text found on this page. "
                "OCR may be needed."
            )

        # Download report
        st.download_button(
            "Download Preliminary Report",
            results_df.to_csv(index=False).encode("utf-8"),
            file_name="accessmate_preliminary_report.csv",
            mime="text/csv"
        )

        document.close()

    except Exception as error:
        st.error(f"Unable to analyze PDF: {error}")

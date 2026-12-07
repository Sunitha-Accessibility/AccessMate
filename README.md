# AccessMate --- Your PDF Accessibility Companion

**Making every PDF accessible, one document at a time.**

AccessMate is a Streamlit application that helps users pre-screen PDF
documents for accessibility and identify areas that may need remediation
or manual review.

> AccessMate is a companion to established accessibility tools and human
> review. It does not certify PDF/UA or WCAG conformance, and automated
> findings should be verified.

## What AccessMate helps with

-   Review selected PDF accessibility characteristics, including
    document metadata and language.
-   Check for the presence of tagging and a structure tree.
-   Flag potential issues involving figures and alternative text,
    headings, lists, and tables.
-   Highlight areas where reading order or document structure may need
    review.
-   Export findings as a CSV report for follow-up.
-   Check extracted English text for possible spelling errors and show the
    suspected word, suggested corrections, and page where available.
-   Compare heading information before and after remediation, including
    headings that may be missing or newly detected.
-   Compare findings between the original and remediated PDFs to help
    identify resolved, remaining, and newly detected review targets.

Some checks are heuristic review targets, not confirmed accessibility
failures. Spelling suggestions may include proper names, technical terms,
or words that are correct in context. A finding should be checked in the
source PDF and with appropriate assistive technology.

## Technology

-   Python
-   Streamlit
-   PyMuPDF
-   pikepdf
-   pandas
-   pyspellchecker

## Run locally on Windows

### 1. Clone the repository

Open PowerShell or the VS Code terminal and run:

``` powershell
git clone https://github.com/Sunitha-Accessibility/AccessMate.git
cd AccessMate
```

Alternatively, download the repository ZIP from GitHub and extract it.

### 2. Open in VS Code

In VS Code, choose **File → Open Folder** and select the `AccessMate`
folder. Open **Terminal → New Terminal**.

### 3. Create and activate a virtual environment

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

The terminal prompt should show `(.venv)` when the environment is
active.

### 4. Install dependencies

``` powershell
python -m pip install -r requirements.txt
```

### 5. Start the app

``` powershell
python -m streamlit run app.py
```

Open the local URL shown in the terminal, usually
`http://localhost:8501`.

To stop the app, focus the terminal and press **Ctrl+C**.

## Requirements file

The project `requirements.txt` contains the packages used by the app:

``` text
streamlit
pymupdf
pikepdf
pandas
pyspellchecker
```

## Deploy on Streamlit Community Cloud

1.  Visit [Streamlit Community Cloud](https://share.streamlit.io/) and
    sign in with GitHub.
2.  Create a new app.
3.  Select this repository: `Sunitha-Accessibility/AccessMate`.
4.  Choose the `main` branch and `app.py` as the app file.
5.  Deploy and wait for the build to complete.
6.  Share the app URL provided by Streamlit Cloud.

When you push a new commit to the connected branch, Streamlit Cloud
typically rebuilds the app automatically.

## Update the GitHub repository

After making changes in the project folder, run these commands in the VS
Code terminal:

``` powershell
git status
git add .
git commit -m "Describe your changes"
git push
```

## Limitations and responsible use

-   AccessMate is a pre-screening and review-support tool, not an
    accessibility certification tool.
-   Automated checks cannot fully judge the quality or usability of a
    PDF's reading order, alternative text, table structure, or reading
    experience.
-   Review targets and heuristic results may require human verification.
-   Always perform appropriate manual inspection and screen-reader
    testing before relying on a PDF as accessible.
-   Use documents you have permission to upload and process. Avoid
    uploading confidential or sensitive documents to a hosted app unless
    you understand its data handling and hosting configuration.

## Repository

[AccessMate on
GitHub](https://github.com/Sunitha-Accessibility/AccessMate)

## Project tagline

**Your PDF Accessibility Companion**\
Making every PDF accessible, one document at a time.

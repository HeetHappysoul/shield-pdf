"""One screen: pick a scan, see the result, then the proof."""

import gzip
import os
import tempfile
from pathlib import Path

import streamlit as st

from shield_pdf.report import Finding, Result
from shield_pdf.view import Bundle
from shield_pdf.web import drawing
from shield_pdf.worker import scan_safely

SAMPLES = Path(__file__).with_name("samples")
CHOICES = {
    "changed-amount": "A changed amount",
    "honest-scan": "An honest scan",
    "poor-scan": "A poor scan, harmless mistakes",
}
OWN = "own"
MOST_SHOWN = 200  # a longer list would freeze the page. The JSON report has them all
DEMO = os.environ.get("SHIELD_DEMO") == "1"
_WORDS = {"id": "ID", "text": "Text", "order": "Order to an AI", "meaning": "Meaning"}
_ORDER = {Result.SERIOUS: 0, Result.LOOK: 1}


@st.cache_data(show_spinner=False)
def sample(name: str) -> Bundle:
    data = gzip.decompress((SAMPLES / f"{name}.json.gz").read_bytes())
    return Bundle.model_validate_json(data)


def main() -> None:
    st.set_page_config(page_title="Shield", page_icon=_tab_icon(), layout="wide")
    st.html(drawing.style())
    st.html(_top())
    state = st.session_state
    state.setdefault("choice", "changed-amount")

    columns = st.columns(len(CHOICES))
    for column, (name, label) in zip(columns, CHOICES.items(), strict=True):
        kind = "primary" if state.choice == name else "secondary"
        if column.button(label, key=f"pick-{name}", type=kind, width="stretch"):
            state.choice = name
            st.rerun()

    with st.expander("Check your own PDF", expanded=state.choice == OWN):
        if DEMO:
            st.html(
                '<p class="note">This public copy runs on a server. Please don\'t '
                "upload private files. The copy on your own computer keeps every file "
                "there.</p>"
            )
        else:
            st.html(
                '<p class="note">The file stays on this computer. Shield keeps no copy '
                "after you close this page.</p>"
            )
        file = st.file_uploader("PDF, up to 30 MB and 20 pages", type="pdf")
        if file and state.get("file_id") != file.file_id:
            with st.spinner("Reading the page and its text layer. About 5 s a page."):
                state.own = _check(file.name, file.getvalue())
            state.file_id, state.choice = file.file_id, OWN
            st.rerun()

    if state.choice == OWN and "own" in state:
        _result(state.own, OWN)
    else:
        _result(sample(state.choice), state.choice)


def _check(name: str, data: bytes) -> Bundle:
    """Keep the upload only as long as the check takes."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "upload.pdf"
        path.write_bytes(data)
        result = scan_safely(path)
    result.report.file = name
    return result


def _result(bundle: Bundle, key: str) -> None:
    report = bundle.report
    st.html(drawing.banner(report))
    found = sorted(report.findings, key=lambda f: _ORDER[f.level])
    findings = found[:MOST_SHOWN]
    pages = {page.number: page for page in bundle.pages}
    if findings:
        chosen = findings[0]
        if len(findings) > 1:
            chosen = st.selectbox(
                f"{len(found)} places to check"
                + (f", the first {MOST_SHOWN} are here" if found != findings else ""),
                findings,
                format_func=_label,
                key=f"finding-{key}",
            )
        st.html(drawing.pair(pages[chosen.page], findings, chosen))
        st.html(f'<p class="reason">{chosen.reason}</p>')
    if pages:
        with st.expander("Whole page", expanded=not findings):
            number = 1
            if len(pages) > 1:
                number = st.number_input("Page", 1, len(pages), key=f"page-{key}")
            st.html(drawing.pair(pages[number], findings))
    st.subheader("What was checked")
    st.html(drawing.checks(report))
    harmless = sum(page.harmless for page in report.pages)
    if harmless:
        st.html(
            f'<p class="note">{harmless} other small differences look like honest '
            "scanning mistakes, so they aren't shown.</p>"
        )
    st.html(
        '<p class="note">Shield compares two layers of one file. It can\'t tell '
        "whether a document is genuine. A person decides.</p>"
    )
    st.download_button(
        "Download the report (JSON)",
        report.model_dump_json(indent=2),
        file_name="shield-report.json",
        mime="application/json",
        key=f"download-{key}",
    )


def _label(found: Finding) -> str:
    kind = _WORDS.get(found.kind, found.kind.capitalize())
    text = found.on_page or found.stored
    short = text if len(text) < 40 else text[:37] + "..."
    return f"{found.level.value}: {kind}, page {found.page}, “{short}”"


_MARK = (
    '<svg width="{0}" height="{0}" viewBox="0 0 44 44" fill="none" '
    'xmlns="http://www.w3.org/2000/svg"><rect x="13" y="4" width="25" height="31" '
    'rx="2" stroke="#0b4a6f" stroke-width="2.5" stroke-dasharray="4 3.2"/>'
    '<rect x="5" y="10" width="25" height="31" rx="2" fill="#0b4a6f"/>'
    '<path d="M11 19h13M11 25.5h13M11 32h7" stroke="#fff" stroke-width="2.5" '
    'stroke-linecap="round"/></svg>'
)


def _tab_icon() -> str:
    return _MARK.format(44)


def _top() -> str:
    return (
        f'<header class="top">{drawing.image(_MARK.format(44), size=44)}<div>'
        "<h1>Shield</h1><p>Does an AI read the same facts in a scan that you see on "
        "the page?</p></div></header>"
    )


main()

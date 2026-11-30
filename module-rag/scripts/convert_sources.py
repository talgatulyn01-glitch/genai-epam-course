"""data/source/*.pdf|docx  ->  data/raw/*.md  (annotated, chunk-ready)

Project requirement #2. The original files the student received are kept
untouched in data/source/. This script extracts their text, drops page
furniture, splits them into sections using per-document markers declared in
data/annotations/*.yaml, and writes markdown with YAML front matter.

Nothing is transcribed by hand, so the dataset cannot drift from the source
documents. scripts/verify_dataset.py re-checks that property afterwards.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source"
ANN = ROOT / "data" / "annotations"
RAW = ROOT / "data" / "raw"
EXTRACTED = ROOT / "data" / "extracted"


# --------------------------------------------------------------------------- #
# text extraction
# --------------------------------------------------------------------------- #
def extract_pdf(path: Path) -> str:
    exe = shutil.which("pdftotext")
    if exe:
        # Ask poppler for UTF-8 and decode it as UTF-8 explicitly. `text=True`
        # alone decodes with the *locale* encoding, which is cp1251 on a
        # Russian Windows install: the reader thread raises UnicodeDecodeError
        # and stdout comes back as None.
        try:
            out = subprocess.run(
                [exe, "-layout", "-enc", "UTF-8", str(path), "-"],
                capture_output=True, encoding="utf-8", errors="replace", check=True,
            )
            if out.stdout:
                return out.stdout
            print(f"    ! pdftotext returned no text for {path.name}; using pypdf")
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"    ! pdftotext failed on {path.name} ({exc}); using pypdf")
    from pypdf import PdfReader  # fallback: no (working) poppler installed

    return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)


def extract_docx(path: Path) -> str:
    import docx

    doc = docx.Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.replace("\n", " ").strip() for c in row.cells]
            # collapse the fully-merged rows python-docx reports as duplicates
            uniq = list(dict.fromkeys(cells))
            parts.append(" | ".join(uniq if len(uniq) > 1 else cells[:1]))
    return "\n".join(parts)


def extract(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return extract_pdf(path)
    if path.suffix.lower() == ".docx":
        return extract_docx(path)
    raise ValueError(f"unsupported source type: {path.name}")


# --------------------------------------------------------------------------- #
# cleaning + sectioning
# --------------------------------------------------------------------------- #
def clean_lines(text: str, drop_patterns: list[str]) -> list[str]:
    drops = [re.compile(p) for p in drop_patterns]
    out: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.replace(" ", " ").replace("​", "").rstrip()
        line = re.sub(r"[ \t]{3,}", "   ", line)          # squeeze layout padding
        if not line.strip():
            if out and out[-1] != "":
                out.append("")
            continue
        if any(d.search(line) for d in drops):
            continue
        out.append(line.strip())
    while out and out[0] == "":
        out.pop(0)
    return out


def split_sections(
    lines: list[str], specs: list[dict], missing: list[str] | None = None
) -> list[tuple[dict, list[str]]]:
    """Locate each declared section marker, then slice between consecutive hits.

    Headings whose marker was not found are appended to `missing`, so the
    caller can fail loudly instead of shipping a silently degraded dataset.
    """
    hits: list[tuple[int, dict]] = []
    cursor = 0
    for spec in specs:
        pattern = re.compile(spec["start"])
        found = None
        for i in range(cursor, len(lines)):
            if pattern.search(lines[i]):
                found = i
                break
        if found is None:
            print(f"    ! marker not found: {spec['heading']!r} ({spec['start']})")
            if missing is not None:
                missing.append(spec["heading"])
            continue
        hits.append((found, spec))
        cursor = found + 1

    hits.sort(key=lambda h: h[0])
    sections: list[tuple[dict, list[str]]] = []
    for idx, (start, spec) in enumerate(hits):
        end = hits[idx + 1][0] if idx + 1 < len(hits) else len(lines)
        body = [ln for ln in lines[start:end]]
        if spec.get("drop_marker_line"):
            body = body[1:]
        sections.append((spec, body))
    return sections


def render_markdown(meta: dict, sections: list[tuple[dict, list[str]]]) -> str:
    section_meta = {}
    for spec, _ in sections:
        entry = {"section_type": spec.get("section_type", "other")}
        for key in ("tags", "week", "contains_llm_prompt", "aligns_with", "note"):
            if key in spec:
                entry[key] = spec[key]
        section_meta[spec["heading"]] = entry

    front = {k: v for k, v in meta.items() if k not in {"extract", "drop_lines", "sections"}}
    front["section_meta"] = section_meta

    out = ["---", yaml.safe_dump(front, allow_unicode=True, sort_keys=False).strip(), "---", ""]
    for spec, body in sections:
        out.append(f"## {spec['heading']}")
        out.append("")
        text = "\n".join(body).strip()
        out.append(re.sub(r"\n{3,}", "\n\n", text))
        out.append("")
    return "\n".join(out) + "\n"


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    sidecars = sorted(ANN.glob("*.yaml"))
    if not sidecars:
        print(f"no annotation sidecars in {ANN}")
        return 1

    total_sections = 0
    unresolved: dict[str, list[str]] = {}
    document_sidecars = []
    for sidecar in sidecars:
        meta = yaml.safe_load(sidecar.read_text(encoding="utf-8")) or {}
        # data/annotations also holds facts.yaml (assertions for the verifier),
        # which is not a document sidecar.
        if "doc_id" not in meta:
            continue
        document_sidecars.append((sidecar, meta))

    for sidecar, meta in document_sidecars:
        doc_id = meta["doc_id"]

        src = SRC / meta["source_file"]
        if not src.exists():
            print(f"  {doc_id:<16} MISSING SOURCE {src.name}")
            continue

        text = extract(src)
        (EXTRACTED / f"{doc_id}.txt").write_text(text, encoding="utf-8")
        lines = clean_lines(text, meta.get("drop_lines", []))
        missing: list[str] = []
        sections = split_sections(lines, meta["sections"], missing)
        if missing:
            unresolved[doc_id] = missing
        md = render_markdown(meta, sections)
        (RAW / f"{doc_id}.md").write_text(md, encoding="utf-8")
        total_sections += len(sections)
        words = sum(len(" ".join(b).split()) for _, b in sections)
        print(f"  {doc_id:<16} {src.suffix[1:]:<5} {len(lines):>4} lines -> "
              f"{len(sections):>2} sections, {words:>5} words")

    # Authored documents (the Kazakh->English translation and the two derived
    # reference notes) already ship as annotated markdown: copy them verbatim.
    authored = sorted((ROOT / "data" / "authored").glob("*.md"))
    for src_md in authored:
        body = src_md.read_text(encoding="utf-8")
        (RAW / src_md.name).write_text(body, encoding="utf-8")
        n = body.count("\n## ")
        total_sections += n
        print(f"  {src_md.stem:<16} authored    {n:>2} sections")

    print(f"\n{len(document_sidecars) + len(authored)} documents, "
          f"{total_sections} sections -> {RAW}")

    if unresolved:
        bar = "!" * 72
        print(f"\n{bar}")
        print("SECTION MARKERS NOT FOUND - the dataset is degraded, not usable.")
        for doc_id, headings in unresolved.items():
            print(f"  {doc_id}: {len(headings)} missing -> {', '.join(headings[:6])}"
                  f"{' ...' if len(headings) > 6 else ''}")
        if not shutil.which("pdftotext"):
            print("\npdftotext (poppler) is not on PATH, so PDFs were read with pypdf,")
            print("whose line layout the section markers were not written for.")
            print("Install poppler and re-run:")
            print("  Windows : winget install oschwartz10612.Poppler  (or MiKTeX / Git for Windows)")
            print("  macOS   : brew install poppler")
            print("  Linux   : sudo apt install poppler-utils")
        else:
            print("\nIf a source file changed, update the markers in data/annotations/.")
        print(bar)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

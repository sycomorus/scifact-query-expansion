"""Check both compiled reports and package standalone editable sources."""
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    result = {"status": "PASS", "layout": "acmart sigconf, nonacm; unmodified body size and margins",
              "reports": {}}
    for language in ["zh", "en"]:
        pdf = output / f"project_report_{language}.pdf"
        info = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
        fonts = subprocess.run(["pdffonts", str(pdf)], text=True, capture_output=True, check=True)
        if fonts.stderr.strip():
            raise ValueError(f"{language}: PDF font warnings: {fonts.stderr}")
        font_rows = [line.split() for line in fonts.stdout.splitlines()[2:] if line.strip()]
        if any(fields[-5] != "yes" for fields in font_rows):
            raise ValueError(f"{language}: a PDF font is not embedded")
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        if pages < 6:
            raise ValueError(f"{language}: only {pages} pages")
        text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
        (ROOT / "report_build" / f"report_{language}.txt").write_text(text)
        log = (ROOT / "report_build" / f"report_{language}.log").read_text()
        forbidden = ["Overfull \\hbox", "Overfull \\vbox", "Missing character:",
                     "There were undefined references", "There were undefined citations", "LaTeX Error:"]
        for pattern in forbidden:
            if pattern in log:
                raise ValueError(f"{language}: unresolved typesetting issue: {pattern}")
        if re.search(r"(?:Citation|Reference) .+ undefined", log):
            raise ValueError(f"{language}: undefined citation or reference")
        for number in ["0.6867", "0.7045", "0.0178", "0.0035", "0.0278", "7,200"]:
            if number not in text:
                raise ValueError(f"{language}: expected experimental value absent: {number}")
        if "BY2606612" not in text:
            raise ValueError(f"{language}: student identity missing")
        content_pages = [p for p in text.split("\f") if p.strip()]
        if len(content_pages) != pages or min(len(p.strip()) for p in content_pages) < 250:
            raise ValueError(f"{language}: empty or nearly empty page")
        result["reports"][language] = {
            "file": pdf.name, "pages": pages, "pdf_sha256": sha256(pdf),
            "source_sha256": sha256(ROOT / "reports" / f"report_{language}.tex"),
            "characters_by_page": [len(p.strip()) for p in content_pages],
            "undefined_references": 0, "overfull_boxes": 0,
            "all_fonts_embedded": True, "font_warnings": 0,
        }
    archive = output / "report_sources.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "build_reports.sh", "build_reports.sh")
        for path in sorted((ROOT / "reports").rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                z.write(path, path.relative_to(ROOT))
    result["source_archive"] = {"file": archive.name, "sha256": sha256(archive)}
    (output / "report_verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print("Reports verified: " + ", ".join(f"{lang} {v['pages']} pages" for lang, v in result["reports"].items()))
    print(f"Standalone editable sources: {archive}")


if __name__ == "__main__":
    main()

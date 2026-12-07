"""Verify the compiled Beamer deck and package standalone editable sources."""
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    pdf = ROOT / "output/query_expansion_presentation.pdf"
    info = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
    count = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    dimensions = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
    width, height = map(float, dimensions.groups())
    if count != 14 or abs(width / height - 16 / 9) > .001:
        raise ValueError(f"Expected 14 landscape 16:9 slides, got {count}: {width}x{height}")
    font_info = subprocess.run(["pdffonts", str(pdf)], text=True, capture_output=True, check=True)
    if font_info.stderr.strip():
        raise ValueError(font_info.stderr)
    fonts = [r.split() for r in font_info.stdout.splitlines()[2:] if r.strip()]
    if any(r[-5] != "yes" for r in fonts):
        raise ValueError("Unembedded font")
    text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
    pages = [p for p in text.split("\f") if p.strip()]
    if len(pages) != 14 or any(len(p.strip()) < 45 for p in pages):
        raise ValueError("Missing slide text or nearly empty slide")
    if not all("备份" in p for p in pages[12:]):
        raise ValueError("Backup slides must be identified separately")
    for number in ["0.6867", "0.7045", "+0.0178", "0.0050", "0.0311", "0.9493", "0.9393"]:
        if number not in text:
            raise ValueError(f"Expected experimental value missing: {number}")
    if "BY2606612" not in text or "sycomorus/scifact-query-expansion" not in text:
        raise ValueError("Missing author or public repository")
    log = (ROOT / "presentation_build/slides.log").read_text()
    for warning in ["Overfull \\hbox", "Overfull \\vbox", "Missing character:", "LaTeX Error:"]:
        if warning in log:
            raise ValueError(f"Typesetting issue: {warning}")
    if re.search(r"(?:Citation|Reference) .+ undefined", log):
        raise ValueError("Unresolved reference")
    nav = (ROOT / "presentation_build/slides.nav").read_text()
    if not re.search(r"inserttotalframenumber\s*\{12\}", nav):
        raise ValueError("Main slide counter should exclude the two backup slides")
    data = json.loads((ROOT / "presentation/generated/presentation_data.json").read_text())
    if sum(data["timing_seconds"]) != 600 or len(data["timing_seconds"]) != 12:
        raise ValueError("Main presentation timing is not ten minutes")
    (ROOT / "presentation_build/slides.txt").write_text(text)
    output = ROOT / "output"
    archive = output / "presentation_sources.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "build_presentation.sh", "build_presentation.sh")
        for path in sorted((ROOT / "presentation").rglob("*")):
            if (path.is_file() and "__pycache__" not in path.parts
                    and path.suffix in {".tex", ".py", ".pdf", ".json", ".md", ".txt", ".png"}):
                z.write(path, path.relative_to(ROOT))
    verification = {"status": "PASS", "pages": count, "main_slides": 12, "backup_slides": 2,
                    "suggested_seconds": 600, "aspect_ratio": "16:9", "all_fonts_embedded": True,
                    "overfull_boxes": 0, "pdf_sha256": digest(pdf),
                    "source_archive_sha256": digest(archive),
                    "source_sha256": {p.name: digest(p) for p in sorted((ROOT / "presentation").glob("*.tex"))},
                    "characters_per_slide": [len(p.strip()) for p in pages]}
    (output / "presentation_verification.json").write_text(json.dumps(verification, indent=2) + "\n")
    print("Beamer presentation PASS: 12 main + 2 backup slides, 16:9, suggested 10 minutes.")
    print(f"PDF: {pdf}")
    print(f"Editable sources: {archive}")


if __name__ == "__main__":
    main()

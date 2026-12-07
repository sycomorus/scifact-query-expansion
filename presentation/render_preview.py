"""Render a contact sheet for checking slide layout (requires Pillow)."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def main():
    build = ROOT / "presentation_build"
    subprocess.run(["pdftoppm", "-scale-to", "1200", "-png",
                    str(ROOT / "output/query_expansion_presentation.pdf"), str(build / "slide")], check=True)
    paths = sorted(build.glob("slide-*.png"))
    cell_width, cell_height, columns = 560, 340, 3
    canvas = Image.new("RGB", (columns * cell_width, ((len(paths) + 2) // 3) * cell_height), "#E4E9ED")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    for index, path in enumerate(paths):
        slide = Image.open(path).convert("RGB")
        slide.thumbnail((cell_width - 12, cell_height - 30))
        x, y = (index % columns) * cell_width + 6, (index // columns) * cell_height + 24
        canvas.paste(slide, (x, y))
        label = f"{index+1:02d}" if index < 12 else f"Backup {index-11}"
        draw.text((x + 2, y - 20), label, fill="#17394D", font=font)
    target = ROOT / "output/presentation_overview.png"
    canvas.save(target)
    print(target)


if __name__ == "__main__":
    main()

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

SLIDES = [
    (
        "How a Solar Panel Works",
        ["From sunlight to electricity in four steps"],
        "Hi! In the next minute we will follow sunlight on its way through a solar panel "
        "and see how it turns into the electricity in your home.",
    ),
    (
        "1. Light hits the cell",
        ["Silicon cells absorb photons", "Each photon can free an electron"],
        "A solar panel is made of silicon cells. When sunlight hits a cell, "
        "its energy knocks electrons loose from the silicon atoms.",
    ),
    (
        "2. An electric field moves the electrons",
        ["Two silicon layers: n-type and p-type", "The junction pushes electrons one way"],
        "Each cell has two layers of silicon with different impurities. "
        "Where they meet, an electric field pushes the free electrons in one direction, "
        "and that flow is a current.",
    ),
    (
        "3. Cells are wired into strings",
        ["60 to 144 cells per panel", "Panels in series raise the voltage"],
        "One cell only makes about half a volt, so cells are connected in series inside "
        "the panel, and panels are connected into strings to reach a useful voltage.",
    ),
    (
        "4. The inverter feeds the grid",
        ["Panels make direct current", "The inverter converts it to alternating current"],
        "Finally, the inverter converts the direct current from the panels into alternating "
        "current that matches the grid. That's it, thanks for watching!",
    ),
]

NAVY = RGBColor(0x14, 0x2B, 0x4C)
SUN = RGBColor(0xF5, 0xA6, 0x23)


def build(path: Path) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    for i, (title, bullets, notes) in enumerate(SLIDES):
        slide = prs.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = NAVY if i == 0 else RGBColor(0xFF, 0xFF, 0xFF)

        bar = slide.shapes.add_shape(1, 0, Inches(7.2), prs.slide_width, Inches(0.3))
        bar.fill.solid()
        bar.fill.fore_color.rgb = SUN
        bar.line.fill.background()

        top = Inches(2.6) if i == 0 else Inches(0.8)
        box = slide.shapes.add_textbox(Inches(0.9), top, Inches(11.5), Inches(1.4))
        run = box.text_frame.paragraphs[0].add_run()
        run.text = title
        run.font.size = Pt(54 if i == 0 else 40)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else NAVY

        body = slide.shapes.add_textbox(Inches(0.9), top + Inches(1.6), Inches(11.5), Inches(4))
        for j, line in enumerate(bullets):
            para = body.text_frame.paragraphs[0] if j == 0 else body.text_frame.add_paragraph()
            para.text = line if i == 0 else f"•  {line}"
            para.font.size = Pt(28)
            para.font.color.rgb = SUN if i == 0 else RGBColor(0x33, 0x33, 0x33)
            para.space_after = Pt(14)

        slide.notes_slide.notes_text_frame.text = notes

    prs.save(path)


if __name__ == "__main__":
    out = Path(__file__).with_name("solar-basics.pptx")
    build(out)
    print(out)

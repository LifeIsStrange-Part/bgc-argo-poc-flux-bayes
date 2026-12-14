"""Introduction slides, version 2 (4 slides, built one at a time). Academic Fashion Deck style."""
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.util import Inches, Pt

INK, INK_SOFT, INK_MUTE = RGBColor(0x0E, 0x1A, 0x2B), RGBColor(0x2B, 0x3A, 0x4F), RGBColor(0x6B, 0x7A, 0x8F)
PAPER, PAPER_2, ACCENT, RULE = RGBColor(0xFA, 0xFA, 0xF7), RGBColor(0xF1, 0xEE, 0xE7), RGBColor(0xE8, 0x8A, 0x5A), RGBColor(0xC9, 0xCD, 0xD3)
SANS, MONO = "Calibri", "Courier New"          # IBM Plex / JetBrains Mono are not installed on this machine
DIR = "presentation/slides_intro/"
DECK = "POC flux, a Bayesian view"
N_SLIDES = 4

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
PX = Inches(0.8)
CW = SW - 2 * PX
TOP = Inches(0.9)
TAKE_H = Inches(0.75)
TAKE_TOP = SH - Inches(0.7) - TAKE_H


def box(s, l, t, w, h, lines, fn=SANS, fs=Pt(20), fc=INK_SOFT, align=PP_ALIGN.LEFT, autofit=False, anchor=None):
    shp = s.shapes.add_textbox(l, t, w, h)
    tf = shp.text_frame; tf.word_wrap = True
    if anchor: tf.vertical_anchor = anchor
    if autofit:
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE; tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for seg in (line if isinstance(line, list) else [line]):
            text, st = seg if isinstance(seg, tuple) else (seg, {})
            r = p.add_run(); r.text = text
            r.font.name = st.get("fn", fn); r.font.size = st.get("fs", fs); r.font.color.rgb = st.get("fc", fc)
            r.font.bold = st.get("bold", False); r.font.subscript = None
            if st.get("sub"): r.font._element.set("baseline", "-25000")
            if st.get("sup"): r.font._element.set("baseline", "30000")
    return shp


def rule(s, l, t, w, color=RULE):
    r = s.shapes.add_shape(1, l, t, w, Pt(0.75)); r.fill.solid(); r.fill.fore_color.rgb = color
    r.line.fill.background(); r.shadow.inherit = False


def picture(s, path, l, t, w, h):
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    s.shapes.add_picture(path, int(l + (w - iw * k) / 2), int(t + (h - ih * k) / 2), int(iw * k), int(ih * k))


def slide(n, title):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = PAPER
    box(s, PX, Inches(0.22), Inches(8), Inches(0.33), "§ 1  INTRODUCTION", fn=MONO, fs=Pt(12), fc=INK_MUTE)
    box(s, SW - PX - Inches(3), Inches(0.22), Inches(3), Inches(0.33), f"{n} / {N_SLIDES}", fn=MONO, fs=Pt(12), fc=INK_MUTE, align=PP_ALIGN.RIGHT)
    rule(s, 0, Inches(0.58), SW)
    box(s, PX, SH - Inches(0.48), Inches(8), Inches(0.33), DECK.upper(), fn=MONO, fs=Pt(12), fc=INK_MUTE)
    rule(s, 0, SH - Inches(0.55), SW)
    box(s, PX, TOP, CW, Inches(0.7), title, fs=Pt(34), fc=INK, autofit=True)
    return s


def takeaway(s, text):
    rule(s, PX, TAKE_TOP, CW, color=INK)
    box(s, PX, TAKE_TOP + Inches(0.08), Inches(1.6), TAKE_H, "TAKE-AWAY", fn=MONO, fs=Pt(13), fc=ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    box(s, PX + Inches(1.7), TAKE_TOP + Inches(0.08), CW - Inches(1.7), TAKE_H, text, fs=Pt(20), fc=INK, anchor=MSO_ANCHOR.MIDDLE)


BODY_TOP = TOP + Inches(0.85)
BODY_BOT = TAKE_TOP - Inches(0.15)

# Slide 1: from production to sinking particles; what flux is
s = slide(1, "Carbon fixed at the surface sinks as particles.")
FW = Inches(7.5)
picture(s, DIR + "fig_slide1_process.png", PX, BODY_TOP, FW, BODY_BOT - BODY_TOP)
RX = PX + FW + Inches(0.4); RW = SW - PX - RX
box(s, RX, BODY_TOP + Inches(0.1), RW, Inches(0.45), "What is flux?", fs=Pt(24), fc=INK)
rule(s, RX, BODY_TOP + Inches(0.65), RW)
box(s, RX, BODY_TOP + Inches(0.85), RW, Inches(0.8),
    [[("F = C × w", {"fn": MONO, "fs": Pt(32), "fc": INK})]])
box(s, RX, BODY_TOP + Inches(1.75), RW, Inches(2.0), [
    [("C", {"bold": True, "fc": INK}), ("  POC concentration (mmol C m", {}), ("−3", {"sup": True}), (")", {})],
    [("w", {"bold": True, "fc": INK}), ("  sinking speed (m d", {}), ("−1", {"sup": True}), (")", {})],
    [("F", {"bold": True, "fc": INK}), ("  flux (mmol C m", {}), ("−2", {"sup": True}), (" d", {}), ("−1", {"sup": True}), (")", {})],
], fs=Pt(17), fc=INK_SOFT)
box(s, RX, BODY_TOP + Inches(3.35), RW, Inches(0.9),
    "Floats measure C; w is assumed: 5 m/d for small, 74 m/d for large particles.", fn=MONO, fs=Pt(12), fc=INK_MUTE)
takeaway(s, "Flux is how much particulate carbon sinks through a given depth: concentration × sinking speed.")

prs.save(DIR + "intro_slides_v2.pptx")
print("saved", len(prs.slides), "slide(s)")

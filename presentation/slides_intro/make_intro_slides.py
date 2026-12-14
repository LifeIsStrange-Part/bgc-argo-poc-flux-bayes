"""Three introduction slides (Academic Fashion Deck style): sinking flux, why log-normal, our data."""
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE
from pptx.util import Inches, Pt

INK, INK_SOFT, INK_MUTE = RGBColor(0x0E, 0x1A, 0x2B), RGBColor(0x2B, 0x3A, 0x4F), RGBColor(0x6B, 0x7A, 0x8F)
PAPER, ACCENT, RULE = RGBColor(0xFA, 0xFA, 0xF7), RGBColor(0xE8, 0x8A, 0x5A), RGBColor(0xD9, 0xDC, 0xE0)
SANS, MONO = "Calibri", "Courier New"          # IBM Plex / JetBrains Mono are not installed on this machine
DIR = "presentation/slides_intro/"
DECK = "POC flux, a Bayesian view"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
PX = Inches(0.8)
CW = SW - 2 * PX
TOP = Inches(0.95)


def box(s, l, t, w, h, text, fn=SANS, fs=Pt(20), fc=INK_SOFT, bold=False, align=PP_ALIGN.LEFT, autofit=False):
    shp = s.shapes.add_textbox(l, t, w, h)
    tf = shp.text_frame; tf.word_wrap = True
    if autofit:
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE; tf.margin_top = tf.margin_bottom = 0
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for seg in (line if isinstance(line, list) else [(line, {})]):
            seg_text, style = seg if isinstance(seg, tuple) else (seg, {})
            r = p.add_run(); r.text = seg_text
            r.font.name = style.get("fn", fn); r.font.size = style.get("fs", fs)
            r.font.color.rgb = style.get("fc", fc); r.font.bold = style.get("bold", bold)
    return tf


def rule(s, l, t, w):
    r = s.shapes.add_shape(1, l, t, w, Pt(0.75)); r.fill.solid(); r.fill.fore_color.rgb = RULE; r.line.fill.background(); r.shadow.inherit = False


def slide(n, section, title, standfirst):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = PAPER
    box(s, PX, Inches(0.25), Inches(8), Inches(0.33), section.upper(), fn=MONO, fs=Pt(12), fc=INK_MUTE)
    box(s, SW - PX - Inches(3), Inches(0.25), Inches(3), Inches(0.33), f"{n} / 3", fn=MONO, fs=Pt(12), fc=INK_MUTE, align=PP_ALIGN.RIGHT)
    rule(s, 0, Inches(0.6), SW)
    box(s, PX, SH - Inches(0.5), Inches(8), Inches(0.33), DECK.upper(), fn=MONO, fs=Pt(12), fc=INK_MUTE)
    box(s, SW - PX - Inches(3), SH - Inches(0.5), Inches(3), Inches(0.33), "INTRODUCTION", fn=MONO, fs=Pt(12), fc=INK_MUTE, align=PP_ALIGN.RIGHT)
    rule(s, 0, SH - Inches(0.58), SW)
    box(s, PX, TOP, CW, Inches(0.75), title, fs=Pt(34), fc=INK, autofit=True)
    box(s, PX, TOP + Inches(0.8), CW, Inches(0.7), standfirst, fs=Pt(20), fc=INK_SOFT, autofit=True)
    return s


def picture(s, path, l, t, w, h):
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    s.shapes.add_picture(path, int(l + (w - iw * k) / 2), int(t + (h - ih * k) / 2), int(iw * k), int(ih * k))


def numbered(s, l, t, w, items, gap=Inches(0.9)):
    for i, (head, body) in enumerate(items):
        y = t + i * gap
        rule(s, l, y, w)
        box(s, l, y + Inches(0.06), Inches(0.6), Inches(0.4), f"{i + 1:02d}", fn=MONO, fs=Pt(14), fc=INK_MUTE)
        box(s, l + Inches(0.6), y + Inches(0.02), w - Inches(0.6), gap - Inches(0.05), [[(head + "  ", {"bold": True, "fc": INK}), (body, {})]], fs=Pt(17))


BODY_TOP = TOP + Inches(1.6)
BODY_H = SH - Inches(0.75) - BODY_TOP

# 1. What sinking flux is
s = slide(1, "§ 1  Background", "Sinking particles carry carbon from the surface to the deep ocean.",
          "Part of the carbon fixed by phytoplankton sinks as particles; most of it is consumed on the way down.")
LW = Inches(5.3)
numbered(s, PX, BODY_TOP, LW, [
    ("Production.", "Phytoplankton fix CO₂ in the sunlit layer."),
    ("Export.", "Dead cells, aggregates (marine snow) and fecal pellets sink."),
    ("Attenuation.", "Bacteria and zooplankton eat and respire most particles: flux falls with depth (Martin curve)."),
    ("Storage.", "Carbon that sinks below about 1000 m stays out of the atmosphere for centuries."),
])
box(s, PX, BODY_TOP + Inches(3.75), LW, Inches(0.55),
    "BGC-Argo floats: optical backscatter → particle concentration → flux = concentration × sinking speed (5 m/d small, 74 m/d large particles).",
    fn=MONO, fs=Pt(11), fc=INK_MUTE)
picture(s, DIR + "fig1_sinking.png", PX + LW + Inches(0.3), BODY_TOP - Inches(0.1), CW - LW - Inches(0.3), BODY_H + Inches(0.1))

# 2. Why a log-normal
s = slide(2, "§ 1  Background", "Flux is a product of many factors, so its logarithm is a sum.",
          "Central limit theorem: a sum of many independent terms is close to normal, so ln F is normal and F log-normal.")
LW = Inches(5.0)
box(s, PX, BODY_TOP, LW, Inches(1.9), [
    [("F  = P × e × s", {}), ("1", {"fs": Pt(13)}), (" × s", {}), ("2", {"fs": Pt(13)}), (" × … × s", {}), ("n", {"fs": Pt(13)})],
    "",
    [("ln F = ln P + ln e + Σ ln s", {}), ("k", {"fs": Pt(13)})],
    "",
    [("ln F ≈ Normal(μ, σ)", {"fc": ACCENT, "bold": True})],
], fn=MONO, fs=Pt(19), fc=INK)
rule(s, PX, BODY_TOP + Inches(2.05), LW)
box(s, PX, BODY_TOP + Inches(2.15), LW, Inches(2.4), [
    [("P", {"bold": True, "fc": INK}), ("  production at the surface", {})],
    [("e", {"bold": True, "fc": INK}), ("  share of it that sinks out (export)", {})],
    [("s", {"bold": True, "fc": INK}), ("k", {"fs": Pt(12), "bold": True, "fc": INK}), ("  share that survives layer k", {})],
    "",
    "Each factor varies from place to place and day to day; multiplying them gives a long right tail (Cael et al. 2018).",
], fs=Pt(17))
picture(s, DIR + "fig2_product.png", PX + LW + Inches(0.3), BODY_TOP - Inches(0.1), CW - LW - Inches(0.3), BODY_H + Inches(0.1))

# 3. Our data
s = slide(3, "§ 1  Background", "Our flux data are right-skewed, and close to normal after taking the log.",
          "651,590 segments (100 dbar means, 100–1000 dbar) from about 75,000 BGC-Argo profiles. On the log scale the bulk is close to normal; the flat top and the long upper tail are not.")
FIG_H = Inches(2.75)
picture(s, DIR + "fig3_data.png", PX, BODY_TOP - Inches(0.05), CW, FIG_H)
stats_top = BODY_TOP + FIG_H + Inches(0.1)
cols = [("19%", "of the bins carry half of the total flux"),
        ("62%", "of the flux is in the largest 29% of bins (sediment traps: 71%, Cael et al. 2021)"),
        ("1.5×", "mean / median: a few large events pull the mean up")]
cw = (CW - Inches(0.6)) / 3
for i, (num, label) in enumerate(cols):
    l = PX + i * (cw + Inches(0.3))
    rule(s, l, stats_top, cw)
    box(s, l, stats_top + Inches(0.05), cw, Inches(0.6), num, fn=MONO, fs=Pt(32), fc=INK)
    box(s, l, stats_top + Inches(0.68), cw, Inches(0.75), label, fs=Pt(15))

prs.save(DIR + "intro_slides.pptx")
print("saved")

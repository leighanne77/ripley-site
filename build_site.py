#!/usr/bin/env python3
"""Build the Ripley Decision Advantage static site (EGON Space Retro system, Brand Guidelines v1.5).
Ripley identity on the EGON visual system. Six self-contained pages, fonts base64-embedded.
Source of truth for the Ripley mountain mark geometry: MARK_SVG below.
"""
import base64, html, os, pathlib, re, urllib.parse

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "site"
OUT.mkdir(exist_ok=True)

def b64(p):
    return base64.b64encode(open(p, "rb").read()).decode()

def svg_asset(name):
    """Inline an SVG wordmark. Strips width/height so CSS controls the size —
    the viewBox alone keeps the aspect ratio."""
    s = (ROOT / "assets" / name).read_text().strip()
    s = re.sub(r'<\?xml[^>]*\?>\s*', '', s)
    s = re.sub(r'\s(width|height)="[^"]*"', '', s, count=2)
    return s

OSWALD = b64(ROOT / "fonts" / "Oswald-700.woff2")
QUICKSAND = b64(ROOT / "fonts" / "Quicksand-700.woff2")

# Partner wordmarks for the Current work thumbnails, recoloured cream to sit on
# navy panels. EGON from the web-demo asset; DIN from the bigdin.net lockup.
EGON_WORDMARK = svg_asset("egon-wordmark.svg")
DIN_WORDMARK = svg_asset("din-wordmark.svg")
# class goes on the <svg> itself, not a wrapper: both marks must be direct flex
# items of the panel or they size by different rules
DAN_WORDMARK = svg_asset("dan-wordmark.svg").replace('<svg ', '<svg class="dan" ', 1)

# Bio portrait, inlined like everything else so the page makes no external
# request. Source was 800px PNG at 601KB; downscaled to 560px JPEG at 68KB
# before encoding, or the data URI would have tripled the page.
BIO_PORTRAIT = b64(ROOT / "assets" / "bio-portrait.jpg")
# One thumbnail per page of the FDE infographic, rendered from its HTML source
# (see CLAUDE.md, "The principal thumbnails") and inlined like the portrait.
FDE_THUMBS = [b64(ROOT / "assets" / f"fde-p{n}.webp") for n in (1, 2, 3)]

# ---- Ripley mountain mark: geometric filled silhouette, true-knockout zigzag snowcaps
# (EGON-style: fill-rule evenodd, page shows through the caps; fill:currentColor)
MARK_PATHS = (
    '<path fill="currentColor" fill-rule="evenodd" d="M34 34 L66 92 L2 92 Z '
    'M25.5 52 L42.5 52 L45.5 59 L41.5 54.5 L37.5 59 L33.5 54.5 L29.5 59 L25.5 54.5 L22 59 Z"/>'
    '<path fill="currentColor" fill-rule="evenodd" d="M78 10 L118 92 L38 92 Z '
    'M68 32.5 L88 32.5 L91.5 41 L87 35.5 L82.5 41 L78 35.5 L73.5 41 L69 35.5 L64.5 41 Z"/>'
)
def mark_svg(cls=""):
    return (f'<svg class="{cls}" viewBox="0 0 120 100" role="img" aria-label="Ripley mountain mark" '
            f'xmlns="http://www.w3.org/2000/svg">{MARK_PATHS}</svg>')

# ---- Motion. Every animated block rests in its finished state; the keyframes
# play only once MOTION_JS has added .run to a [data-anim] block that scrolled
# into view. No script, or reduced motion asked for: nothing moves.
#
# The governance strip is one 20-second timeline shared by twenty keyframe sets,
# so the stops are generated from one table instead of being typed twenty times.
def _kf(name, stops):
    return "@keyframes %s{%s}" % (name, "".join("%s%%{%s}" % (pct, d) for pct, d in stops))

def _held(changes, look):
    """(percent, state) change points -> stops that hold each state until the
    next change, then ease into the new one over one percent of the loop."""
    stops = [(changes[0][0], look[changes[0][1]])]
    for (_, prev), (pct, state) in zip(changes, changes[1:]):
        stops += [(pct, look[prev]), (pct + 1, look[state])]
    return stops + [(100, look[changes[-1][1]])]

# Percent of the loop at which each gate's lamp changes state. The token reaches
# gate 2, is sent back to gate 1, and passes gate 2 on its second try.
GOV_GATES = {
    1: [(0, "idle"), (2, "live"), (5, "pass"), (22, "live"), (25, "pass"), (93, "idle")],
    2: [(0, "idle"), (12, "live"), (14, "fail"), (19, "idle"), (32, "live"), (34, "pass"),
        (93, "idle")],
    3: [(0, "idle"), (41, "live"), (43, "pass"), (93, "idle")],
    4: [(0, "idle"), (50, "live"), (52, "pass"), (93, "idle")],
    5: [(0, "idle"), (59, "live"), (61, "pass"), (93, "idle")],
    6: [(0, "idle"), (68, "live"), (70, "pass"), (93, "idle")],
}
_NO_GLOW = "box-shadow:0 0 0 0 rgba(232,168,42,0)"
GOV_LAMP = {
    "idle": "background:#fff;border-color:#B9C0C8;" + _NO_GLOW,
    "live": "background:#fff;border-color:#E8A82A;box-shadow:0 0 0 6px rgba(232,168,42,.3)",
    "pass": "background:#4A6B8A;border-color:#4A6B8A;" + _NO_GLOW,
    "fail": "background:#C8202F;border-color:#C8202F;box-shadow:0 0 0 6px rgba(200,32,47,.2)",
}
GOV_CARD = {
    "idle": "border-top-color:#ccc;background:#fff",
    "live": "border-top-color:#E8A82A;background:#FAF6EC",
    "pass": "border-top-color:#4A6B8A;background:#fff",
    "fail": "border-top-color:#C8202F;background:#FBEEEF",
}

def gov_keyframes():
    out, loop = [], "20s linear infinite"
    for g, changes in GOV_GATES.items():
        lamp, card = dict(GOV_LAMP), dict(GOV_CARD)
        if g == 6:  # the last gate is a person: gold, not blue
            lamp["pass"] = "background:#E8A82A;border-color:#E8A82A;" + _NO_GLOW
            card["pass"] = "border-top-color:#E8A82A;background:#fff"
        tick = {k: "opacity:%d" % (k == "pass") for k in lamp}
        out += [_kf("gl%d" % g, _held(changes, lamp)), _kf("gc%d" % g, _held(changes, card)),
                _kf("gt%d" % g, _held(changes, tick)),
                ".gov.run .g%d{animation:gc%d %s}" % (g, g, loop),
                ".gov.run .g%d .lamp{animation:gl%d %s}" % (g, g, loop),
                ".gov.run .g%d .lamp::after{animation:gt%d %s}" % (g, g, loop)]
    cross = {k: "opacity:%d" % (k == "fail") for k in GOV_LAMP}
    out += [_kf("gx2", _held(GOV_GATES[2], cross)),
            ".gov.run .g2 .lamp::before{animation:gx2 %s}" % loop]
    # The token: where it is (percent of the rail), whether it shows, its colour.
    # It hides once a lamp gives its verdict and shows again as it leaves.
    where = [(0, 0), (8, 0), (12, 20), (18, 20), (22, 0), (28, 0), (32, 20), (37, 20), (41, 40),
             (46, 40), (50, 60), (55, 60), (59, 80), (64, 80), (68, 100), (100, 100)]
    seen = [(0, 0), (2, 1)]
    for verdict, leave in ((5, 8), (14, 18), (25, 28), (34, 37), (43, 46), (52, 55), (61, 64)):
        seen += [(verdict, 1), (verdict + 1, 0), (leave - 1, 0), (leave, 1)]
    seen += [(70, 1), (71, 0), (100, 0)]
    navy, red = "background:#1A2332", "background:#C8202F"
    out += [_kf("gtx", [(pct, "transform:translateX(%d%%)" % v) for pct, v in where]),
            _kf("gto", [(pct, "opacity:%d" % v) for pct, v in seen]),
            _kf("gtk", [(0, navy), (15, navy), (16, red), (23, red), (24, navy), (100, navy)]),
            _kf("gb1", [(pct, "opacity:%d" % v) for pct, v in
                        ((0, 0), (14, 0), (15, 1), (21, 1), (22, 0), (100, 0))]),
            _kf("gb2", [(pct, "opacity:%d" % v) for pct, v in
                        ((0, 0), (70, 0), (71, 1), (93, 1), (94, 0), (100, 0))])]
    return "\n".join(out)

CSS = """
:root{
  --red:#C8202F; --gold:#E8A82A; --blue:#4A6B8A; --navy:#1A2332; --cream:#F5EEE0;
  --red-soft:#D43545; --gold-soft:#F0BB52; --cream-soft:#FAF6EC;
}
@font-face{font-family:'Oswald';font-weight:700;font-style:normal;font-display:swap;
  src:url(data:font/woff2;base64,__OSWALD__) format('woff2');}
@font-face{font-family:'Quicksand';font-weight:700;font-style:normal;font-display:swap;
  src:url(data:font/woff2;base64,__QUICKSAND__) format('woff2');}
*{box-sizing:border-box;margin:0;padding:0;}
html{scroll-behavior:smooth;}
body{font-family:Arial,Helvetica,sans-serif;color:var(--navy);background:#fff;
  font-size:16px;line-height:1.5;}
.bar-red{height:10px;background:var(--red);}
.bar-gold{height:4px;background:var(--gold);}
/* header */
header{display:flex;align-items:center;justify-content:space-between;gap:24px;
  max-width:1060px;margin:0 auto;padding:18px 24px;}
.lockup{display:flex;align-items:center;gap:14px;color:var(--navy);text-decoration:none;}
.lockup svg{width:46px;height:38px;flex:none;}
.lockup .wm{font-family:'Quicksand',Arial,sans-serif;font-weight:700;font-size:23px;
  letter-spacing:.5px;line-height:1.05;}
.lockup .tag{font-family:Arial,sans-serif;font-weight:700;font-size:9.5px;
  letter-spacing:3.2px;color:var(--blue);margin-top:3px;}
nav{display:flex;gap:22px;flex-wrap:wrap;}
nav a{font-family:Arial,sans-serif;font-weight:700;font-size:12px;letter-spacing:2px;
  text-transform:uppercase;color:var(--navy);text-decoration:none;padding:4px 0;
  border-bottom:2px solid transparent;}
nav a:hover{color:var(--red);}
nav a.active{color:var(--red);border-bottom-color:var(--gold);}
/* layout */
main{max-width:1060px;margin:0 auto;padding:8px 24px 64px;}
/* type scale */
h1{font-family:'Oswald','Arial Black',Impact,sans-serif;font-weight:700;color:var(--red);
  font-size:44px;line-height:1.1;margin:34px 0 0;}
.h1-rule{width:120px;height:4px;background:var(--gold);margin:12px 0 26px;}
h2{font-family:Arial,sans-serif;font-weight:700;color:var(--navy);font-size:26px;
  line-height:1.2;margin:38px 0 10px;}
h3{font-family:Arial,sans-serif;font-weight:700;color:var(--blue);font-size:19px;
  line-height:1.3;margin:24px 0 6px;}
h4{font-family:Arial,sans-serif;font-weight:700;font-size:14px;letter-spacing:2px;
  text-transform:uppercase;margin:18px 0 4px;}
p{margin:0 0 12px;}
a{color:var(--blue);}
strong{font-weight:700;}
.num{font-family:'Courier New',Consolas,monospace;font-weight:700;}
/* bullets (§5.3): level-1 red filled square */
ul{list-style:none;margin:0 0 14px;}
ul li{padding-left:22px;position:relative;margin-bottom:7px;}
ul li::before{content:"\\25AA";color:var(--red);font-weight:700;position:absolute;left:0;top:0;}
ul ul{margin:7px 0 0;}
ul ul li::before{content:"\\2013";color:var(--navy);}
/* callout (§8.4) */
.callout{background:var(--cream);border-left:4px solid var(--blue);
  border-top:1.5px solid var(--blue);border-bottom:1.5px solid var(--blue);
  border-right:1px solid var(--gold);padding:20px 24px;margin:26px 0;}
.callout .ctitle{font-family:'Oswald',sans-serif;font-weight:700;color:var(--blue);
  font-size:19px;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:8px;}
.callout p:last-child{margin-bottom:0;}
/* stars */
.stars{color:var(--red);letter-spacing:14px;font-size:18px;text-align:center;margin:18px 0;}
/* hero (title-slide anatomy, §9.1) */
.hero{text-align:center;padding:44px 0 10px;}
.hero svg{width:120px;height:100px;color:var(--navy);}
.hero .wm{font-family:'Quicksand',Arial,sans-serif;font-weight:700;font-size:46px;
  color:var(--navy);margin-top:10px;}
.hero .tag{font-family:Arial,sans-serif;font-weight:700;font-size:14px;letter-spacing:6px;
  color:var(--blue);text-transform:uppercase;margin-top:4px;}
.hero .rule{width:180px;height:3px;background:var(--gold);margin:22px auto;}
.hero h1{margin:0;}
.hero .why{max-width:700px;margin:20px auto 0;font-size:17px;line-height:1.55;color:var(--navy);}
.hero .gps{max-width:700px;margin:12px auto 0;font-size:16px;line-height:1.5;font-style:italic;
  color:var(--blue);}
.hero .sub{font-size:19px;color:var(--navy);margin-top:18px;}
.hero .doctype{font-style:italic;color:var(--blue);font-size:14px;margin-top:8px;}
/* services grid */
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:18px;margin:18px 0;}
.card{border:1px solid #ccc;border-top:4px solid var(--red);padding:18px;}
.card h3{margin-top:0;color:var(--navy);}
.card .kick{font-family:'Oswald',sans-serif;color:var(--red);font-size:13px;
  letter-spacing:2px;text-transform:uppercase;}
.icon{width:42px;height:42px;display:block;color:var(--navy);}
.card-icon{width:42px;height:42px;display:block;margin:10px 0 4px;color:var(--blue);
  transition:color .12s;}
h2 .icon{width:26px;height:26px;display:inline-block;vertical-align:-4px;margin-right:9px;
  color:var(--red);}
a.card{display:block;text-decoration:none;color:inherit;transition:background .12s,border-color .12s;}
a.card:hover .card-icon{color:var(--red);}
a.card:hover{background:var(--cream-soft);border-color:var(--red);}
a.card:hover h3{color:var(--red);}
.card .mailcue{display:block;margin-top:10px;font-family:'Oswald',sans-serif;font-size:12px;
  letter-spacing:2px;text-transform:uppercase;color:var(--blue);text-decoration:none;}
a.card:hover .mailcue,.card a.mailcue:hover{color:var(--red);}
.card a.mailcue+a.mailcue{margin-top:6px;}
/* current work: two side-by-side blocks with wordmark thumbnails */
.work-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:22px;
  margin:18px 0 10px;}
.work-card{border:1px solid #ccc;border-top:4px solid var(--red);display:flex;
  flex-direction:column;}
/* Fixed panel height so both cards line up: the wordmarks have very different
   aspect ratios (EGON 4.2:1, DIN 2.4:1), so sizing by width alone left EGON's
   panel short. Cap both dimensions and let each mark land where it fits. */
/* All three wordmarks carry the same 425-unit letter band. EGON and DIN are
   cropped to a matching 437-unit box so a single height renders both at the
   same letter size; DAN's box is taller only because it keeps its halo.
   Aligned flex-end so every mark sits on the same baseline across cards. */
.work-thumb{background:var(--navy);padding:0 24px 42px;display:flex;
  align-items:flex-end;justify-content:center;height:140px;}
.work-thumb svg{height:40px;width:auto;max-width:100%;display:block;}
/* Two marks share one panel. Both carry the same 425-unit letter band, but
   DAN's box is taller because it keeps the halo above the letters. Sizing DAN
   to 55px against DIN's 40px lands both letterforms at ~39px; the extra height
   is halo. Aligned flex-end so the baselines line up and the glow rises above
   DIN rather than pushing DAN down. Pair is 266px wide against 278 available
   in the narrowest grid column. */
.work-thumb.two{gap:14px;padding-left:16px;padding-right:16px;}
.work-thumb.two svg.dan{height:55px;}
.work-thumb .sep{width:1px;height:30px;background:rgba(245,238,224,.3);flex:none;}
.work-body{padding:16px 20px 20px;}
.work-body h3{margin:0 0 4px;color:var(--navy);font-size:17px;}
.work-body .meta{font-style:italic;color:var(--blue);font-size:13px;margin-bottom:10px;}
.work-body p{font-size:15px;}
.work-body ul{margin-bottom:10px;}
.work-body ul li{font-size:14px;margin-bottom:6px;}
/* quiet "more" link riding beside a heading */
.more{font-family:Arial,sans-serif;font-weight:400;font-size:13px;letter-spacing:.4px;
  color:#8D96A2;text-decoration:none;margin-left:11px;vertical-align:3px;}
.more:hover{color:var(--red);text-decoration:underline;}
/* index: the firm and track record side by side */
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:0 44px;align-items:start;}
/* index: the principal as three clickable page thumbnails */
.fde-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:16px 0 10px;}
a.fde{display:block;text-decoration:none;color:inherit;border:1px solid #ccc;
  border-top:4px solid var(--red);background:#fff;transition:border-color .12s,background .12s;}
a.fde img{display:block;width:100%;height:auto;border-bottom:1px solid #e3e3e3;}
a.fde .fde-cap{display:block;padding:12px 14px 14px;}
a.fde .fde-n{font-family:'Oswald',sans-serif;color:var(--red);font-size:13px;letter-spacing:2px;}
a.fde .fde-t{display:block;font-weight:700;color:var(--navy);font-size:15px;margin-top:3px;
  line-height:1.35;}
a.fde .fde-cue{display:block;margin-top:9px;font-family:'Oswald',sans-serif;font-size:12px;
  letter-spacing:2px;text-transform:uppercase;color:var(--blue);}
a.fde:hover{border-color:var(--red);background:var(--cream-soft);}
a.fde:hover .fde-t,a.fde:hover .fde-cue{color:var(--red);}
@media (max-width:760px){.two-col,.fde-grid{grid-template-columns:1fr;}}
/* index: stack as a striped band of chips, one row per layer */
.stack{border-top:4px solid var(--red);border-bottom:2px solid var(--gold);margin:16px 0 10px;}
.srow{display:grid;grid-template-columns:200px 1fr;gap:10px 14px;align-items:center;
  padding:12px 16px;border-top:1px solid #e3e3e3;}
.srow:first-child{border-top:0;}
.srow:nth-child(even){background:var(--cream);}
.sk{font-weight:700;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--blue);}
.sv{display:flex;flex-wrap:wrap;gap:6px;}
.sv span{background:var(--navy);color:var(--cream);font-weight:700;font-size:12px;
  padding:4px 9px;white-space:nowrap;}
.sv span.hl{background:var(--red);color:#fff;}
@media (max-width:560px){.srow{grid-template-columns:1fr;gap:6px;}}
/* biography page: portrait beside the lead, then numbered sections */
.bio-head{display:grid;grid-template-columns:190px 1fr;gap:28px;align-items:start;
  margin:0 0 8px;}
.bio-head img{width:100%;height:auto;display:block;border-top:4px solid var(--red);
  border-bottom:2px solid var(--gold);}
.bio-lead{font-size:19px;line-height:1.45;margin:0 0 6px;}
.bio-dl{font-size:14px;color:#8D96A2;margin:10px 0 0;}
.bio-sec,.phase{display:grid;grid-template-columns:54px 1fr;gap:0 18px;margin:28px 0;
  border-top:1px solid #e3e3e3;padding-top:22px;}
.bio-sec .bn,.phase .bn{font-family:'Oswald',sans-serif;font-size:30px;color:var(--gold);
  line-height:1;}
.bio-sec h2{margin:0 0 10px;font-size:22px;}
.bio-sec p:last-child,.bio-sec ul:last-child,.phase p:last-child{margin-bottom:0;}
/* engagement phases on the EGON service page: same shape, h3 inside */
.phase h3{margin:0 0 8px;color:var(--navy);}
/* two CTAs side by side, centred */
.cta-row{display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin:22px 0 6px;}
.cta-row .cta{margin:0;}
@media (max-width:560px){
  .bio-sec,.phase{grid-template-columns:1fr;}
  .bio-sec .bn,.phase .bn{margin-bottom:8px;}
  .bio-head{grid-template-columns:1fr;gap:16px;}
  .bio-head img{max-width:190px;}
}
/* ---- EGON graphics ---- */
/* hazard tiles */
.hz-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(94px,1fr));gap:10px;
  margin:16px 0 8px;}
.hz{background:var(--navy);color:var(--cream);padding:15px 6px 12px;text-align:center;}
.hz svg{width:28px;height:28px;color:var(--cream);margin:0 auto 8px;display:block;}
.hz span{font-weight:700;font-size:10px;letter-spacing:1.5px;text-transform:uppercase;}
/* asset-class strip */
.ac-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:10px;margin:14px 0;}
.ac{border:1px solid #ccc;border-top:3px solid var(--blue);padding:11px 8px;text-align:center;
  font-weight:700;font-size:10.5px;letter-spacing:1.5px;text-transform:uppercase;color:var(--navy);}
/* then / now service-life diagram */
.tn-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:20px;margin:16px 0;}
.tn{border:1px solid #ccc;border-top:4px solid var(--red);padding:15px 18px 18px;}
.tn .k{font-family:'Oswald',sans-serif;font-size:23px;letter-spacing:2px;color:var(--navy);}
.tn .cap{font-weight:700;font-size:10.5px;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--blue);margin:2px 0 14px;}
.tn-track{position:relative;height:62px;}
.tn-life,.tn-loss{position:absolute;height:24px;display:flex;align-items:center;
  justify-content:center;font-weight:700;font-size:9.5px;letter-spacing:1.5px;
  text-transform:uppercase;}
.tn-life{top:0;background:var(--blue);color:#fff;}
.tn-loss{top:32px;border:2px dashed var(--red);color:var(--red);}
.tn p{font-size:13px;margin:8px 0 0;}
/* ranked risks */
.risk{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;padding:9px 0;
  border-bottom:1px solid #e4e4e4;}
.risk .rk{font-family:'Oswald',sans-serif;color:var(--red);font-size:14px;min-width:24px;}
.risk .rt{font-weight:700;font-size:15px;}
.risk .rd{font-size:13px;color:#555;flex:1 1 220px;}
.sev{font-weight:700;font-size:9.5px;letter-spacing:1.4px;text-transform:uppercase;
  padding:2px 7px;color:#fff;white-space:nowrap;}
.sev-c{background:var(--red);}
.sev-h{background:var(--gold);color:var(--navy);}
.sev-m{background:var(--blue);}
/* six-step flow */
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(148px,1fr));gap:12px;margin:18px 0;}
.step{border:1px solid #ccc;border-top:3px solid var(--gold);padding:13px 14px 15px;}
.step .n{font-family:'Oswald',sans-serif;font-size:13px;letter-spacing:2px;color:var(--gold);}
.step .t{font-weight:700;font-size:12.5px;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--navy);margin:5px 0 6px;}
.step p{font-size:13px;margin:0;color:#444;}
.step-art{width:100%;height:auto;display:block;margin:9px 0 10px;border:1px solid #dfe3e7;}
/* type chips */
.chip{font-weight:700;font-size:9.5px;letter-spacing:1.2px;text-transform:uppercase;
  padding:2px 8px;white-space:nowrap;}
.chip-g{background:var(--navy);color:var(--cream);}
.chip-n{background:var(--blue);color:#fff;}
.tbd{font-family:'Courier New',Consolas,monospace;font-weight:700;color:var(--blue);}
.srcnote{font-size:12px;color:#666;font-style:italic;margin-top:10px;}
.ref-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:22px;align-items:center;margin:16px 0 6px;}
.ref-scale{border:1px solid #ccc;border-top:4px solid var(--gold);padding:16px 18px 12px;text-align:center;}
.ref-scale svg{width:100%;max-width:320px;height:auto;display:block;margin:0 auto 8px;}
.ref-scale p{font-size:13px;margin:0;color:#444;}
.ticks{list-style:none;padding:0;margin:0;}
.ticks li{background:var(--cream);border-left:4px solid var(--blue);padding:10px 14px;margin:0 0 8px;font-size:15px;}
.ticks li::before{content:"✓";position:static;display:inline;width:auto;height:auto;background:none;color:var(--blue);font-weight:700;margin-right:10px;}
.path{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0 8px;}
.path .step{border-top-color:var(--red);}
.path .step .n{color:var(--red);}
/* USACE process-fit: their phases on top, EGON capability cards beneath */
.phase-bar{display:grid;grid-template-columns:repeat(auto-fit,minmax(88px,1fr));gap:3px;
  margin:16px 0 0;}
.ph{background:#E4E8EC;color:var(--navy);padding:9px 5px;text-align:center;font-size:9.5px;
  font-weight:700;letter-spacing:1px;text-transform:uppercase;}
.ph .pn{display:block;font-family:'Oswald',sans-serif;font-size:13px;letter-spacing:1px;}
.ph.done{background:var(--blue);color:#fff;}
.ph.now{background:var(--red);color:#fff;}
.gates{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:3px;
  margin:3px 0 18px;}
.gate{background:var(--cream);border-top:3px solid var(--gold);padding:9px 10px;font-size:10px;
  font-weight:700;letter-spacing:1.2px;text-transform:uppercase;color:var(--navy);
  text-align:center;}
.fit-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:18px;
  margin:18px 0;}
.fit{border:1px solid #ccc;border-top:4px solid var(--red);padding:15px 18px 18px;}
.fit.pending{border-top-color:var(--gold);}
.fit .phn{font-family:'Oswald',sans-serif;font-size:12px;letter-spacing:2px;color:var(--red);}
.fit .fh{font-weight:700;font-size:16px;color:var(--navy);margin:3px 0 4px;}
.fit .lbl{font-size:9.5px;font-weight:700;letter-spacing:1.4px;text-transform:uppercase;
  color:var(--blue);margin-top:12px;}
.fit p{font-size:13.5px;margin:3px 0 0;}
.fit .green{background:var(--cream);border-left:3px solid var(--gold);padding:9px 11px;
  margin-top:11px;font-size:13.5px;font-weight:700;color:var(--navy);}
.fit .green em{display:block;font-weight:400;font-size:11px;color:#666;margin-top:3px;}
.notbuilt{display:inline-block;background:var(--gold);color:var(--navy);font-size:9.5px;
  font-weight:700;letter-spacing:1.4px;text-transform:uppercase;padding:2px 8px;margin-bottom:8px;}
.blank{border-bottom:2px solid var(--red);padding:0 20px;}
/* asset scale band */
.stat-band{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:2px;
  background:var(--navy);margin:16px 0;}
.stat{padding:16px 12px;text-align:center;}
.stat .v{font-family:'Oswald',sans-serif;font-size:28px;color:var(--gold);line-height:1.1;}
.stat .l{font-size:10.5px;letter-spacing:1.4px;text-transform:uppercase;color:var(--cream);
  margin-top:5px;font-weight:700;}
/* quote (§9.4) */
.quote{margin:34px 0;padding:8px 0;text-align:center;}
.quote .q{font-family:'Oswald',sans-serif;font-weight:700;color:var(--red);
  font-size:28px;line-height:1.25;}
.quote .attr{color:var(--navy);font-size:14px;margin-top:10px;}
/* table (§8.5) */
table{border-collapse:collapse;width:100%;margin:18px 0;}
th{background:var(--red);color:#fff;font-family:'Oswald',Arial,sans-serif;font-weight:700;
  letter-spacing:1px;text-align:left;padding:12px 14px;font-size:15px;}
td{border:1px solid #ccc;padding:11px 14px;vertical-align:top;font-size:15px;}
tr:nth-child(even) td{background:var(--cream);}
td.dom{font-weight:700;white-space:nowrap;}
/* footer (§9.2 footer bar) */
footer{background:var(--navy);color:var(--cream-soft);}
.finner{max-width:1060px;margin:0 auto;padding:30px 24px;display:flex;flex-wrap:wrap;
  gap:22px;align-items:center;justify-content:space-between;}
.fmark{display:flex;align-items:center;gap:12px;color:var(--cream);}
.fmark svg{width:38px;height:32px;}
.fmark .wm{font-family:'Quicksand',Arial,sans-serif;font-weight:700;font-size:17px;}
.fmeta{color:var(--gold-soft);font-size:12px;letter-spacing:2px;text-transform:uppercase;
  font-weight:700;}
.fstars{color:var(--red-soft);letter-spacing:10px;font-size:14px;}
.flinks{display:flex;gap:16px;flex-wrap:wrap;}
.flinks a{color:var(--cream-soft);font-size:13px;text-decoration:none;}
.flinks a:hover{color:var(--gold-soft);text-decoration:underline;}
.fnote{width:100%;text-align:center;font-size:12px;color:#8FA0B8;margin-top:2px;}
.cta{display:inline-block;background:var(--red);color:#fff;font-family:'Oswald',sans-serif;
  font-weight:700;letter-spacing:2px;text-transform:uppercase;font-size:15px;
  padding:12px 26px;text-decoration:none;margin:10px 0;}
.cta:hover{background:var(--navy);color:var(--cream);}
.contact-big{font-size:22px;font-weight:700;}
.legal p, .legal li{font-size:15px;}
.legal h2{font-size:22px;margin-top:30px;}
@media (max-width:640px){
  h1{font-size:34px;} .hero .wm{font-size:34px;} header{flex-direction:column;gap:10px;}
  .quote .q{font-size:22px;}
}
/* five service cards: three across, then two */
@media (min-width:900px){
  .grid.svc{grid-template-columns:repeat(6,1fr);}
  .grid.svc>*{grid-column:span 2;}
  .grid.svc>*:nth-child(n+4){grid-column:span 3;}
}
/* tools page: depth tags inside the stack table */
.tag{display:inline-block;font-weight:700;font-size:9.5px;letter-spacing:1.4px;
  text-transform:uppercase;padding:2px 7px;margin-right:7px;color:#fff;white-space:nowrap;
  vertical-align:1px;}
.tag-now{background:var(--red);}
.tag-prior{background:var(--blue);}
.tag-eval{background:var(--gold);color:var(--navy);}
td p.dep{margin:0 0 9px;}
td p.dep:last-child{margin:0;}
.dep-key{font-size:14px;margin:6px 0 0;}
.dep-key span.k{display:inline-block;margin:0 18px 6px 0;}
/* ---- motion ----
   Each animated block rests in its finished state. The inline script adds .run
   when a [data-anim] block scrolls into view, and the keyframes play only then.
   No script, or reduced motion asked for: nothing moves. */
@media (prefers-reduced-motion:reduce){
  [data-anim],[data-anim] *,[data-anim] *::before,[data-anim] *::after{animation:none!important;}
}
/* index: proof band under the hero (the EGON .stat-band with larger figures) */
.proof{margin:30px 0 6px;}
.proof .stat{padding:18px 14px 16px;}
.proof .stat .v{font-size:36px;}
.proof .stat .l{max-width:210px;margin:6px auto 0;line-height:1.5;}
@media (max-width:700px){.proof{grid-template-columns:1fr 1fr;}}
/* index: knowledge-graph figure on the DIN/DAN card. Rest state is the last
   frame: the tie confirmed and the introduction path drawn. */
.kg{margin:14px 0 0;border-top:1px solid #e3e3e3;padding-top:10px;}
.work-body{flex:1;display:flex;flex-direction:column;}
.work-body .kg{margin-top:auto;}
.kg svg{display:block;width:100%;height:auto;}
.kg figcaption{font-size:12.5px;color:#555;margin-top:2px;}
.kg text{font-family:Arial,Helvetica,sans-serif;}
.kg .kg-st{font-weight:700;font-size:8.5px;letter-spacing:1.1px;fill:var(--blue);}
.kg .kg-lb{font-weight:700;font-size:9.5px;fill:var(--navy);}
.kg .kg-on{fill:var(--red);}
.kg .kg-sug,.kg .kg-yes,.kg .kg-rip,.kg .kg-s1,.kg .kg-s2{opacity:0;}
.kg .kg-yes,.kg .kg-rip{transform-box:fill-box;transform-origin:center;}
.kg.run .kg-s1{animation:kgs1 12s linear infinite;}
.kg.run .kg-s2{animation:kgs2 12s linear infinite;}
.kg.run .kg-s3{animation:kgs3 12s linear infinite;}
.kg.run .kg-sug{animation:kgsug 12s linear infinite;}
.kg.run .kg-yes{animation:kgyes 12s ease-out infinite;}
.kg.run .kg-rip{animation:kgrip 12s ease-out infinite;}
.kg.run .kg-kept{animation:kgkept 12s linear infinite;}
.kg.run .kg-path{animation:kgpath 12s linear infinite;}
.kg.run .kg-n1{animation:kgn1 12s linear infinite;}
.kg.run .kg-n2{animation:kgn2 12s linear infinite;}
.kg.run .kg-n3{animation:kgn3 12s linear infinite;}
@keyframes kgs1{0%,6%{opacity:0}9%,28%{opacity:1}31%,100%{opacity:0}}
@keyframes kgsug{0%,6%{opacity:0}12%,45%{opacity:1}50%,100%{opacity:0}}
@keyframes kgs2{0%,31%{opacity:0}34%,52%{opacity:1}55%,100%{opacity:0}}
@keyframes kgyes{0%,31%{opacity:0;transform:scale(.6)}34%,40%{opacity:1;transform:scale(1)}
  42%{opacity:1;transform:scale(.86)}44%,47%{opacity:1;transform:scale(1)}
  51%,100%{opacity:0;transform:scale(1)}}
@keyframes kgrip{0%,41%{opacity:0;transform:scale(.6)}42%{opacity:.8;transform:scale(1)}
  49%,100%{opacity:0;transform:scale(2.6)}}
@keyframes kgkept{0%,44%{opacity:0}50%,94%{opacity:1}98%,100%{opacity:0}}
@keyframes kgpath{0%,55%{stroke-dashoffset:100;opacity:1}72%,94%{stroke-dashoffset:0;opacity:1}
  98%{stroke-dashoffset:0;opacity:0}100%{stroke-dashoffset:100;opacity:0}}
@keyframes kgs3{0%,55%{opacity:0}58%,94%{opacity:1}98%,100%{opacity:0}}
@keyframes kgn1{0%,55%{fill:#1A2332}57%,94%{fill:#C8202F}98%,100%{fill:#1A2332}}
@keyframes kgn2{0%,62%{fill:#1A2332}64%,94%{fill:#C8202F}98%,100%{fill:#1A2332}}
@keyframes kgn3{0%,70%{fill:#1A2332}72%,94%{fill:#C8202F}98%,100%{fill:#1A2332}}
/* index: the matching figure on the EGON card. Three beats on the same 12-second
   loop: each option is priced, the three are ranked, the choice is the owner's.
   Rest state is the last frame. Row offsets are in SVG units: rows sit 24 apart. */
.eg .eg-s1,.eg .eg-s2{opacity:0;}
.eg .eg-a{transform:translateY(48px);}
.eg .eg-b,.eg .eg-c{transform:translateY(-24px);}
.eg .eg-bar{transform-box:fill-box;transform-origin:left center;}
.eg .eg-rk{font-weight:700;font-size:10px;fill:var(--navy);}
.eg .eg-you{transform-box:fill-box;transform-origin:center;}
.eg.run .eg-s1{animation:egs1 12s linear infinite;}
.eg.run .eg-s2{animation:kgs2 12s linear infinite;}
.eg.run .eg-s3{animation:kgs3 12s linear infinite;}
.eg.run .eg-a .eg-bar{animation:egbar1 12s ease-out infinite;}
.eg.run .eg-b .eg-bar{animation:egbar2 12s ease-out infinite;}
.eg.run .eg-c .eg-bar{animation:egbar3 12s ease-out infinite;}
.eg.run .eg-a{animation:egdown 12s cubic-bezier(.45,0,.25,1) infinite;}
.eg.run .eg-b,.eg.run .eg-c{animation:egup 12s cubic-bezier(.45,0,.25,1) infinite;}
.eg.run .eg-rk{animation:egrk 12s linear infinite;}
.eg.run .eg-br{animation:egbr 12s linear infinite;}
.eg.run .eg-you{animation:egyou 12s ease-out infinite;}
@keyframes egs1{0%,4%{opacity:0}7%,28%{opacity:1}31%,100%{opacity:0}}
@keyframes egbar1{0%,7%{transform:scaleX(0)}17%,94%{transform:scaleX(1)}98%,100%{transform:scaleX(0)}}
@keyframes egbar2{0%,10%{transform:scaleX(0)}20%,94%{transform:scaleX(1)}98%,100%{transform:scaleX(0)}}
@keyframes egbar3{0%,13%{transform:scaleX(0)}23%,94%{transform:scaleX(1)}98%,100%{transform:scaleX(0)}}
@keyframes egdown{0%,34%{transform:translateY(0)}46%,97%{transform:translateY(48px)}
  98%,100%{transform:translateY(0)}}
@keyframes egup{0%,34%{transform:translateY(0)}46%,97%{transform:translateY(-24px)}
  98%,100%{transform:translateY(0)}}
@keyframes egrk{0%,46%{opacity:0}50%,94%{opacity:1}96%,100%{opacity:0}}
@keyframes egbr{0%,57%{stroke-dashoffset:100;opacity:1}64%,94%{stroke-dashoffset:0;opacity:1}
  97%{stroke-dashoffset:0;opacity:0}100%{stroke-dashoffset:100;opacity:0}}
@keyframes egyou{0%,62%{opacity:0;transform:scale(.6)}66%,94%{opacity:1;transform:scale(1)}
  97%,100%{opacity:0;transform:scale(1)}}
/* index: how I govern coding agents. Six gates on a rail. A token walks them,
   is sent back once at gate 2, and ends merged. Rest state: every gate passed.
   The lamp sits on the card's top edge, so the rail runs through lamp centres:
   from the middle of column 1 to the middle of column 6. The token is a
   full-rail-width carrier moved by translateX, so 20% is exactly one gate. */
.gov{position:relative;margin:10px 0 6px;padding-top:44px;overflow:hidden;}
.gov-steps{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;}
.gs{position:relative;border:1px solid #ccc;border-top:3px solid var(--blue);background:#fff;
  padding:24px 12px 14px;}
.gs.g6{border-top-color:var(--gold);}
.gs .n{display:block;font-family:'Oswald',sans-serif;font-size:13px;letter-spacing:2px;
  color:var(--gold);}
.gs .t{display:block;font-weight:700;font-size:12.5px;letter-spacing:1.2px;
  text-transform:uppercase;color:var(--navy);margin:4px 0 6px;}
.gs p{font-size:13px;margin:0;color:#444;}
.lamp{position:absolute;top:-17px;left:50%;margin-left:-14px;width:28px;height:28px;
  border-radius:50%;border:2px solid var(--blue);background:var(--blue);}
.lamp::before,.lamp::after{position:absolute;top:0;left:0;right:0;bottom:0;display:flex;
  align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:14px;
  line-height:1;}
.lamp::after{content:"\\2713";}
.lamp::before{content:"\\00D7";font-size:19px;opacity:0;}
.g6 .lamp{background:var(--gold);border-color:var(--gold);}
.g6 .lamp::after{color:var(--navy);}
.gov-rail{position:absolute;top:43px;left:calc((100% - 60px)/12);right:calc((100% - 60px)/12);
  border-top:2px solid #D5DAE0;}
.gov-tok{position:absolute;left:0;top:-9px;width:100%;height:16px;opacity:0;z-index:2;
  pointer-events:none;}
.gov-tok::before{content:"";position:absolute;left:-8px;top:0;width:16px;height:16px;
  background:var(--navy);border:2px solid #fff;box-shadow:0 1px 4px rgba(26,35,50,.4);}
.gov-say{position:absolute;top:5px;transform:translateX(-50%);font-weight:700;font-size:9.5px;
  letter-spacing:1.4px;text-transform:uppercase;padding:3px 8px;white-space:nowrap;opacity:0;}
.gov-say.back{left:calc((100% - 60px)/4 + 12px);background:var(--red);color:#fff;}
.gov-say.done{left:calc(100% - (100% - 60px)/12);background:var(--gold);color:var(--navy);}
.gov.run .gov-tok{animation:gtx 20s cubic-bezier(.45,0,.25,1) infinite,gto 20s linear infinite;}
.gov.run .gov-tok::before{animation:gtk 20s linear infinite;}
.gov.run .gov-say.back{animation:gb1 20s linear infinite;}
.gov.run .gov-say.done{animation:gb2 20s linear infinite;}
__GOV_KF__
@media (max-width:980px){
  .gov{padding-top:0;overflow:visible;}
  .gov-rail,.gov-say{display:none;}
  .gov-steps{grid-template-columns:repeat(auto-fit,minmax(220px,1fr));}
  .gs{padding:14px 12px 14px 54px;}
  .lamp{top:13px;left:12px;margin-left:0;}
}
""".replace("__OSWALD__", OSWALD).replace("__QUICKSAND__", QUICKSAND).replace("__GOV_KF__", gov_keyframes())

# The only script on the site, and only on pages that carry a [data-anim] block.
# It starts each animation when its block scrolls into view and counts the
# proof-band figures up from zero. The figures are already in the markup, so
# the page reads the same with scripts off, and a timer restores the markup's
# own text if the frame loop stalls, so a tile can never be left mid-count.
MOTION_JS = """(function(){
var els=document.querySelectorAll('[data-anim]');if(!els.length)return;
var each=Array.prototype.forEach;
var still=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function count(n){var to=+n.getAttribute('data-count'),suf=n.getAttribute('data-suffix')||'',
pre=n.getAttribute('data-prefix')||'',fin=n.textContent,t0=0,done=false;
function end(){done=true;n.textContent=fin;}
function f(t){if(done)return;if(!t0)t0=t;var p=Math.min(1,(t-t0)/1400),e=1-Math.pow(1-p,3);
if(p<1){n.textContent=pre+Math.round(to*e).toLocaleString('en-US')+suf;requestAnimationFrame(f);}else end();}
requestAnimationFrame(f);setTimeout(end,2200);}
function go(el){el.classList.add('run');if(!still)each.call(el.querySelectorAll('[data-count]'),count);}
if(!('IntersectionObserver' in window)){each.call(els,go);return;}
var io=new IntersectionObserver(function(es){es.forEach(function(e){
if(e.isIntersecting){go(e.target);io.unobserve(e.target);}});},{threshold:0.2});
each.call(els,function(el){io.observe(el);});
})();"""

# Only the EGON service page is in the public nav. egon.html and
# egon-baltimore.html still build and are reachable by direct link and from
# the service page — send them to prospects rather than advertising them.
NAV = [("index.html", "About"), ("egon-service.html", "EGON"), ("tools.html", "Tools"),
       ("contact.html", "Contact")]

def page(fname, title, desc, body):
    ACT = ' class="active"'
    script = f"<script>{MOTION_JS}</script>\n" if "data-anim" in body else ""
    nav = "".join(
        f'<a href="{h}"{ACT if h == fname else ""}>{t}</a>' for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>{CSS}</style>
</head>
<body>
<div class="bar-red"></div><div class="bar-gold"></div>
<header>
  <a class="lockup" href="index.html">{mark_svg()}
    <span><span class="wm">Ripley</span><br><span class="tag">DECISION&nbsp;ADVANTAGE</span></span>
  </a>
  <nav>{nav}</nav>
</header>
<main>
{body}
</main>
<div class="bar-gold"></div><div class="bar-red"></div>
<footer><div class="finner">
  <div class="fmark">{mark_svg()}<span class="wm">Ripley Decision Advantage</span></div>
  <div class="fstars">&#9733; &#9733; &#9733; &#9733; &#9733;</div>
  <div class="flinks">
    <a href="privacy.html">Privacy Policy</a>
    <a href="terms.html">Terms of Service</a>
    <a href="mailto:miller@ripleydecisionadvantage.net">miller@ripleydecisionadvantage.net</a>
  </div>
  <div class="fnote">&copy; 2026 Ripley Decision Advantage &middot; Silicon Valley, California and Denver, Colorado</div>
</div></footer>
{script}</body>
</html>
"""

# ---- "How EGON works" panel art. Six flat scenes at a common 200x120 box,
# drawn in the site palette plus three illustration tints (sky, water, land).
# Text uses Arial so nothing depends on the embedded display face.
SKY, WATER, LAND, GRAYPAN = "#E8EEF3", "#9FB6C9", "#C6D3C2", "#8A94A0"

def _site_scene(markers=""):
    return (f'<rect width="200" height="120" fill="{SKY}"/>'
            f'<path d="M0 30 Q60 22 112 32 T200 28 L200 60 L0 60 Z" fill="{WATER}"/>'
            f'<rect y="60" width="200" height="60" fill="{LAND}"/>'
            '<rect x="68" y="40" width="58" height="24" fill="#fff" stroke="#1A2332" '
            'stroke-width="1.5"/>'
            '<rect x="74" y="46" width="12" height="11" fill="#E8EEF3"/>'
            '<rect x="90" y="46" width="12" height="11" fill="#E8EEF3"/>'
            '<rect x="106" y="46" width="12" height="11" fill="#E8EEF3"/>'
            '<path d="M6 94 Q100 74 194 90" stroke="#1A2332" stroke-width="2.5" fill="none"/>'
            + markers)

FLOW_ART = {
    # 1 — price the exposure: the asset in its setting, one hazard flagged
    "price": _site_scene(
        '<circle cx="34" cy="50" r="5" fill="#2E6B4F"/>'
        '<rect x="130" y="86" width="10" height="10" fill="#C8202F"/>'),
    # 2 — quantify the loss: earnings curve falling away from the flat baseline
    "loss":
        '<rect width="200" height="120" fill="#F2F4F6"/>'
        '<line x1="28" y1="14" x2="28" y2="98" stroke="#1A2332" stroke-width="1.5"/>'
        '<line x1="28" y1="98" x2="186" y2="98" stroke="#1A2332" stroke-width="1.5"/>'
        '<line x1="28" y1="32" x2="186" y2="32" stroke="#1A2332" stroke-width="1" '
        'stroke-dasharray="4 3"/>'
        '<path d="M28 32 C82 38 132 58 186 84 L186 32 Z" fill="#D6DBE0"/>'
        '<path d="M28 32 C82 38 132 58 186 84" stroke="#1A2332" stroke-width="2.5" fill="none"/>'
        '<circle cx="186" cy="84" r="4" fill="#1A2332"/>'
        '<rect x="92" y="50" width="74" height="19" rx="9.5" fill="#1A2332"/>'
        '<text x="129" y="63.5" font-family="Arial,sans-serif" font-size="10" font-weight="700" '
        'fill="#F5EEE0" text-anchor="middle">EBITDA drag</text>',
    # 3 — test every move: the three option classes, tested on one basis
    "test":
        '<rect width="200" height="120" fill="#F7F8F9"/>'
        f'<rect x="16" y="12" width="168" height="28" fill="{GRAYPAN}"/>'
        '<text x="100" y="30.5" font-family="Arial,sans-serif" font-size="11" font-weight="700" '
        'letter-spacing="1.5" fill="#fff" text-anchor="middle">GRAY</text>'
        '<rect x="16" y="46" width="168" height="28" fill="#E6EFE8" stroke="#2E6B4F"/>'
        '<text x="100" y="64.5" font-family="Arial,sans-serif" font-size="11" font-weight="700" '
        'letter-spacing="1.5" fill="#2E6B4F" text-anchor="middle">NATURE-BASED</text>'
        '<rect x="16" y="80" width="168" height="28" fill="#FBF1DC" stroke="#E8A82A"/>'
        '<text x="100" y="98.5" font-family="Arial,sans-serif" font-size="11" font-weight="700" '
        'letter-spacing="1.5" fill="#9A6E12" text-anchor="middle">HYBRID</text>',
    # 4 — ROI is the referee: the return tips the beam, gray is not automatic
    "roi":
        '<rect width="200" height="120" fill="#F7F8F9"/>'
        '<polygon points="100,42 90,100 110,100" fill="#1A2332"/>'
        '<line x1="26" y1="64" x2="174" y2="34" stroke="#1A2332" stroke-width="3"/>'
        '<circle cx="100" cy="49" r="4.5" fill="#1A2332"/>'
        f'<rect x="26" y="66" width="38" height="24" fill="{GRAYPAN}"/>'
        '<text x="45" y="101" font-family="Arial,sans-serif" font-size="9.5" fill="#1A2332" '
        'text-anchor="middle">Gray</text>'
        '<rect x="136" y="10" width="38" height="24" fill="#4A6B8A"/>'
        '<text x="155" y="46" font-family="Arial,sans-serif" font-size="9.5" font-weight="700" '
        'fill="#2E6B4F" text-anchor="middle">NbS &#8212; higher ROI</text>',
    # 5 — you pick: a portfolio across the site, not one project
    "pick": _site_scene(
        '<circle cx="30" cy="52" r="5" fill="#2E6B4F"/>'
        '<circle cx="150" cy="34" r="5" fill="#2E6B4F"/>'
        '<circle cx="60" cy="104" r="5" fill="#2E6B4F"/>'
        '<circle cx="140" cy="70" r="5" fill="#E8A82A"/>'
        '<rect x="128" y="86" width="10" height="10" fill="#C8202F"/>'
        '<text x="30" y="68" font-family="Arial,sans-serif" font-size="7.5" fill="#1A2332" '
        'text-anchor="middle">shoreline</text>'
        '<text x="150" y="24" font-family="Arial,sans-serif" font-size="7.5" fill="#1A2332" '
        'text-anchor="middle">marsh cell</text>'
        '<text x="60" y="116" font-family="Arial,sans-serif" font-size="7.5" fill="#1A2332" '
        'text-anchor="middle">ridge &amp; berm</text>'),
    # 6 — the result: one outcome that carries two others with it
    "result":
        '<rect width="200" height="120" fill="#F7F8F9"/>'
        '<rect x="82" y="10" width="36" height="26" fill="#1A2332"/>'
        '<rect x="88" y="16" width="7" height="7" fill="#F5EEE0"/>'
        '<rect x="99" y="16" width="7" height="7" fill="#F5EEE0"/>'
        '<rect x="88" y="27" width="7" height="6" fill="#F5EEE0"/>'
        '<rect x="99" y="27" width="7" height="6" fill="#F5EEE0"/>'
        '<text x="100" y="48" font-family="Arial,sans-serif" font-size="9" font-weight="700" '
        'fill="#1A2332" text-anchor="middle">Longer-lasting infrastructure</text>'
        '<polygon points="94,54 106,54 100,63" fill="#E8A82A"/>'
        '<rect x="26" y="70" width="56" height="34" fill="#fff" stroke="#c9ced4"/>'
        '<text x="54" y="86" font-family="Arial,sans-serif" font-size="8.5" font-weight="700" '
        'fill="#1A2332" text-anchor="middle">Better defense</text>'
        '<text x="54" y="96" font-family="Arial,sans-serif" font-size="8.5" font-weight="700" '
        'fill="#1A2332" text-anchor="middle">readiness</text>'
        '<text x="100" y="91" font-family="Arial,sans-serif" font-size="15" font-weight="700" '
        'fill="#E8A82A" text-anchor="middle">+</text>'
        '<rect x="118" y="70" width="56" height="34" fill="#fff" stroke="#c9ced4"/>'
        '<text x="146" y="86" font-family="Arial,sans-serif" font-size="8.5" font-weight="700" '
        'fill="#1A2332" text-anchor="middle">Local economic</text>'
        '<text x="146" y="96" font-family="Arial,sans-serif" font-size="8.5" font-weight="700" '
        'fill="#1A2332" text-anchor="middle">benefit</text>',
}

def art(name):
    return (f'<svg class="step-art" viewBox="0 0 200 120" role="img" aria-hidden="true" '
            f'xmlns="http://www.w3.org/2000/svg">{FLOW_ART[name]}</svg>')

EMAIL = "miller@ripleydecisionadvantage.net"

# ---- Section icons. Same treatment as the mountain mark: 64x64 box, geometric
# fills, navy swapped for currentColor so each icon inherits colour from context
# (navy at rest, red on card hover). Cream detail stays literal.
ICONS = {
    "graph":
        '<g stroke="currentColor" stroke-width="3" fill="none">'
        '<line x1="12" y1="14" x2="32" y2="34"/><line x1="50" y1="12" x2="32" y2="34"/>'
        '<line x1="32" y1="34" x2="12" y2="52"/><line x1="32" y1="34" x2="52" y2="50"/>'
        '<line x1="12" y1="52" x2="52" y2="50"/></g>'
        '<circle cx="12" cy="14" r="7" fill="currentColor"/>'
        '<circle cx="50" cy="12" r="6" fill="currentColor"/>'
        '<circle cx="32" cy="34" r="8" fill="currentColor"/>'
        '<circle cx="12" cy="52" r="6" fill="currentColor"/>'
        '<circle cx="52" cy="50" r="7" fill="currentColor"/>',
    "summit":
        '<polygon points="0,58 30,16 50,58" fill="currentColor"/>'
        '<rect x="29" y="4" width="2.4" height="23" fill="currentColor"/>'
        '<polygon points="31.4,4 46,9 31.4,14" fill="currentColor"/>',
    "shield":
        '<path fill="currentColor" fill-rule="evenodd" '
        'd="M 32 4 L 56 12 L 54 36 Q 52 52 32 60 Q 12 52 10 36 L 8 12 Z"/>',
    "podium":
        '<rect x="7" y="32" width="15" height="26" fill="currentColor"/>'
        '<rect x="24.5" y="18" width="15" height="40" fill="currentColor"/>'
        '<rect x="42" y="40" width="15" height="18" fill="currentColor"/>'
        '<rect x="5" y="58" width="54" height="3" fill="currentColor"/>'
        '<rect x="26.5" y="30" width="11" height="1.6" fill="#F5EEE0"/>'
        '<rect x="26.5" y="34" width="11" height="1.6" fill="#F5EEE0"/>'
        '<rect x="26.5" y="38" width="11" height="1.6" fill="#F5EEE0"/>',
    "compass":
        '<polygon points="32,5 37.5,26.5 59,32 37.5,37.5 32,59 26.5,37.5 5,32 26.5,26.5" '
        'fill="currentColor"/>'
        '<circle cx="32" cy="32" r="5" fill="#F5EEE0"/>'
        '<circle cx="32" cy="32" r="2" fill="currentColor"/>',
    "industrial":
        '<rect x="10" y="6" width="9" height="52" fill="currentColor"/>'
        '<rect x="5" y="58" width="50" height="4" fill="currentColor"/>'
        '<rect x="10" y="6" width="47" height="4.5" fill="currentColor"/>'
        '<polygon points="19,10.5 31,10.5 19,20" fill="currentColor"/>'
        '<rect x="50" y="10.5" width="2.6" height="15" fill="currentColor"/>'
        '<rect x="45" y="25" width="11" height="7" fill="currentColor"/>',
    "people":
        '<circle cx="21" cy="35" r="13" fill="currentColor"/>'
        '<circle cx="42" cy="38" r="13" fill="currentColor"/>'
        '<ellipse cx="42" cy="30" rx="15" ry="2.5" fill="currentColor"/>'
        '<rect x="41.2" y="19.5" width="1.6" height="10" fill="#F5EEE0"/>'
        '<rect x="29" y="29.9" width="26" height="1.1" fill="#F5EEE0"/>',
    "briefcase":
        '<rect x="11" y="24" width="42" height="30" fill="currentColor"/>'
        '<rect x="26" y="16" width="12" height="6" fill="currentColor"/>'
        '<rect x="28.5" y="17.4" width="7" height="3" fill="#F5EEE0"/>'
        '<rect x="11" y="32" width="42" height="2.4" fill="#F5EEE0"/>'
        '<rect x="28.5" y="35" width="7" height="5" fill="#F5EEE0"/>',
    # the red lens detail would vanish inside a red heading, so it maps to cream
    "glasses":
        '<circle cx="23" cy="33" r="9" fill="currentColor"/>'
        '<circle cx="23" cy="33" r="5.5" fill="#F5EEE0"/>'
        '<circle cx="41" cy="33" r="9" fill="currentColor"/>'
        '<circle cx="41" cy="33" r="5.5" fill="#F5EEE0"/>'
        '<rect x="30" y="31.4" width="4" height="2.2" fill="currentColor"/>'
        '<polygon points="14,30.5 9,27 7.5,29 12.5,32.5" fill="currentColor"/>'
        '<polygon points="50,30.5 55,27 56.5,29 51.5,32.5" fill="currentColor"/>',
    "link":
        '<g transform="rotate(40 32 32)">'
        '<ellipse cx="32" cy="23" rx="10.5" ry="15" fill="currentColor"/>'
        '<ellipse cx="32" cy="23" rx="5.5" ry="10" fill="#F5EEE0"/>'
        '<ellipse cx="32" cy="41" rx="10.5" ry="15" fill="currentColor"/>'
        '<ellipse cx="32" cy="41" rx="5.5" ry="10" fill="#F5EEE0"/></g>',
    # --- hazard glyphs. drought/quake/flood come from the EGON icon set;
    # storm, heat and wildfire are drawn to match (same 64 box, flat fills).
    "drought":
        '<path fill-rule="evenodd" fill="currentColor" d="M32 6 C32 6 50 27 50 40 '
        'a18 18 0 0 1 -36 0 C14 27 32 6 32 6 Z M30 19 L33 19 L31 45 L28 45 Z '
        'M20 33 H44 V35.4 H20 Z"/>',
    "quake":
        '<path fill-rule="evenodd" fill="currentColor" d="M6 32 h17 l3 -6 l4 8 l3 -5 l4 7 h21 '
        'v20 a2 2 0 0 1 -2 2 h-50 a2 2 0 0 1 -2 -2 z M30 38 L33 38 L31 58 L27 58 Z"/>',
    "flood":
        '<g fill="currentColor" fill-rule="evenodd">'
        '<path d="M 2 20 Q 12 10 22 20 T 42 20 T 62 20 L 62 26 Q 52 16 42 26 T 22 26 T 2 26 Z"/>'
        '<path d="M 2 34 Q 12 24 22 34 T 42 34 T 62 34 L 62 40 Q 52 30 42 40 T 22 40 T 2 40 Z"/>'
        '<path d="M 2 48 Q 12 38 22 48 T 42 48 T 62 48 L 62 54 Q 52 44 42 54 T 22 54 T 2 54 Z"/>'
        '</g>',
    "storm":
        '<path fill="currentColor" d="M18 38 a11 11 0 0 1 3 -21 a14 14 0 0 1 26 4 '
        'a9 9 0 0 1 -1 17 Z"/>'
        '<polygon fill="currentColor" points="34,36 22,56 30,56 26,62 43,42 34,42 38,36"/>',
    "heat":
        '<circle cx="32" cy="32" r="11" fill="currentColor"/>'
        '<g fill="currentColor">'
        '<rect x="30" y="3" width="4" height="10"/><rect x="30" y="51" width="4" height="10"/>'
        '<rect x="3" y="30" width="10" height="4"/><rect x="51" y="30" width="10" height="4"/>'
        '<g transform="rotate(45 32 32)">'
        '<rect x="30" y="3" width="4" height="10"/><rect x="30" y="51" width="4" height="10"/>'
        '<rect x="3" y="30" width="10" height="4"/><rect x="51" y="30" width="10" height="4"/>'
        '</g></g>',
    "wildfire":
        '<polygon fill="currentColor" points="32,3 38,17 35,16 41,27 45,23 47,34 44,45 36,55 '
        '28,59 20,51 18,38 23,28 26,33 26,19 30,25"/>',
}

def icon(name, cls="icon"):
    return (f'<svg class="{cls}" viewBox="0 0 64 64" aria-hidden="true" '
            f'xmlns="http://www.w3.org/2000/svg">{ICONS[name]}</svg>')

def mailto(subject, body):
    # quote (not quote_plus): a "+" would render literally in the mail body
    query = urllib.parse.urlencode({"subject": subject, "body": body},
                                   quote_via=urllib.parse.quote)
    return html.escape(f"mailto:{EMAIL}?{query}", quote=True)

# Card 04 and the EGON service page share one enquiry, so every lead from
# that service line arrives under the same subject.
TES_TITLE = "EGON: pilot to product"
TES_ASK = ("I am writing to inquire about an EGON pilot for infrastructure risk, "
           "please contact me to start this discussion")

# Each card is a mailto link with the enquiry pre-written, so the visitor's
# first email arrives already scoped to the service they clicked. Cards are
# numbered by their position in this list, so reorder freely. A card with a
# fifth element, `more`, is a box carrying two links instead: the same
# pre-written email, and "Find out more" pointing at that page.
SERVICES = [
    ("compass", "Forward deployed engineering: pre- and post-sales",
     "An engineer inside your customer's team for a defined period. Pre-sale, the proof of "
     "concept that closes. Post-sale, your AI product working in their environment, enterprise "
     "or government.",
     "I am writing to inquire about your forward deployed engineering services, "
     "please contact me to start this discussion"),
    ("industrial", TES_TITLE,
     "Infrastructure hazard exposure, priced site by site. A pilot on one of your assets, "
     "designed with you, then a hosted product whose scenarios export into the models you already run. I run it.",
     TES_ASK, "egon-service.html"),
    ("summit", "Zero-to-one product engineering",
     "Bespoke AI/ML systems from first requirement to production. Architecture, build, launch.",
     "I am writing to inquire about your zero-to-one product engineering services, "
     "please contact me to start this discussion"),
    ("shield", "MLOps & governance",
     "Deployment pipelines, model risk management, and audit-ready frameworks that survive "
     "regulatory review.",
     "I am writing to inquire about your MLOps and governance services, "
     "please contact me to start this discussion"),
    ("graph", "Knowledge graphs for regulated data",
     "Your people, firms and records as typed ties, each with its source. A person confirms "
     "what goes in. Built in the database you already run, or in Neo4j when the graph needs it.",
     "I am writing to inquire about your knowledge graph services, "
     "please contact me to start this discussion"),
]

def service_cards():
    cards = []
    for n, (ico, title, blurb, ask, *more) in enumerate(SERVICES, 1):
        kick = f"{n:02d}"
        href = mailto(title, ask)
        body = (f'<span class="kick">{kick}</span>'
                f'{icon(ico, "card-icon")}'
                f'<h3>{html.escape(title)}</h3>'
                f'<p>{html.escape(blurb)}</p>')
        if more:
            cards.append(
                f'  <div class="card">{body}'
                f'<a class="mailcue" href="{href}">Click to email &rarr;</a>'
                f'<a class="mailcue" href="{more[0]}">Find out more &rarr;</a></div>')
        else:
            cards.append(
                f'  <a class="card" href="{href}">{body}'
                f'<span class="mailcue">Click to email &rarr;</span></a>')
    return "\n".join(cards)

SERVICE_CARDS = service_cards()

# Stack rows for the index. A (text, True) entry is the row's anchor item and
# renders in red; plain strings render navy.
STACK = [
    ("Languages", ["Python", "Java", "TypeScript", "JavaScript", "React", "Node.js", "FastAPI",
                   "Pydantic", "SQLAlchemy"]),
    ("Data", [("PostgreSQL \u00b7 production core", True), "Array columns", "Recursive CTEs",
              "Knowledge graphs", "Neo4j / Cypher", "Elasticsearch kNN", "BigQuery", "Snowflake", "Databricks / Spark",
              "dbt", "Airflow"]),
    ("Agentic", [("Google ADK", True), "A2A protocol", "MCP", "LangChain routing",
                 "SuperAGI autonomy", "Graph-grounded output verification", "Bounded agent loops",
                 "Human-in-the-loop"]),
    ("Infrastructure", [("GCP \u00b7 Cloud Run \u00b7 Cloud SQL \u00b7 Secret Manager", True), "AWS",
                        "Multi-cloud via Shadeform", "Docker", "Kubernetes", "WebSockets",
                        "Cloudflare", "Google OAuth 2.0", "Fernet", "Circuit breakers",
                        "Exponential backoff"]),
    ("Evaluation and governance", [("NIST AI RMF \u00b7 SR 11-7", True), "promptfoo", "Arize",
                                   "Weights & Biases", "OpenTelemetry", "PII governance", "RBAC",
                                   "Confidential computing (TEEs)"]),
]

def stack_band():
    rows = []
    for label, items in STACK:
        chips = "".join(
            f'<span class="hl">{html.escape(t[0])}</span>' if isinstance(t, tuple) and t[1]
            else f'<span>{html.escape(t[0] if isinstance(t, tuple) else t)}</span>'
            for t in items)
        rows.append(f'  <div class="srow"><div class="sk">{html.escape(label)}</div>'
                    f'<div class="sv">{chips}</div></div>')
    return "\n".join(rows)

STACK_BAND = stack_band()

# ---- Index: proof band under the hero. Results of the work, not activity counts
# (owner, 2026-12-25). Each tile restates a claim in the Track record list just
# below it; keep the two in step. Sources are in TERMS.md section 12.
# (prefix, number, suffix, label): data-count / data-prefix / data-suffix drive
# the count-up in MOTION_JS.
PROOF = [
    ("", 15, "%+", "better IRR accuracy in regulated capital-markets work"),
    ("$", 300, "M", "Nielsen business whose stalled platform build I restarted"),
    ("$", 40, "B", "HP partner program: I designed its first API data exchange"),
    ("", 4, "", "countries where infrastructure investors piloted my systems"),
]
PROOF_BAND = '<div class="stat-band proof" data-anim>\n' + "\n".join(
    f'  <div class="stat"><div class="v" data-count="{n}" data-prefix="{pre}" '
    f'data-suffix="{suf}">{pre}{n:,}{suf}</div>'
    f'<div class="l">{html.escape(label)}</div></div>'
    for pre, n, suf, label in PROOF) + "\n</div>"

# ---- Index: the governance strip. Six gates; the timeline is GOV_GATES.
GOV_STEPS = [
    ("Plan", "No code without a written plan. Every commit cites it."),
    ("Outside review", "Models from other AI families judge each risky plan. Every finding "
     "gets an answer."),
    ("Build", "The agent writes the code under its own name. Its work is always labelled."),
    ("Attack drill", "A red team tries to break the change before release."),
    ("Independent check", "A checker I run re-verifies the work. The builder cannot approve "
     "itself."),
    ("I merge", "A person signs. Nothing ships on the agent\u2019s word."),
]
GOV_STRIP = (
    '<div class="gov" data-anim>\n'
    '  <div class="gov-rail" aria-hidden="true"><span class="gov-tok"></span></div>\n'
    '  <span class="gov-say back" aria-hidden="true">Sent back</span>'
    '<span class="gov-say done" aria-hidden="true">Merged</span>\n'
    '  <div class="gov-steps">\n' + "\n".join(
        f'    <div class="gs g{n}"><span class="lamp" aria-hidden="true"></span>'
        f'<span class="n">{n:02d}</span><span class="t">{html.escape(t)}</span>'
        f'<p>{html.escape(d)}</p></div>'
        for n, (t, d) in enumerate(GOV_STEPS, 1)) + '\n  </div>\n</div>')

# ---- Index: the figure on the EGON card, so the two Current-work cards end
# level. The three options are the ones named in the card's opening paragraph.
# Bar lengths are schematic and the caption says so; no figure is stated.
# Rows: (class, label, bar width, final rank), listed in their starting order.
EG_ROWS = [("eg-a", "Add backup power", 62, 3), ("eg-b", "Raise the substations", 140, 1),
           ("eg-c", "Restore the marsh", 104, 2)]
EG_FIGURE = (
    '<figure class="kg eg" data-anim>\n'
    '<svg viewBox="0 0 360 104" role="img" aria-label="Three options for one site. Each is '
    'priced, then the three are ranked on one basis. A bracket marks all three as the '
    'owner&rsquo;s choice.">\n'
    '  <text class="kg-st eg-s1" x="6" y="12">1 &#183; EACH OPTION IS PRICED</text>\n'
    '  <text class="kg-st eg-s2" x="6" y="12">2 &#183; RANKED ON ONE BASIS</text>\n'
    '  <text class="kg-st eg-s3" x="6" y="12">3 &#183; YOU DECIDE</text>\n' + "".join(
        f'  <g class="{cls}"><text class="kg-lb" x="6" y="{40 + 24 * i}">{label}</text>'
        f'<rect class="eg-bar" x="124" y="{30 + 24 * i}" width="{w}" height="14" fill="#4A6B8A"/>'
        f'<text class="eg-rk" x="{124 + w + 8}" y="{41 + 24 * i}">{rank}</text></g>\n'
        for i, (cls, label, w, rank) in enumerate(EG_ROWS)) +
    '  <path class="eg-br" d="M288 26 h6 v70 h-6" fill="none" stroke="#C8202F" stroke-width="2" '
    'pathLength="100" stroke-dasharray="100" stroke-dashoffset="0"/>\n'
    '  <g class="eg-you"><rect x="300" y="52" width="56" height="18" rx="9" fill="#C8202F"/>'
    '<text x="328" y="64.5" text-anchor="middle" font-size="8.5" font-weight="700" fill="#fff">'
    'You decide</text></g>\n'
    '</svg>\n'
    '<figcaption>Illustrative. Options priced on one basis and ranked by return. You '
    'choose.</figcaption>\n'
    '</figure>')

# ---- Index: the knowledge-graph figure on the DIN/DAN card. Three beats on a
# 12-second loop: a tie is suggested, a person says yes, the introduction path
# opens. The investor has no tie until the yes, so no path exists before it.
KG_FIGURE = """<figure class="kg" data-anim>
<svg viewBox="0 0 360 126" role="img" aria-label="A small network of people. A suggested tie appears as a dashed line. A person taps Yes and it becomes a confirmed tie. An introduction path then runs from you, through one contact, to an investor.">
  <text class="kg-st kg-s1" x="6" y="12">1 &#183; A TIE IS SUGGESTED</text>
  <text class="kg-st kg-s2" x="6" y="12">2 &#183; A PERSON SAYS YES</text>
  <text class="kg-st kg-s3" x="6" y="12">3 &#183; THE INTRODUCTION PATH OPENS</text>
  <g stroke="#9AA9B8" stroke-width="1.5">
    <line x1="40" y1="68" x2="142" y2="34"/><line x1="40" y1="68" x2="170" y2="68"/>
    <line x1="40" y1="68" x2="142" y2="104"/><line x1="142" y1="34" x2="222" y2="25"/>
    <line x1="142" y1="104" x2="236" y2="108"/><line x1="142" y1="34" x2="170" y2="68"/>
  </g>
  <line class="kg-sug" x1="170" y1="68" x2="320" y2="68" stroke="#E8A82A" stroke-width="2.5" stroke-dasharray="6 5"/>
  <line class="kg-kept" x1="170" y1="68" x2="320" y2="68" stroke="#9AA9B8" stroke-width="1.5"/>
  <polyline class="kg-path" points="40,68 170,68 320,68" fill="none" stroke="#C8202F" stroke-width="3" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0"/>
  <g fill="#1A2332">
    <circle cx="142" cy="34" r="5.5"/><circle cx="142" cy="104" r="5.5"/>
    <circle cx="222" cy="25" r="5.5"/><circle cx="236" cy="108" r="5.5"/>
    <circle class="kg-on kg-n1" cx="40" cy="68" r="7"/>
    <circle class="kg-on kg-n2" cx="170" cy="68" r="6.5"/>
    <circle class="kg-on kg-n3" cx="320" cy="68" r="7"/>
  </g>
  <circle class="kg-rip" cx="245" cy="48" r="11" fill="none" stroke="#C8202F" stroke-width="1.5"/>
  <g class="kg-yes"><rect x="225" y="39" width="40" height="18" rx="9" fill="#C8202F"/><text x="245" y="51.5" text-anchor="middle" font-size="10" font-weight="700" fill="#fff">Yes</text></g>
  <text class="kg-lb" x="40" y="90" text-anchor="middle">You</text>
  <text class="kg-lb" x="320" y="90" text-anchor="middle">Investor</text>
</svg>
<figcaption>A suggested tie waits for a person&rsquo;s yes. Introductions run only along
confirmed ties.</figcaption>
</figure>"""

PAGES = {}

# The CV is a committed binary in site/, like the favicon PNGs. The build does
# not touch it; replace the file to update the download. `download=` sets the
# filename the visitor's browser saves it under.
CV_FILE = "leigh-anne-miller-cv.pdf"
CV_NAME = "Leigh Anne Miller CV.pdf"
# The three-page FDE infographic, also a committed binary. The index thumbnails
# open it at the matching page; no download= so the browser shows it inline.
FDE_FILE = "leigh-anne-miller-fde.pdf"

# ---------------------------------------------------------------- index
PAGES["index.html"] = ("Ripley Decision Advantage — AI/ML Consulting, Silicon Valley",
  "Building AI that helps people decide, and never decides for them. Specialists in high-stakes, "
  "low-trust regulated industries. Forward deployed, shipped to production, for enterprise and "
  "government.",
  f"""
<div class="hero">
  {mark_svg()}
  <div class="wm">Ripley</div>
  <div class="tag">Decision Advantage</div>
  <div class="rule"></div>
  <h1>Building AI that helps people decide, and never decides for them.</h1>
  <p class="why">A lot of AI is being built to make choices for people: approve the new account, flag
  the patient, pick the navigational heading. I build the other kind. My systems do the homework.
  They pull the data, run the scenarios, and show what each option costs. Then a person makes the
  call, and can see exactly why the machine showed them what it did.</p>
  <p class="gps">GPS shows three routes, the traffic and the arrival times. You&rsquo;re still
  driving. I build like that. What I don&rsquo;t build: a self-driving car.</p>
  <p class="sub">Specialists in high-stakes, low-trust regulated industries.<br>
  Forward deployed. Shipped to production.</p>
  <p class="doctype">Full-service &middot; Enterprise and government</p>
  <div class="stars">&#9733; &#9733; &#9733; &#9733; &#9733;</div>
</div>

{PROOF_BAND}

<div class="two-col">
  <div>
    <h2>{icon("industrial")}The firm</h2>
<p>Ripley Decision Advantage is a full-service AI/ML engineering consulting firm for businesses
and public-sector organizations.</p>
<ul>
  <li>Forward deployed engineering with your customers, pre- and post-sale.</li>
  <li>Analysis run as a service, so you buy the outcome, not the software.</li>
  <li>Production AI systems, built and kept audit-ready.</li>
</ul>
<p>The result is measured in your numbers: lower engineering costs, stronger product-market fit,
and growing revenue &mdash; not just a beautiful product.</p>
  </div>
  <div>
    <h2>{icon("compass")}Track record</h2>
<ul>
  <li>Improved IRR accuracy by <span class="num">15%+</span> in regulated capital-markets work.</li>
  <li>Production AI systems in continuous service since <span class="num">2023</span>.</li>
  <li>Built and piloted multi-agent systems for decision support, for infrastructure investors
  across <span class="num">four</span> countries &mdash; ports, data centers, and district
  assets.</li>
  <li>Designed HP&rsquo;s first API-based data exchange and governance capability, for a
  <span class="num">$40B</span> channel-partner program.</li>
  <li>Restarted the world&rsquo;s largest metadata platform build &mdash; stalled in the
  <span class="num">$300M</span> Gracenote business at Nielsen.</li>
</ul>
  </div>
</div>

<h2>{icon("summit")}Current work</h2>

<div class="work-grid">

  <div class="work-card">
    <div class="work-thumb">{EGON_WORDMARK}</div>
    <div class="work-body">
      <h3>Extreme-weather risk for defense-adjacent assets</h3>
      <p class="meta">Ripley Decision Advantage &middot; Palo Alto, CA &middot; New as of
      July 2026 &middot; Founder &amp; architect</p>
      <p>Say you run a port. A Katrina-sized storm could shut it down for weeks. Before you build
      anything, my system shows what that would cost you and what would protect you: restoring the
      marsh offshore, adding backup power, or raising the substations above the flood line. It
      prices each option, shows how others have paid for it, and shows who else in town gains if
      it works. Then you decide, because you answer for it.</p>
      <p>A multi-agent decision-support system that prices extreme-weather risk for the assets
      defense depends on &mdash; shipyards, ports, mineral
      processing, and the energy that powers the perimeter.</p>
      <ul>
        <li><span class="num">20+</span> data loaders fusing NOAA, OpenFEMA and ERDDAP ground truth
        with an economic ledger and <span class="num">45</span> nature-based solutions with published
        citations, under a version-controlled refresh registry: cadence, checksum and mutation watch
        per dataset.</li>
        <li>Orchestrated on Google&rsquo;s ADK over the Agent-to-Agent protocol, with custom
        validation and resilience layers.</li>
        <li>Isolated. It never plugs into a financial core &mdash; it exports
        verifiable data a human carries into their own models.</li>
      </ul>
      <p><a href="egon.html">Read the EGON one-pager</a> &middot;
      <a href="egon-service.html">EGON: pilot to product</a> &mdash; deeper technical detail on
      request.</p>
{EG_FIGURE}
    </div>
  </div>

  <div class="work-card">
    <div class="work-thumb two">{DIN_WORDMARK}<span class="sep"></span>{DAN_WORDMARK}</div>
    <div class="work-body">
      <h3>AI tools for patriotic capital</h3>
      <p class="meta">Palo Alto, CA &middot; May 2026&ndash;present &middot; AI Solution
      Architect &middot; <a href="https://www.defenseinvestornetwork.net">www.defenseinvestornetwork.net</a>
      (member access only)</p>
      <p>Defense Investor Network (DIN) and Defense Angel Network (DAN): a production, voice-first
      investor-relations CRM for a dual-use defense investor team &mdash; maritime industrial base,
      critical-mineral sovereignty, energy resilience. Architected and shipped solo; live on web
      and iPhone with the team using it daily.</p>
      <ul>
        <li>A warm-introduction engine scores relationship paths deterministically and auditably,
        behind hard safety gates. No model decides who can see what or which route is best.</li>
        <li>PII governance mapped to NIST AI RMF and SR&nbsp;11-7: three-tier privacy enforced at
        the query layer, owner-scoped writes, a hashed-payload audit trail, and Fernet encryption
        of stored credentials.</li>
        <li>A knowledge graph, live on Neo4j: people joined by typed ties, each showing who
        recorded it and how. A person confirms every suggested tie.</li>
        <li>Built with an AI coding agent under enforced governance: every commit cites its plan,
        the builder cannot approve its own work, and an independent owner-run checker re-verifies
        each change.</li>
      </ul>
{KG_FIGURE}
    </div>
  </div>

</div>

<h2>{icon("shield")}How I govern coding agents</h2>
<p>A coding agent writes my code. It cannot approve its own work. Every change passes six gates,
and any gate can send it back.</p>
{GOV_STRIP}
<p class="srcnote">Watch gate 2: the reviewers send the change back once before it passes.</p>

<h2>{icon("people")}The principal<a class="more" href="bio.html">more</a></h2>
<p>I&rsquo;m Leigh Anne Miller, founder and principal, and a forward deployed engineer: I embed
with the customer, find the real problem, and ship the AI system to production myself. Three pages
on how I work &mdash; click any to open it.</p>
<div class="fde-grid">
  <a class="fde" href="{FDE_FILE}#page=1"><img src="data:image/webp;base64,{FDE_THUMBS[0]}" alt="Page 1 of the forward deployed engineer infographic: The FDE loop, two cases, and two systems: one live, one in pilots" width="680" height="880"><span class="fde-cap"><span class="fde-n">01</span><span class="fde-t">The FDE loop, two cases, and two systems: one live, one in pilots</span><span class="fde-cue">Open the page &rarr;</span></span></a>
  <a class="fde" href="{FDE_FILE}#page=2"><img src="data:image/webp;base64,{FDE_THUMBS[1]}" alt="Page 2 of the forward deployed engineer infographic: Stack, how she builds, production patterns, governing coding agents, field record" width="680" height="880"><span class="fde-cap"><span class="fde-n">02</span><span class="fde-t">Stack, how she builds, production patterns, governing coding agents, field record</span><span class="fde-cue">Open the page &rarr;</span></span></a>
  <a class="fde" href="{FDE_FILE}#page=3"><img src="data:image/webp;base64,{FDE_THUMBS[2]}" alt="Page 3 of the forward deployed engineer infographic: FAQ: how she handles the hard parts" width="680" height="880"><span class="fde-cap"><span class="fde-n">03</span><span class="fde-t">FAQ: how she handles the hard parts</span><span class="fde-cue">Open the page &rarr;</span></span></a>
</div>

<h2>{icon("link")}Stack</h2>
<div class="stack">
{STACK_BAND}
</div>

<div class="quote">
  <div class="q">&ldquo;Considered near-impossible to do &mdash; but she did them with
  ease.&rdquo;</div>
  <div class="attr">&mdash; Peter Dunker, VP Technology, Cloud Enablement &amp; Infrastructure,
  Gracenote / Nielsen</div>
</div>

<div class="quote">
  <div class="q">&ldquo;She has an unmatched ability to lead by influence and gets
  results.&rdquo;</div>
  <div class="attr">&mdash; Filiz Bahmanpour, VP (Product), Gracenote / Nielsen</div>
</div>

<h2>{icon("briefcase")}Services</h2>
<p>Click any service to open an email, already written.</p>
<div class="grid svc">
{SERVICE_CARDS}
</div>

<p style="text-align:center">
  <a class="cta" href="mailto:{EMAIL}">Something else &mdash; email me</a><br>
  <a href="mailto:{EMAIL}">{EMAIL}</a>
</p>

""")

# ---------------------------------------------------------------- egon
# ---------------------------------------------------------------- shared EGON graphics
# Used by egon.html and egon-service.html. One source, two pages.
EXPOSED_GROUND = f"""<h2>{icon("industrial")}The economy runs on exposed ground</h2>
<p>Highways, ports, waterways, levees and dams &mdash; the arteries that move freight and project
force &mdash; concentrate on coasts, rivers and water-stressed basins.</p>

<div class="ac-row">
  <div class="ac">Highways</div>
  <div class="ac">Ports</div>
  <div class="ac">Waterways</div>
  <div class="ac">Levees</div>
  <div class="ac">Dams</div>
</div>

<p>There, six stressors now mature inside the asset&rsquo;s service life, not after it.</p>

<div class="hz-row">
  <div class="hz">{icon("storm")}<span>Storm</span></div>
  <div class="hz">{icon("flood")}<span>Flooding</span></div>
  <div class="hz">{icon("heat")}<span>Heat</span></div>
  <div class="hz">{icon("wildfire")}<span>Wildfire</span></div>
  <div class="hz">{icon("quake")}<span>Earthquake</span></div>
  <div class="hz">{icon("drought")}<span>Drought</span></div>
</div>

<div class="tn-grid">
  <div class="tn">
    <div class="k">THEN</div>
    <div class="cap">Built for a past where these stressors were rare</div>
    <div class="tn-track">
      <div class="tn-life" style="left:0;width:58%">Service life</div>
      <div class="tn-loss" style="left:64%;width:36%">Loss window</div>
    </div>
    <p>The asset was built, used and replaced before its design basis was exceeded.</p>
  </div>
  <div class="tn">
    <div class="k">NOW</div>
    <div class="cap">The asset breaks on your watch, before end of service life</div>
    <div class="tn-track">
      <div class="tn-life" style="left:0;width:78%">Service life</div>
      <div class="tn-loss" style="left:46%;width:54%">Loss window</div>
    </div>
    <p>The expected loss window has moved inside the expected service-life window.</p>
  </div>
</div>"""

HOW_IT_WORKS = f"""<h2>{icon("compass")}How EGON works</h2>
<div class="flow">
  <div class="step"><span class="n">01</span><div class="t">Price the exposure</div>
    {art("price")}
    <p>Every hazard priced across the site &mdash; terminal, riverfront, halls and grid.</p></div>
  <div class="step"><span class="n">02</span><div class="t">Quantify the loss</div>
    {art("loss")}
    <p>Physical damage erodes earnings across the hold period.</p></div>
  <div class="step"><span class="n">03</span><div class="t">Test every move</div>
    {art("test")}
    <p>Gray, nature-based and hybrid options tested on one basis.</p></div>
  <div class="step"><span class="n">04</span><div class="t">ROI is the referee</div>
    {art("roi")}
    <p>The return picks the lever. Funding sources found and included.</p></div>
  <div class="step"><span class="n">05</span><div class="t">You pick</div>
    {art("pick")}
    <p>A portfolio of site-wide options, not a single project.</p></div>
  <div class="step"><span class="n">06</span><div class="t">The result</div>
    {art("result")}
    <p>Longer-lasting infrastructure, better readiness, local economic benefit.</p></div>
</div>"""

PAGES["egon.html"] = ("EGON | Ripley Decision Advantage",
  "EGON prices physical risk on real assets and ranks the mitigations that pay for themselves.",
  f"""
<h1>EGON</h1>
<div class="h1-rule"></div>
<h4 style="color:var(--blue);letter-spacing:4px;">Physical risk, priced</h4>

<p>EGON prices physical risk on real assets. For a given asset, EGON quantifies the physical
exposure the owner actually carries, then tests the mitigations in scope for it &mdash; hard
infrastructure, nature-based solutions, and hybrids &mdash; on a single return-on-investment
basis.</p>
<p>The output is not a hazard map or an exploratory dashboard. It is a ranked shortlist you
choose from: the resilience moves that pay for themselves within the ownership period, ranked by
risk-adjusted return, with every number traceable to a source that can be challenged line by
line. EGON states what it tested and what it did not &mdash; the tested scope is part of the
answer, not a footnote.</p>

{EXPOSED_GROUND}

<div class="callout">
  <div class="ctitle">Referee, not advocate</div>
  <p>EGON prices the exposure and lets the return choose the lever. Where a nature-based move beats
  hard infrastructure per dollar, EGON says so. Where it doesn&rsquo;t, EGON stays quiet.</p>
</div>

{HOW_IT_WORKS}

<h2>{icon("summit")}Worked example &mdash; Avondale, Louisiana</h2>
<p>A 254-acre riverfront terminal on the Mississippi at River Mile&nbsp;108, twenty miles upriver
from New Orleans, on a ten-year hold. Heavy fabrication on deepwater with rail and barge on the
same pad is scarce, and every operational day lost to river flood, surge or grid failure is
capacity the Gulf cannot replace quickly.</p>

<div class="stat-band">
  <div class="stat"><div class="v">254</div><div class="l">acre terminal</div></div>
  <div class="stat"><div class="v">1.5M</div><div class="l">sq ft under roof</div></div>
  <div class="stat"><div class="v">8,000</div><div class="l">ft deepwater frontage</div></div>
  <div class="stat"><div class="v">50</div><div class="l">heavy-duty cranes</div></div>
</div>

<h3>The risks it faces</h3>
<div class="risk"><span class="rk">#1</span><span class="rt">Hurricane surge</span>
  <span class="sev sev-c">Critical</span>
  <span class="rd">Back-door pathway in behind the West Bank.</span></div>
<div class="risk"><span class="rk">#2</span><span class="rt">Mississippi River flood</span>
  <span class="sev sev-c">Critical</span>
  <span class="rd">Stage-frequency at the reach &mdash; river stage is not coastal sea level this
  far upriver.</span></div>
<div class="risk"><span class="rk">#3</span><span class="rt">Subsidence</span>
  <span class="sev sev-h">High</span>
  <span class="rd">Modifies every elevation rather than standing as a loss of its own.</span></div>
<div class="risk"><span class="rk">#4</span><span class="rt">Hurricane wind</span>
  <span class="sev sev-h">High</span>
  <span class="rd">Category 3&ndash;5 against a large envelope and heavy-duty cranes.</span></div>
<div class="risk"><span class="rk">#5</span><span class="rt">Relative sea-level rise</span>
  <span class="sev sev-m">Medium</span>
  <span class="rd">Measured at a gauge, not modelled from a regional average.</span></div>
<div class="risk"><span class="rk">#6</span><span class="rt">Extreme heat</span>
  <span class="sev sev-m">Medium</span>
  <span class="rd">Lost work hours and degradation on the fabrication floor.</span></div>

<h3>Ranked resilience opportunities</h3>
<p>Ranked by return, not by preference. Three nature-based moves clear the floodwall on
return per dollar &mdash; which is the whole point of letting ROI referee.</p>
<table>
  <tr><th>Move</th><th>Type</th><th>Spend</th><th>Avoided loss<br>(10-yr)</th><th>ROI</th></tr>
  <tr><td>Shell-reef breakwater &mdash; back-door surge attenuation</td>
    <td><span class="chip chip-n">Nature-based</span></td>
    <td class="num">$18M</td><td class="num">$67M</td><td class="num">3.7&times;</td></tr>
  <tr><td>Batture living shoreline along the frontage</td>
    <td><span class="chip chip-n">Nature-based</span></td>
    <td class="num">$12M</td><td class="num">$41M</td><td class="num">3.4&times;</td></tr>
  <tr><td>Beneficial-use marsh creation cell at the reach</td>
    <td><span class="chip chip-n">Nature-based</span></td>
    <td class="num">$9M</td><td class="num">$28M</td><td class="num">3.1&times;</td></tr>
  <tr><td>Terminal-perimeter floodwall and closure structures</td>
    <td><span class="chip chip-g">Gray</span></td>
    <td class="num">$48M</td><td class="num">$126M</td><td class="num">2.6&times;</td></tr>
  <tr><td>Land-bridge ridge and berm from dredged placement</td>
    <td><span class="chip chip-n">Nature-based</span></td>
    <td class="num">$22M</td><td class="num">$58M</td><td class="num">2.6&times;</td></tr>
  <tr><td><strong>Site-wide resilience program</strong></td>
    <td>&mdash;</td>
    <td class="num"><strong>$109M</strong></td><td class="num"><strong>$320M</strong></td>
    <td class="num"><strong>2.9&times;</strong></td></tr>
</table>

<p class="srcnote"><strong>Illustrative figures</strong>, sized to show the shape of an EGON
output rather than to state findings about this site. In a live engagement every cell carries its
citation, formula, model reference and sensitivity, and no number enters a payload before a source
that contains it is cited. ROI is avoided loss divided by spend over a ten-year hold. Committed and
underway public work is screened out as baseline, never re-proposed as an opportunity.</p>

<p style="text-align:center;margin-top:18px"><a href="egon-baltimore.html">Second worked
example &mdash; Baltimore Harbor, USACE Baltimore District</a></p>

<h2>{icon("shield")}What you get</h2>
<ul>
  <li>Quantified exposure across storm, water, heat and ground &mdash; for your specific asset,
  not a region.</li>
  <li>A mitigation shortlist ranked by risk-adjusted return, tested on one basis across gray,
  nature-based and hybrid options &mdash; with the tested scope stated alongside it.</li>
  <li>Every figure traceable to a source that can be challenged line by line.</li>
  <li>Defensible, exportable scenarios a human carries into their own decision &mdash; never a
  decision the machine makes.</li>
</ul>

<h2>{icon("people")}Who it serves</h2>
<p>Defense-critical and allied industrial assets &mdash; shipyards, ports, mineral processing, and
the energy that powers the perimeter &mdash; concentrated on coasts, rivers, and water-stressed
basins, where physical exposure matures inside the ownership window.</p>

<h2>{icon("briefcase")}Two jobs, one dollar</h2>
<p>For public infrastructure, EGON extends service life: it finds what extreme weather will cost a
specific asset, what protects it, and what that protection is worth. For investors, the same
analysis carries into the ownership case &mdash; what the asset is worth at sale, once the exposure
is priced and the mitigations are paid for. The commercial case stands on its own; the protected
capability rides on top at no cost to return.</p>

<h2>{icon("glasses")}Status</h2>
<ul>
  <li>Piloted with infrastructure customers in <span class="num">four</span> countries &mdash;
  ports, data centers and district assets.</li>
  <li>Four worked United States sites &mdash; a coastal corridor, a harbor cluster, an industrial
  port and a shipyard terminal.</li>
  <li>The first full field study, with a single customer, concludes in late
  <span class="num">2026</span>. Findings, and what they change, will be published here.</li>
  <li>Delivered by Ripley Decision Advantage: <a href="egon-service.html">a pilot on one site,
  then a hosted product</a>. Demonstrations available under NDA.</li>
</ul>

<h2>{icon("compass")}On the roadmap</h2>
<p>Designed, in build or planned. None of the following runs today &mdash; it is listed because what a
system will do is part of judging whether to adopt it.</p>
<ul>
  <li><b>Next &mdash; compliance footprint.</b> Every recommended measure carries the statutes and
  permits it triggers and the documentation path to satisfy them, including where a nature-based
  measure exceeds the regulatory baseline rather than merely meeting it. Built to stand up in a
  NEPA decision record, and version-watched, because the federal rules are changing.</li>
  <li><b>Next &mdash; forecast triggers and adaptive pathways.</b> Not one recommendation but a
  sequence with trigger points: what to build now, and the observed condition that should start
  the next stage.</li>
  <li><b>Following &mdash; monitoring and optimization.</b> Today EGON informs a decision. Next it
  follows one: a monitoring plan for each selected measure, local observers where communities
  consent to take part, and the analysis recomposed as real outcomes arrive.</li>
  <li><b>Following &mdash; views for the people in the room.</b> One body of evidence, presented
  for the role reading it &mdash; program manager, scientist, local or indigenous expert,
  investor. The framing changes; the evidence does not.</li>
  <li><b>Planned &mdash; confidential enterprise compute.</b> For customers whose asset data
  cannot leave their boundary: analysis that runs against proprietary data and returns only cited
  findings, never records.</li>
  <li><b>Planned &mdash; a knowledge graph across sites.</b> Sites, hazards, assets and sources,
  linked. Ask which sites share a hazard and an asset type, and see the evidence behind each
  match.</li>
</ul>

<p style="text-align:center"><a class="cta" href="contact.html">Ask about EGON</a></p>
""")

# ---------------------------------------------------------------- tools
PAGES["tools.html"] = ("Languages & Tools | Ripley Decision Advantage",
  "Expertise and technical stack: agentic AI, MLOps, software, data, and compliance.",
  f"""
<h1>Languages &amp; tools</h1>
<div class="h1-rule"></div>

<h2>{icon("glasses")}Expertise</h2>
<h3>Strategic technical leadership</h3>
<ul>
  <li>Sales engineering &middot; product engineering &middot; executive AI strategy</li>
  <li>AI delivery to production &middot; high-ROI use-case prioritization</li>
</ul>
<h3>Technical architecture</h3>
<ul>
  <li>AI solution architecture &middot; agentic AI &amp; orchestration</li>
  <li>Voice and multimodal AI &middot; governed assistants with human confirmation</li>
</ul>
<h3>Governance &amp; systems</h3>
<ul>
  <li>Audit-trail and provenance architectures &middot; systems design methodologies</li>
  <li>Model risk management (MRM) automation</li>
</ul>

<h2>{icon("link")}Stack</h2>
<p class="dep-key"><span class="k"><span class="tag tag-now">Running now</span>in the two systems I run today: one in production, one in pilots</span>
<span class="k"><span class="tag tag-prior">Prior work</span>earlier roles and systems</span>
<span class="k"><span class="tag tag-eval">Evaluated</span>tested or prototyped, not in production</span></p>
<table>
  <tr><th>Domain</th><th>Working set</th></tr>
  <tr><td class="dom">Data</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>PostgreSQL as production core &mdash;
  array columns, recursive CTEs. Neo4j/Cypher for the DIN and DAN knowledge graph: typed ties, a
  source on every tie, human confirmation</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>Neo4j/Cypher for graph fact-checking
  in my 2023 multi-agent system. Cassandra and AWS on the Nielsen unified platform. BigQuery,
  Snowflake, Spark SQL, dbt, Airflow, Databricks/Spark</p>
  <p class="dep"><span class="tag tag-eval">Evaluated</span>Vector stores, right-sized: Pinecone,
  Weaviate, ChromaDB</p>
  </td></tr>
  <tr><td class="dom">Pipelines</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>Escrowed sources: each dataset
  fetched once, hashed, vintage-pinned and watched for mutation &mdash; <span
  class="num">45</span> escrowed datasets. Typed provenance: no figure without its source. ETL and
  ingestion across <span class="num">20+</span> external-source loaders, lineage, data quality</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>Entity resolution, data fusion,
  OSINT acquisition</p>
  </td></tr>
  <tr><td class="dom">Agentic AI</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>Google ADK with Google&rsquo;s A2A
  protocol: custom message envelope, validation and resilience layers. A <span
  class="num">36</span>-tool governed assistant: Pydantic-validated dispatch, bounded loops, a
  content-policy scrubber, human confirmation on every change. A harness for coding agents: the
  agent commits under its own identity and I merge; models from outside its family review every
  risky plan and diff; research agents return data that passes a validator before I see it;
  after-answer truth checks. MCP</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>LangGraph, CrewAI, AutoGen, Semantic
  Kernel, LlamaIndex</p>
  </td></tr>
  <tr><td class="dom">Software</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>Python, TypeScript, JavaScript,
  React, FastAPI, Pydantic, SQLAlchemy, Alembic. AI-native delivery with Claude Code since
  2025</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>Java, Next.js, Node.js</p>
  </td></tr>
  <tr><td class="dom">Infrastructure</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>GCP (Cloud Run, Cloud SQL, Cloud
  Logging, Secret Manager), Docker, Cloudflare, Google OAuth&nbsp;2.0, Fernet. Circuit breakers,
  exponential backoff, session caching. Classification-boundary egress guards with default deny;
  pytest gates, pre-commit hooks and CI verifiers</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>AWS, Kubernetes</p>
  <p class="dep"><span class="tag tag-eval">Evaluated</span>Confidential Space, Cloud KMS</p>
  </td></tr>
  <tr><td class="dom">ML Ops</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>promptfoo. Model evaluation,
  capability auditing, AI failure-mode analysis, boundary testing, cross-family attack drills on
  every release</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>Arize, Weights &amp; Biases</p>
  </td></tr>
  <tr><td class="dom">Voice</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>ASR/TTS, voice-activity detection and
  streaming audio &mdash; Chirp, Groq, ElevenLabs</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>Vapi, Retell AI, WebSpeech,
  Deepgram</p>
  </td></tr>
  <tr><td class="dom">Governance</td><td>
  <p class="dep"><span class="tag tag-now">Running now</span>NIST AI RMF, NIST CSF 2.0, model risk
  management (SR&nbsp;11-7), FIBO and DoD program-element ontologies, PII governance and RBAC,
  audit-trail architectures</p>
  <p class="dep"><span class="tag tag-prior">Prior work</span>SEC/FINRA and NAIC alignment,
  explainable AI (XAI), data sovereignty, data contracts</p>
  <p class="dep"><span class="tag tag-eval">Evaluated</span>Confidential computing (TEEs)</p>
  </td></tr>
</table>

<div class="callout">
  <div class="ctitle">Selection discipline</div>
  <p>Tools are chosen per engagement &mdash; on fit, auditability, and total cost of ownership,
  never on fashion. If a simpler tool survives the audit, the simpler tool wins.</p>
</div>

<div class="quote">
  <div class="q">&ldquo;She was 100% responsible for a successful outcome and got it done in
  less than three months.&rdquo;</div>
  <div class="attr">&mdash; Michael Khait, now CTO &amp; Co-founder, TrustPoint Technologies</div>
</div>
""")

# ---------------------------------------------------------------- egon: baltimore
PAGES["egon-baltimore.html"] = ("EGON &mdash; Baltimore Harbor | Ripley Decision Advantage",
  "Where EGON fits in the USACE delivery process: Baltimore Harbor Navigation Project.",
  f"""
<h1>EGON</h1>
<div class="h1-rule"></div>
<h4 style="color:var(--blue);letter-spacing:4px;">Where it fits in your process</h4>

<p><strong>Baltimore Harbor Navigation Project &middot; USACE Baltimore District, North Atlantic
Division.</strong></p>

<p>EGON does not replace a step and does not ask you to change one. It sits underneath the process
you already run, and it is download-only &mdash; nothing touches HEC-RAS, HEC-FDA or ADCIRC. Your
certified models stay the system of record. EGON reads what they export.</p>

<div class="phase-bar">
  <div class="ph done"><span class="pn">1</span>Study</div>
  <div class="ph done"><span class="pn">2</span>Feasibility</div>
  <div class="ph done"><span class="pn">3</span>Alternatives</div>
  <div class="ph done"><span class="pn">4</span>Design</div>
  <div class="ph now"><span class="pn">5</span>Permitting</div>
  <div class="ph"><span class="pn">6</span>Funding</div>
  <div class="ph"><span class="pn">7</span>Construction</div>
</div>
<div class="gates">
  <div class="gate">Engineering &mdash; phases 1&ndash;4, into 5</div>
  <div class="gate">Funding &mdash; phase 6</div>
  <div class="gate">Stakeholder engagement &mdash; phase 7</div>
</div>

<div class="callout">
  <div class="ctitle">What is settled, and what is not</div>
  <p>The cost side is priced and cited. Benefit-cost ratio localisation and benefit transfer are
  <strong>unresolved</strong> &mdash; that is proof-of-concept work, not a claim. Permitting support
  is designed but <strong>not built</strong>. Everything below says which it is.</p>
</div>

<div class="fit-grid">

  <div class="fit">
    <span class="phn">02</span><div class="fh">Feasibility</div>
    <div class="lbl">The problem</div>
    <p>Floods surprise you when the analysis silently did not cover what you thought it did. A datum
    from 1992 measured against ground from 2024. A dominant asset class excluded because no curve
    exists for it. Depth measured from the dirt, fed into a curve indexed to the first floor.</p>
    <div class="lbl">What EGON does</div>
    <p>Verified open-source and government data under enforced contracts &mdash; sources named
    before anything is computed. Escrowed refresh: every pull time-stamped, staleness gated red or
    green, no human in the loop. Models draft and discover; a deterministic core is the only
    writer. Each of those gaps is written on the figure, so it surfaces in review rather than after
    the water.</p>
    <div class="green">A feasibility cycle <span class="blank">&nbsp;</span>% shorter.
    <em>Blank until your baseline</em></div>
  </div>

  <div class="fit">
    <span class="phn">03</span><div class="fh">Alternatives</div>
    <div class="lbl">The problem</div>
    <p>Alternatives are built by hand, a few at a time, by planners working in separate
    regions.</p>
    <div class="lbl">What EGON does</div>
    <p>A scenario generator surfaces the site&rsquo;s full measure catalogue &mdash; nature-based,
    gray and hybrid &mdash; rather than the handful someone had time to think of. Every measure is
    screened to approved sources, then ranked on risk-adjusted return. A rejection log records what
    was screened out and why. Both horizons are reported: the near-term hold and the long-term
    service life.</p>
    <div class="green"><span class="blank">&nbsp;</span>% more of the right alternatives, earlier.
    <em>Blank until your baseline</em></div>
  </div>

  <div class="fit">
    <span class="phn">04</span><div class="fh">Design</div>
    <div class="lbl">The problem</div>
    <p>Design maturity is whatever it has reached at the moment money is asked for, and it strains
    toward 35%.</p>
    <div class="lbl">What EGON does</div>
    <p>A USACE Class-5 cost engine built to your methods, not a generic model, alongside
    expected-annual-damage and life-cycle benefit engines running both horizons. CWCCIS escalation,
    so cross-year figures are escalated rather than summed raw. The validation gate fails closed on
    provenance and schema.</p>
    <div class="green">Design integrity <span class="blank">&nbsp;</span>% &rarr; 35% at
    appropriation. <em>Your own figures</em></div>
  </div>

  <div class="fit pending">
    <span class="phn">05</span><div class="fh">Permitting</div>
    <span class="notbuilt">Pending POC &mdash; not yet built</span>
    <div class="lbl">The problem</div>
    <p>Agency packages are assembled by hand.</p>
    <div class="lbl">What EGON could do</div>
    <p>The same deterministic core generates the agency-facing package &mdash; Section 404 and
    others &mdash; every figure carrying its source and its calculation into the submission. Same
    payload, different reader. EGON does not shorten a statutory clock. It shortens the time you
    spend assembling what goes into it.</p>
    <div class="green">Packages that arrive complete and sourced.</div>
  </div>

</div>

<h2>{icon("shield")}How the numbers stay defensible</h2>
<ul>
  <li><strong>No model in the trust path.</strong> Language models draft and discover; a
  deterministic core is the only writer, so the same run produces the same report.</li>
  <li><strong>No contact with your certified models.</strong> Download-only. Nothing interfaces
  with HEC-RAS, HEC-FDA or ADCIRC.</li>
  <li><strong>Decision support, not decision making.</strong> You export, you integrate, you
  decide.</li>
  <li><strong>The gate fails closed.</strong> A figure without a source and a reproducible
  calculation cannot be represented at all. That is a structural property, not a promise.</li>
</ul>

<h2>{icon("glasses")}What the guarantee actually is</h2>
<p>Not that every figure is good &mdash; that you know what every figure is worth. Each one arrives
with its source named, its calculation shown, its model named and carried under an alternate so you
can see what the model choice is worth &mdash; or flagged as a gap, never quietly filled in.</p>

<div class="callout">
  <div class="ctitle">A worked search, including the part that failed</div>
  <p>Pricing a coastal industrial asset at the Port of Mobile needed a depth-damage curve carrying
  wave and erosion, not inundation alone. No published USACE curve covers that case. Six sources
  were screened; none closed it. The escrowed NACCS report was read in full &mdash; all
  <span class="num">306</span> pages &mdash; and carries no coastal industrial curve. No successor
  has been issued. The riverine substitutes were rejected on the record, because they carry no wave
  or erosion mechanism.</p>
  <p>EGON reported that no benefit-cost ratio was computable, rather than producing one. It does not
  close the gap. It names it, shows the search, and stops there.</p>
</div>

<div class="callout">
  <div class="ctitle">Referee, not advocate</div>
  <p>EGON prices the exposure and lets the return choose the lever. Where a nature-based move beats
  hard infrastructure per dollar, EGON says so. Where it doesn&rsquo;t, EGON stays quiet. Poplar
  Island is the Baltimore District precedent for what beneficial-use placement can carry.</p>
</div>

<p style="text-align:center"><a class="cta" href="contact.html">Ask about EGON</a></p>
<p style="text-align:center"><a href="egon.html">EGON overview and the Avondale example</a></p>
""")

# ---------------------------------------------------------------- egon: service
# EGON delivered as a tech-enabled service: the commercial model, not the
# product. What the client receives, why a service, the engagement phases,
# defensibility, and how to buy. Product detail stays on egon.html.
# Federal path deliberately names no contract vehicle or catalog pricing —
# see TERMS.md §12 before adding either.
SCOPING = mailto(TES_TITLE, TES_ASK)
WALKTHROUGH = mailto("EGON walkthrough",
    "I would like to see a walkthrough of EGON, please contact me to arrange one")

PAGES["egon-service.html"] = ("EGON &mdash; pilot to product | Ripley Decision Advantage",
  "EGON prices physical risk on real assets. A pilot on one site, designed with you, then a "
  "hosted product whose scenarios export into the models you already run.",
  f"""
<h1>EGON</h1>
<div class="h1-rule"></div>
<h4 style="color:var(--blue);letter-spacing:4px;">Physical risk, priced &middot; pilot to product</h4>

<p>EGON prices what extreme weather will cost a specific asset, what protects it, and what that
protection is worth. You get a ranked shortlist of the moves that pay for themselves inside your
ownership period, with every number traced to a source you can challenge.</p>
<p>It starts as a pilot on one of your sites, designed with you. It continues as a hosted product
whose scenarios export into the models you already run. I run the platform.</p>
<p><a class="cta" href="{SCOPING}">Start a scoping call</a></p>

{EXPOSED_GROUND}

{HOW_IT_WORKS}

<h2>{icon("glasses")}Referee, not advocate</h2>
<div class="ref-grid">
  <div class="ref-scale">
    <svg viewBox="0 0 320 160" aria-hidden="true">
  <rect x="120" y="146" width="80" height="6" fill="#1A2332"/>
  <rect x="157" y="66" width="6" height="82" fill="#1A2332"/>
  <line x1="52" y1="56" x2="268" y2="82" stroke="#1A2332" stroke-width="5" stroke-linecap="round"/>
  <circle cx="160" cy="69" r="6" fill="#E8A82A"/>
  <line x1="52" y1="56" x2="34" y2="100" stroke="#777" stroke-width="2"/>
  <line x1="52" y1="56" x2="70" y2="100" stroke="#777" stroke-width="2"/>
  <rect x="28" y="100" width="48" height="6" fill="#777"/>
  <rect x="38" y="86" width="10" height="12" fill="#999"/><rect x="50" y="86" width="10" height="12" fill="#999"/>
  <line x1="268" y1="82" x2="250" y2="126" stroke="#4A6B8A" stroke-width="2"/>
  <line x1="268" y1="82" x2="286" y2="126" stroke="#4A6B8A" stroke-width="2"/>
  <rect x="244" y="126" width="48" height="6" fill="#4A6B8A"/>
  <rect x="250" y="112" width="10" height="12" fill="#4A6B8A"/><rect x="262" y="104" width="10" height="20" fill="#4A6B8A"/><rect x="274" y="112" width="10" height="12" fill="#4A6B8A"/>
  <text x="52" y="122" text-anchor="middle" font-family="Arial" font-size="11" font-weight="700" fill="#555">GRAY</text>
  <text x="268" y="148" text-anchor="middle" font-family="Arial" font-size="11" font-weight="700" fill="#4A6B8A">NATURE-BASED</text>
  <text x="268" y="158" text-anchor="middle" font-family="Arial" font-size="9" fill="#4A6B8A">higher return here</text>
</svg>
    <p>The return picks the lever. Where gray wins, EGON says so and ranks it first.</p>
  </div>
  <ul class="ticks">
    <li>Gray, nature-based and hybrid moves tested on one basis</li>
    <li>Return on investment chooses, not a preference</li>
    <li>Where gray wins, it ranks first</li>
    <li>What was tested, and what was not, stated with the answer</li>
  </ul>
</div>

<h2>{icon("shield")}What you get</h2>
<p>Outputs a decision can rest on. The platform is how I get there; what you take away is the
work product and the record behind it.</p>
<div class="grid">
  <div class="card">
    <h3>A ranked shortlist</h3>
    <p>The resilience moves in scope for your asset, tested on one basis and ranked by
    risk-adjusted return. You choose from it.</p>
  </div>
  <div class="card">
    <h3>Scenarios for your own models</h3>
    <p>Exportable, with each figure&rsquo;s source, formula and sensitivity attached, so your
    reviewers can re-run them in the tools they already use.</p>
  </div>
  <div class="card">
    <h3>Funding and budget packages</h3>
    <p>Funding sources found and attached to each move, structured for the review that decides
    whether a project is funded, not for a slide.</p>
  </div>
  <div class="card">
    <h3>A defensibility file</h3>
    <p>The full chain from source to number to conclusion, versioned and closed with the
    decision, so the basis survives after the people who made it move on.</p>
  </div>
</div>

<h2>{icon("summit")}From pilot to product</h2>
<p>Three steps, each one gating the next. Nothing scales until the prior step has produced
something you can check.</p>
<div class="path">
  <div class="step"><span class="n">01</span><div class="t">Scoping call</div>
    <p>One asset, one decision, and the reviewers who have to accept the answer. That sets the
    pilot&rsquo;s scope and its pass criteria.</p></div>
  <div class="step"><span class="n">02</span><div class="t">Co-designed pilot</div>
    <p>One site, on your sources, your regulations and your definition of success. A working
    proof on real data, not a demo. It ends with criteria you set, and those criteria decide
    whether step three happens.</p></div>
  <div class="step"><span class="n">03</span><div class="t">Product access</div>
    <p>Your sites, your team. Scenarios exported from EGON into the models you already
    run. Refreshes, model updates and support sit on my side of the line.</p></div>
</div>

<h2>{icon("compass")}Why a hosted product</h2>
<p>Acquiring a system means a procurement, a deployment on your network, and an operations
obligation that outlives the budget that created it. Acquiring the product as a service means
none of the three.</p>
<div class="grid">
  <div class="card">
    <h3>Nothing to stand up</h3>
    <p>EGON runs in my environment. Nothing is stood up on your network by default. If it must
    run inside your boundary, it deploys there and inherits the controls you already hold.</p>
  </div>
  <div class="card">
    <h3>Scope set by the pilot, not a specification</h3>
    <p>Targets are agreed against your own baseline and adjusted as the pilot shows what actually
    drives the decision. Nothing is asserted by a vendor years early.</p>
  </div>
  <div class="card">
    <h3>No maintenance trap</h3>
    <p>Model updates, data refreshes, dependency upkeep and the on-call burden are mine. You never
    fund a rewrite because the thing you bought stopped being maintained.</p>
  </div>
</div>
<div class="callout">
  <div class="ctitle">What this is not</div>
  <p>A hazard map, a dashboard to explore, or a decision the machine makes. EGON recommends; you
  decide.</p>
</div>

<h2>{icon("glasses")}Built to survive the review, not the demo</h2>
<p>Most analytical tools are judged on what they show. Mine is built for what happens six months
later, when someone asks where a number came from.</p>
<ul>
  <li><strong>Traceable by construction.</strong> Every figure resolves to a named, dated,
  retrievable source. No orphan numbers.</li>
  <li><strong>Deterministic gates.</strong> Where a value must be exact, the system is not
  permitted to generate it. Language models draft, summarize and retrieve; they do not invent
  quantities.</li>
  <li><strong>Document possession and record-closing.</strong> The supporting record is held,
  versioned and closed with the decision, so the file is intact when the staff has turned
  over.</li>
  <li><strong>Confidential compute where data cannot travel, on the roadmap.</strong> Analysis
  against data that never leaves its owner&rsquo;s control, for the cases where sharing the
  underlying file is not on the table. Designed, not yet running.</li>
  <li><strong>Human in every consequential loop.</strong> Automation compresses the work; it does
  not sign the conclusion.</li>
</ul>

<h2>{icon("industrial")}What it runs on</h2>
<p>EGON is a multi-agent decision-support system for physical hazard exposure across public and
industrial infrastructure. It is hosted by Ripley, or deployed inside a boundary you already
hold. It reads public and open sources alongside your internal data, and interfaces with the
hydrologic and coastal models your engineers already use. Your data is not used to train
anyone&rsquo;s model.</p>
<p><a href="egon.html">Read the EGON one-pager</a> &mdash; the Avondale and Baltimore Harbor
worked examples, status, and the roadmap.</p>

<h2>{icon("briefcase")}How to buy it</h2>
<p>The pilot first, then product access for the sites you choose. Both are bought from me
directly.</p>
<div class="grid">
  <div class="card">
    <h3>Federal</h3>
    <p>Bought as a commercial service on firm-fixed-price terms: the pilot on one site, then
    product access. Ask me about the acquisition path and I will route the specifics to your
    contracting officer directly.</p>
  </div>
  <div class="card">
    <h3>Commercial and capital</h3>
    <p>Asset owners, operators, port and terminal authorities, and the investors underwriting
    them. The pilot is scoped to one asset and priced against the exposure it resolves. Product
    access follows for the sites you choose.</p>
  </div>
</div>
<div class="cta-row">
  <a class="cta" href="{SCOPING}">Start a scoping call</a>
  <a class="cta" href="{WALKTHROUGH}">Request a walkthrough</a>
</div>
""")

# ---------------------------------------------------------------- bio
PAGES["bio.html"] = ("Leigh Anne Miller | Ripley Decision Advantage",
  "Leigh Anne Miller — AI/ML engineer, international security analyst, founder of "
  "Ripley Decision Advantage.",
  f"""
<h1>Leigh Anne Miller</h1>
<div class="h1-rule"></div>

<div class="bio-head">
  <img src="data:image/jpeg;base64,{BIO_PORTRAIT}" alt="Leigh Anne Miller"
       width="560" height="560">
  <div>
    <p class="bio-lead">A decade-plus in engineering, the last four specializing in multi-agent
    systems &mdash; and before that, a classically trained international security and foreign
    policy analyst. The two halves are the practice: systems built to survive audit, for decisions
    that carry real consequence.</p>
    <p class="bio-dl"><a href="{CV_FILE}" download="{CV_NAME}">Download the CV</a>
    &middot; PDF, four pages</p>
  </div>
</div>

<div class="bio-sec">
  <span class="bn">01</span>
  <div>
    <h2>AI/ML engineering</h2>
    <p>She architects and industrializes AI/ML systems for high-stakes, low-trust environments
    &mdash; from Fortune&nbsp;50 boardrooms to post-conflict infrastructure. She embeds with the
    client, runs the technical discovery, and stays hands-on through production: the same person
    in the executive demo and in the codebase.</p>
    <ul>
      <li>Restarted the world&rsquo;s largest metadata platform build &mdash; stalled in the
      <span class="num">$300M</span> Gracenote business at Nielsen.</li>
      <li>Designed HP&rsquo;s first API-based data exchange and governance capability, for a
      <span class="num">$40B</span> channel-partner program.</li>
      <li>Production AI systems in continuous service since <span class="num">2023</span>.</li>
    </ul>
  </div>
</div>

<div class="bio-sec">
  <span class="bn">02</span>
  <div>
    <h2>International security and foreign policy</h2>
    <p>She started as a classically trained analyst &mdash; under Dr.&nbsp;Pfaltzgraff at Tufts,
    then with Dr.&nbsp;Strmecki at the Smith Richardson Foundation, whose board has included
    Rumsfeld, Brzezinski and Woolsey, and today McMaster and Keane.</p>
    <p>She volunteers with the Department of War&rsquo;s Office of Net Assessment on AI-enabled
    scenario-based planning, and is affiliated with the Institute for State Effectiveness in
    Washington,&nbsp;D.C.</p>
  </div>
</div>

<div class="bio-sec">
  <span class="bn">03</span>
  <div>
    <h2>Founder &mdash; Ripley Decision Advantage</h2>
    <p>Ripley Decision Advantage is a full-service AI/ML engineering consulting firm for businesses
    and public-sector organizations: forward deployed engineering with clients&rsquo; customers,
    pre- and post-sale; analysis run as a service, so the client buys the outcome, not the
    software; and production AI systems, built and kept audit-ready.</p>
    <p>Its product EGON, new as of July&nbsp;2026, is an AI-enabled scenario tool for rebuilding
    the infrastructure behind US organic means of production, built for a two-front scenario.
    <a href="egon.html">Read the EGON one-pager</a>.</p>
  </div>
</div>

<div class="callout">
  <div class="ctitle">Credentials</div>
  <p>Caltech AI/ML engineering certificate &middot; Stanford master&rsquo;s &middot; Tufts BA.
  Prior roles include Google, Nielsen/Gracenote, and HP&nbsp;Inc.</p>
</div>

<p style="text-align:center"><a class="cta" href="contact.html">Start a conversation</a></p>
<p style="text-align:center"><a href="index.html">Back to Ripley Decision Advantage</a></p>
""")

# ---------------------------------------------------------------- contact
PAGES["contact.html"] = ("Contact | Ripley Decision Advantage",
  "Contact Ripley Decision Advantage. Email miller@ripleydecisionadvantage.net.",
  f"""
<h1>Contact</h1>
<div class="h1-rule"></div>
<p>One email starts it. Describe the problem; I answer with questions, not a pitch.</p>

<div class="callout">
  <div class="ctitle">Reach me directly</div>
  <p class="contact-big"><a href="mailto:miller@ripleydecisionadvantage.net">miller@ripleydecisionadvantage.net</a></p>
  <p class="contact-big"><a href="tel:+16504696032">+1&#8209;650&#8209;469&#8209;6032</a>
  <span style="font-size:14px;font-weight:400">(call or text)</span></p>
  <p style="margin-top:8px"><a href="https://www.linkedin.com/in/leighannemillerengineering/">LinkedIn:
  leighannemillerengineering</a></p>
  <p><a href="{CV_FILE}" download="{CV_NAME}">Download the CV</a> &middot; PDF, four pages</p>
</div>

<div class="stars">&#9733; &#9733; &#9733; &#9733; &#9733;</div>
""")

# ---------------------------------------------------------------- privacy
PAGES["privacy.html"] = ("Privacy Policy | Ripley Decision Advantage",
  "Privacy policy for Ripley Decision Advantage.",
  """
<div class="legal">
<h1>Privacy Policy</h1>
<div class="h1-rule"></div>
<p><em>Last updated March 9, 2024.</em></p>
<p>This policy describes how Ripley Decision Advantage handles personal data for visitors and for
those responding to our advertisements. We respect your privacy rights. We will not send you news,
special offers, or general information about other goods, services, and events similar to those you
have already purchased or enquired about unless you have opted in to receive such information.</p>

<h2>Interpretation and definitions</h2>
<p>Capitalized terms have the following meanings. <strong>Company</strong> (also &ldquo;We&rdquo;)
means Ripley Decision Advantage. <strong>Device</strong> means any device that can access the
Service, such as a computer, phone, or tablet. <strong>Personal Data</strong> means information
that identifies an individual. <strong>Service</strong> means our advertisement, website, or
application. <strong>Service Provider</strong> means a third party that processes data on our
behalf. <strong>Usage Data</strong> means information collected automatically through use of the
Service. <strong>You</strong> means the individual or entity accessing the Service.</p>

<h2>Data we collect</h2>
<p><strong>Personal Data.</strong> We may ask for your name, email address, phone number, location
information, and personal preferences or requirements.</p>
<p><strong>Usage Data.</strong> Collected automatically when the Service is used.</p>

<h2>How we use personal data</h2>
<ul>
  <li>To provide, maintain, and monitor the Service.</li>
  <li>To manage your account and registration.</li>
  <li>To perform contracts for products or services you purchase.</li>
  <li>To contact you with updates and security notices.</li>
  <li>To handle your requests.</li>
  <li>To evaluate business transfers or asset sales.</li>
  <li>For analytics and to improve the Service.</li>
</ul>

<h2>Sharing</h2>
<p>Personal information may be shared with Service Providers that monitor Service usage; with
parties involved in a business transfer; with affiliated companies; with business partners offering
products or promotions; with other users when you post in public areas; and with third parties with
your consent.</p>

<h2>Retention</h2>
<p>We retain Personal Data only as long as necessary for the purposes above and to comply with
legal obligations.</p>

<h2>Transfer</h2>
<p>Your information may be processed outside your jurisdiction. By providing information, you
consent to that transfer.</p>

<h2>Disclosure</h2>
<p>We may disclose data when required by law, court order, or government request, and where
necessary to protect rights, investigate wrongdoing, protect user safety, or limit legal
liability.</p>

<h2>Security</h2>
<p>We use commercially acceptable means to protect your Personal Data. No method of transmission
or storage is absolutely secure.</p>

<h2>Third-party links</h2>
<p>The Service links to external sites. We are not responsible for third-party content or privacy
practices.</p>

<h2>Changes</h2>
<p>Updates to this policy are posted on this page.</p>

<h2>Contact</h2>
<p>Questions: <a href="mailto:miller@ripleydecisionadvantage.net">miller@ripleydecisionadvantage.net</a></p>
</div>
""")

# ---------------------------------------------------------------- terms
PAGES["terms.html"] = ("Terms of Service | Ripley Decision Advantage",
  "Terms of service for Ripley Decision Advantage.",
  """
<div class="legal">
<h1>Terms of Service</h1>
<div class="h1-rule"></div>

<h2>Conditions of use</h2>
<p>We provide our AI/ML consulting services to you subject to the conditions in this document. Our
offerings include custom model development, MLOps implementation, vendor evaluation, and workflow
optimization.</p>

<h2>Privacy policy</h2>
<p>Please review our <a href="privacy.html">Privacy Policy</a> before continuing. It covers data
collection practices and information-security matters, including those related to AI model
training.</p>

<h2>Copyright</h2>
<p>Content published on this website &mdash; digital downloads, images, texts, graphics, logos, AI
models, and algorithms &mdash; is the property of Ripley Decision Advantage and protected by
international copyright law.</p>

<h2>Communications</h2>
<p>All interactions occur electronically. By subscribing to updates you consent to receive emails
about AI/ML developments. All notices, disclosures, agreements, and other communications we
provide to you electronically meet the legal requirement that such communications be in
writing.</p>

<h2>Applicable law</h2>
<p>United States law governs these terms and any disputes, without regard to conflict-of-law
principles.</p>

<h2>Disputes</h2>
<p>Any dispute shall be arbitrated by state or federal court in the United States, and you consent
to the exclusive jurisdiction of such courts.</p>

<h2>Comments, reviews, and emails</h2>
<p>You may post content provided it is not obscene, illegal, defamatory, threatening, or
infringing. We reserve the right to remove or edit submissions, and we retain a non-exclusive,
royalty-free, irrevocable right to use, reproduce, publish, and modify such content.</p>

<h2>License and site access</h2>
<p>We grant you access for personal use only. Downloading or modifying AI models requires our
written authorization.</p>

<h2>User account</h2>
<p>You are responsible for maintaining the confidentiality of your credentials and for all
activity under your account. We may terminate accounts at our discretion.</p>
</div>
""")

for fname, (title, desc, body) in PAGES.items():
    (OUT / fname).write_text(page(fname, title, desc, body))
    print(f"wrote {fname}  {os.path.getsize(OUT / fname):,} bytes")

# standalone favicon.svg (navy tile, cream mark — EGON §3.2 approach, Ripley mark)
FAV = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
<rect width="128" height="128" rx="24" fill="#1A2332"/>
<g transform="translate(4,16)" color="#F5EEE0">{MARK_PATHS}</g>
</svg>"""
(OUT / "favicon.svg").write_text(FAV)
print("wrote favicon.svg")

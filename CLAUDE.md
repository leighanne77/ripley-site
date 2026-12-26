# ripley-site — working notes

Static site for ripleydecisionadvantage.net. Deployed as a Cloudflare Worker
with static assets (`ripley-site`), apex + www attached.

## build_site.py is the source of truth

`site/*.html` is GENERATED. Never edit it — changes are lost on the next build.
All copy, CSS, nav and the mountain mark live in `build_site.py`.

Rebuild: `python3 build_site.py` (stdlib only — no dependencies needed).
fonttools/brotli/Pillow/cairosvg are only required to regenerate the woff2
fonts or the favicons, both of which are already committed.

## Content rules — do not violate

- NEVER mention Pythia. Anywhere. Hard rule.
- NEVER use "Exit Value Enhancer" or "exit-value enhancer". Banned copy.
- No "Global DIN", no `din-` asset paths, no EVE tokens — external surface.
- No X / Moonshot Factory in the biography.
- "Resilient Intelligence" was dropped and stays dropped.
- Voice: short sentences, active verbs, numbers over adjectives, no coined terms.
- First person singular. The site speaks as Leigh Anne: "I", "my", "me", never
  "we" or "our" (2026-09-24: "it is only me"). Exceptions: the privacy and
  terms pages keep "we" as the Company, testimonial quotes keep "she", and
  bio.html stays in the third person.

## Only the EGON service page is in the nav

Nav is About / EGON / Tools / Contact. "EGON" points at `egon-service.html`.
The other two EGON pages build and deploy outside the nav:

- `egon.html` — product page plus the Avondale worked example. Linked from the
  index "Current work" section and from the service page.
- `egon-baltimore.html` — Baltimore Harbor worked example. Linked from `egon.html`.
- `egon-service.html` — EGON as a product, reached after a co-designed pilot
  (2026-11-07 reframe; it was "tech-enabled service" before). Lead, the shared
  graphics, the referee panel, what you get, the three-step pilot-to-product
  path, why a hosted product, defensibility, how to buy. In the nav, and also
  linked from the index "Current work" card, the Status list on `egon.html`,
  and the EGON Services card. The federal card names no contract vehicle and no
  catalog pricing on purpose — see TERMS.md §12. Product access is worded as
  scenarios "exported from EGON into the models you already run", not an API:
  the payload API is not built (TERMS.md §12). Reword when it ships.

The "economy runs on exposed ground" graphic and the six-step "How EGON works"
flow live once, as `EXPOSED_GROUND` and `HOW_IT_WORKS`, and render on both
`egon.html` and `egon-service.html`. Edit them there, not in either page.

None of the three is link-private or access-gated. Gating `/egon` with Cloudflare
Access is an open task. To add the one-pager to the nav too, add
`("egon.html", "EGON one-pager")` to the `NAV` list; to take the service page
out, remove its entry.

## bio.html is also outside the nav

`bio.html` is the long-form biography, reached from a small grey "more" link
beside the "The principal" heading on the index. Three numbered sections —
AI/ML engineering, international security, founder — modelled on the Defense
Angel Network bio page.

## The CV download

`site/leigh-anne-miller-cv.pdf` is a committed binary, like the favicon PNGs.
The build does not generate or touch it; drop in a new file to update it.
Linked from `bio.html` under the lead and from the contact callout, via
`CV_FILE` / `CV_NAME` in `build_site.py`. Content rules apply to the PDF too —
check a replacement for banned copy before committing it. One standing exception,
decided by the owner on 2026-11-07: the CV PDF may keep "exit-value enhancer" in
its EGON entry and may list X, the moonshot factory. Do not flag either again.
The HTML pages keep the ban.

The served PDF was edited in place on 2026-12-25. Its two Neo4j lines (the page 1
Data architecture bullet and the page 3 skills inventory) now describe the DIN/DAN
knowledge graph. The words were rewritten inside the Google Docs export with its own
embedded Arial, so the file no longer matches the owner's master document. Before
replacing the PDF with a fresh export, check that the export carries the new wording,
or the old lines come back.

## The principal thumbnails

The index "The principal" section is one intro line and three clickable
thumbnails, one per page of the three-page FDE infographic
`site/leigh-anne-miller-fde.pdf` (`FDE_FILE`, also a committed binary). Each
thumbnail opens the PDF at its page via `#page=N`. Nothing else about the
principal lives on the index; the long form is `bio.html`.

The infographic's HTML source is committed as `assets/fde-infographic-source.html`
(v2, 2026-09-24; it embeds its own Oswald fonts, so there is no font placeholder
to swap). Site-side edits live as override rules at the end of its `<style>`.
Both the served PDF and the thumbnails `assets/fde-p1.webp` … `fde-p3.webp`
(inlined as `FDE_THUMBS`) are rendered from it, so edit the source, then
regenerate both:

1. PDF: headless Chrome `--no-pdf-header-footer --print-to-pdf=…` on the source,
   copy to `site/leigh-anne-miller-fde.pdf`.
2. Thumbnails: for each page N, inject a style that neutralises the source's
   `@media screen` chrome (`html{background:#fff}body{padding:0}.page{margin:0;
   box-shadow:none}`) and hides the other pages with
   `.page:not(:nth-of-type(N)){display:none}`, then screenshot with
   `--window-size=816,1056 --force-device-scale-factor=2` and
   `cwebp -resize 680 0 -q 82`.

The source names the investor platform "DESS · stealth investor network", not
DIN/DAN. Its Case 2 was filled from the owner's answers on 2026-12-25; no bracketed
placeholders remain. Neo4j was added to the page 1 DESS core box and the page 2 Data
row the same day. Page 1 is now close to full: check the footer after any addition.

The Field Record row on page 2 carries a navy tile per entry with a white-out
mark. HP, Nielsen and Google were knocked out of supplied images with Pillow
(`assets/logo-*-w.png`, embedded in the source as data URIs); DIN, DAN, EGON
and the Ripley mark reuse the SVGs already in the source; SpinF is type only.

No PDF rasterizer is installed on the build machine, and sips cannot crop from
a zero offset, so render page by page rather than cropping a strip. Each
`.page` is a fixed 11in with `overflow:hidden`, so anything that overflows
clips the footer: check the render after adding content.

## Index order

Hero · Proof band (`PROOF`) · The firm and Track record side by side (`.two-col`) ·
Current work (each card ends in a small figure, pinned to the card foot so the two
line up) · How I govern coding agents (`GOV_STRIP`) · The principal (thumbnails) ·
Stack (a striped band of chips from the `STACK` list; a `(text, True)` entry is the
row's red anchor chip) · quotes · Services (five cards, three over two: `.grid.svc`).

## Motion, and the one script

Four blocks on the index move: the proof band counts up, the two Current-work
figures (`EG_FIGURE`, `KG_FIGURE`) play three beats each on a 12-second loop, and
the governance strip walks a token through six gates on a 20-second loop.

- Every block rests in its finished state. `MOTION_JS` adds `.run` when a
  `[data-anim]` block scrolls into view, and the keyframes are scoped to `.run`.
  With scripts off, or reduced motion asked for, nothing moves and nothing is missing.
- `MOTION_JS` is the only script on the site and is emitted only on pages whose
  body carries `data-anim`. It makes no requests. Keep it that way.
- The governance timeline is one table, `GOV_GATES`; `gov_keyframes()` generates
  every lamp, card and token keyframe from it. Change timings there, not in CSS.
- The EGON card figure is schematic: no figures, and its caption says
  "Illustrative". Keep that word if the bars change.
- To check a frame without recording video, render the block with `.run` set and
  `animation-play-state:paused; animation-delay:-Ns` on its descendants (and their
  `::before`/`::after`), one copy per time N, then screenshot once.

## The proof band shows results, not activity

The four `PROOF` tiles restate claims from the Track record list under the band:
15%+ IRR accuracy, the $300M Nielsen business, HP's $40B partner program, pilots in
four countries. The owner asked for results in place of activity counts on 2026-12-25;
the first version counted tools, tests, merged changes and decision records. Change a
tile and its Track record line together, and do not add a tile for a result the site
does not already claim. Each tile is `(prefix, number, suffix, label)`. See TERMS.md §12.

## Tools page tags

Each Stack row is split by tag: "Running now" (in the DIN/DAN system or EGON
today), "Prior work" (earlier roles and systems), "Evaluated" (tested or
prototyped, not in production). A tool moves to "Running now" only when it is in
one of those two systems.

## Worked-example figures are illustrative

Both EGON pages carry dollar figures that are illustrative, not analysis output.
Each page states this in a `srcnote` under its table — keep that label unless the
numbers are replaced with sourced ones. Rows are internally consistent:
ROI = avoided loss ÷ spend, and the rows sum to the program total. Fix the
arithmetic if you edit a figure.

No site intake has been run for Baltimore. Its hazards reflect publicly documented
characteristics of the upper Chesapeake, not a study.

## Design system

Red #C8202F · Gold #E8A82A · Blue #4A6B8A · Navy #1A2332 · Cream #F5EEE0.
Oswald 700 display, Arial body. Red-square bullets, cream callouts with blue
left rule, navy footer, five-star motif, red+gold edge bars.

The mountain mark is `MARK_PATHS` — two-peak geometric silhouette, evenodd
knockout snowcaps, `fill:currentColor`. Single source for header lockup, hero,
footer and favicons.

## Deploys are manual

Pushing to GitHub does NOT update the live site. The Worker was deployed by
file upload, not git. Redeploy the Worker after pushing, or wire up
git-connected deploys.

**Full runbook: README.md § "Deploying — the runbook".** Four steps —
`python3 build_site.py` → review → commit → `./node_modules/.bin/wrangler deploy`.
Step 1 is not optional: skipping it deploys stale HTML while the diff looks right.
Verify on the RENDERED text, not raw HTML (copy wraps across lines), and allow a
few seconds for the edge cache.

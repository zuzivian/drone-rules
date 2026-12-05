# Can I launch here? Visual redesign brief v2: "Trailhead Warm" (2026-12)

Status: proposed. **This replaces the visual sections of `docs/redesign-2026-11.md` (origin/pr5)**:
§3 concept, §4.1 type, §4.2 colour, the visual parts of §4.3 symbology and §4.4 elevation, and §4.5 motion.
Everything else in that brief still applies: purpose and user (§1), the layout and hierarchy (§5.1–5.3),
the component ids (§5.4), the authority-line logic (§5.5), states (§5.6), accessibility (§5.7), the
performance budget (§5.8) and keep/merge/cut (§6). Where the two briefs disagree on how something
*looks*, this one wins. Where they disagree on *structure, ids or logic*, the November brief wins.
The rules engine (`statusOf`, `verdict`, `decide`, `airCheck`, `route-core.js`) is still out of scope.

Mockup: `final/index.html` (screens A–F), screenshots `final/phone.png` (390x844, full page),
`final/desktop.png` (1280x800) and `final/phone-sun.png` (High-sun mode).

## 0. How this direction was chosen

Four directions were scored by three judges on less sterile, trust, outdoor legibility and feasibility
(each out of 10, so 40 per judge and 120 total). None was disqualified.

| Direction | Judge 1 | Judge 2 | Judge 3 | Total /120 |
|---|---|---|---|---|
| **Trailhead Warm** | 33 (7/9/8/9) | 34 (8/9/8/9) | 33 (7/9/8/9) | **100** |
| Field Guide | 30 (9/8/6/7) | 30 (9/8/6/7) | 29 (9/8/6/6) | 89 |
| Mission Control | 28 (8/6/9/5) | 28 (7/6/9/6) | 28 (7/6/9/6) | 84 |
| Golden Hour | 26 (8/7/5/6) | 27 (7/7/6/7) | 26 (8/7/5/6) | 79 |

All three judges picked Trailhead Warm. Its weak spot was delight: the judges called it "tidy". So
this brief grafts the best-scored ideas from the others:

- From **Field Guide**: mono SOURCE / CHECKED labels with the age in days, a single stamp-press on the
  glyph plate, a pencil underline under the place name, a texture spine on the card, the Coast Range
  line art, the legend chip on the map, a High-sun toggle, and the body-size line "Not verified never
  means allowed."
- From **Mission Control**: a heavier state word, a hard TREAT AS NO tag and an OFF flag on Not verified,
  the altitude tape, a compass bearing on nearby places, a striped edge on closure orders, and the rule
  that the celebration only fires on a real yes. We do **not** take its "CLEARED" / "NO-GO" wording or
  the FAA/TFR checklist: they read as an FAA clearance and add data we don't have.
- From **Golden Hour**: "page unchanged" next to the checked date, the celebration plays once and never
  loops, and the your-spot ring pulses twice and stops. We do **not** take its soft shadows, pastel
  tints, rounded cards or time-of-day gradients.

---

## 1. Concept

**The verdict is a trailhead sign, and the app is the board it hangs on.** It keeps the Trailhead
order (a quiet map, a loud answer) but changes what it is made of. The header is a dark wood board
with cream routed lettering and a trail-post brand mark with a small drone perched on its arrow. The
map is a warm paper-grey survey sheet with faint contours. Each verdict hangs from two small posts like
a park sign. It has a big glyph plate, a heavy condensed state word, one plain sentence, the place name
in serif "routed" type, and an agency strip along its foot with the source, the checked date and the
age. Warmth comes from **material** (paper, wood, contours), **voice** (a ranger who is kind and
blunt), and **a few small moments** (the sign swings into place, the plate stamps down, a pencil line
underlines the place). It does **not** come from extra saturated colour. A solid pine fill still means
"you can fly", and nothing else on the map is solid and saturated.

## 2. Why it's less sterile (and still trustworthy)

| Sterile now | Trailhead Warm | Why trust holds |
|---|---|---|
| White sheet, grey basemap, generic system look | Cream paper, warm grey map with contours, wood header | All text pairs still pass AA, and High-sun mode puts cards back on white |
| Anonymous wordmark | Trail post with a perched drone: belongs to this app | Original inline SVG, nothing borrowed |
| "Unknown." / "Prohibited" in a box | A sign with posts, a stamped glyph plate and a ranger's sentence | The answer word is still the first and biggest thing on the card |
| Source line as fine print | Agency strip at the foot of the sign, mono labels, age in days, "page unchanged" | Staleness is visible at a glance; a re-check chip appears after 90 days |
| No moment of joy | The drone lifts off the sign when the answer is a real yes | It never fires on Not verified, Prohibited, Permit, or "yes with your permission" |
| Instructions in UI-speak | Ranger voice: "If staff or a sign says closed, it's closed." | Safety lines stay body size, ink colour, and literal |

---

## 3. Palette tokens

All on `:root` in `app/app.css`, read in JS through the `tok()` helper (November brief §4).
Ratios were computed with the WCAG 2.x formula in the mockup page via Playwright.

| Token | Value | Use | Contrast |
|---|---|---|---|
| `--paper` | `#F6EFE1` | sheet, cards, panels, about body | ground |
| `--card` | `#F6EFE1` → `#FFFFFF` in High sun | verdict and place cards | ground |
| `--paper-2` | `#ECE2CD` | authority strip, recesses | ground |
| `--rule` | `#CDBF9F` | hairlines | decorative |
| `--map-0` | `#E9E3D6` | basemap tint target | ground |
| `--map-line` | `#D3C9B5` | contour lines (decorative SVG / CSS only) | decorative |
| `--ink` | `#2A2118` | text, safety copy, your-spot pin, focus ring | 13.81 on paper, 15.80 on white, 12.36 on map |
| `--ink-2` | `#5B4A3A` | secondary text, mono labels. **Never safety copy.** | 7.38 on paper, 6.57 on paper-2 |
| `--board` | `#4A3322` | header board, primary button, borders | |
| `--board-ink` | `#F6EFE1` | lettering on the board | 10.27 on board |
| `--trim` | `#C99A4A` | brass trim, pencil underline, sparks. **Decoration only, never text or a state.** | 2.0 on map (not used for meaning) |
| `--no` | `#A1301C` rust | Prohibited | 6.21 paper · 7.11 white · 5.53 paper-2 · white glyph 7.11 · vs map 5.56 |
| `--cond` | `#7F5300` ochre | Permit needed / conditions | 5.85 paper · 6.69 white · 5.20 paper-2 · white glyph 6.69 · 6.05 on `--cond-wash` |
| `--unk` | `#4B5560` slate | Not verified | 6.63 paper · 7.59 white · 5.90 paper-2 · white glyph 7.59 |
| `--yes` | `#2D6534` pine | Permitted, places you can fly | 6.07 paper · 6.95 white · 5.40 paper-2 · white glyph 6.95 · pin vs map 5.43 |
| `--cond-wash` | `#FBF3DF` | closure / caution box ground | |
| `--air` | `#2E5C99` (unchanged) | LAANC layer only | |

Tags: cream on ink (TREAT AS NO) 13.81; cream on ochre (RE-CHECK DUE) 5.85.

**Greyscale warning.** Pine and slate are 1.09:1 apart in luminance: in greyscale they look the same.
That is allowed only because glyph (✓ vs ?), texture (solid vs stipple), word and the TREAT AS NO tag
all differ. Never remove one of those cues from either state.

**High sun** (`html[data-sun]`, toggled by a labelled "Sun" map button, saved in `localStorage`
inside try/catch, a per-viewer convenience): `--card:#FFFFFF`, `--paper-2:#F3EDE0`, texture alpha 1.0.
Peak body contrast goes from 13.8 to 15.8.

The November `--*-tint` card backgrounds are **dropped**: cards are paper with a 3 px state border, so
Prohibited never reads as a soft pink card.

## 4. Type

System fonts only. No font files, no CDN, no CSP change. Three stacks, two content sizes.

| Token | Stack | Use |
|---|---|---|
| `--sans` | `ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` | All content and safety copy. Rounded on Apple, plain elsewhere. |
| `--sign` | `"Avenir Next Condensed", "Roboto Condensed", "Arial Narrow", system-ui, sans-serif` | Chrome only: wordmark, state word, section heads, tags, badges. Uppercase, `letter-spacing .12–.14em`, 800. |
| `--serif` | `"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif` | Place names only (the "routed lettering"). Never a verdict or safety copy. |
| `--mono` | `ui-monospace, "SF Mono", Menlo, Consolas, monospace` | SOURCE / CHECKED labels, the altitude tape, bearings, the source line on place cards. |

Sizes: `--fs-verdict` 24/28 800 (`.verdict b` only), `--fs-body` 16/24 (content, buttons, safety),
`--fs-small` 13/18 (authority strip, metadata). Chrome labels: state word 15, tags 12, mono labels 11
uppercase (always paired with a 13 px value, and never the only carrier of meaning). The verdict line
moves from 22/700 to 24/800 because it has to win in glare.

## 5. Motifs and iconography

All art is original inline SVG. Nothing traced from an agency sign, an arrowhead or another app.

- **Brand mark**: a trail post with an arrow sign and a small drone perched on top (`#brand` symbol). It
  replaces `icon.svg` and the PNG icons in slice 4.
- **Header board**: `--board` with a faint vertical grain (`repeating-linear-gradient`, white at 2.5%
  alpha, so it stays the flattest thing on screen) and a scalloped bottom edge.
- **Glyphs** ✕ ! ? ✓: SVG paths with slight wobble and round caps, white on a 64 px square state plate.
  The plate carries the state texture inside it (hatch, dash band, stipple, solid).
- **OFF flag** on the Not verified plate: a small tilted paper flag with the word OFF in slate.
- **Texture spine**: a 12 px strip down the left edge of every verdict card that repeats the map
  texture. It's a second non-colour cue that still shows when the plate has scrolled out of view.
- **Posts**: two 4x11 px `--board` posts above each verdict card.
- **Agency strip** (`.v-src`): `--paper-2` band at the foot of the card, mono labels.
- **Pencil underline**: a 2 px `--trim` line drawn under the place name.
- **Arrow-sign badges** for distance (pine arrow, cream number) plus a mono compass bearing ("NW")
  with a small needle, on every place card.
- **Altitude tape**: 0–400 ft ticks on Permitted cards, with a heavy ink stop at the ceiling.
- **Closure caution**: dashed ochre box with an ochre/cream striped left edge, so a closure reads as a
  layer on top of the answer.
- **Coast Range line art** (hills, valley oak, poppies, a launch chevron): only at the top of the
  finder and the empty state. Never on a verdict card.
- **Hiking boot** icon for "Where you can fly"; book-free mono labels for sources.
- **Map**: textures as in the November brief §4.3, with these changes. Pattern stroke alpha goes
  **.55/.6 → .85** (1.0 in High sun). The basemap filter becomes
  `grayscale(1) sepia(.18) brightness(1.03) contrast(.92)` to sit on paper (re-verify state colours over
  real tiles). Launch pins are 30 px pine circles with a cream 3 px ring and a white chevron.
- **Legend chip** (`#legend`), always visible bottom-left over the map: four mini plates plus words
  NO · PERMIT · NOT VERIFIED · YES. Tapping it opens Layers.

Anti-tropes still in force: no gradient hero, no emoji, no stock photo, no marketing copy, no drop
shadows on content (one flat `--float: 0 2px 0 #2A211833` "sign edge" for things over the map), no
pastel feature cards.

---

## 6. Verdict card spec

Markup (keeps every e2e contract):

```html
<section class="vcard v-{no|cond|unk|yes}">
  <div class="spine" aria-hidden="true"></div>
  <div class="vhead">
    <div class="plate" aria-hidden="true"><svg>…glyph…</svg></div>
    <div>
      <div class="word">Prohibited</div>                  <!-- new, visible state word -->
      <div class="verdict v-no"><b>…headline…</b><span>…sentence…</span></div>  <!-- exactly one b + one span -->
    </div>
  </div>
  <h2>Place name <span class="own">Landowner: …</span></h2>
  <p class="safety">…</p>                                  <!-- Not verified only -->
  <dl class="v-src"> SOURCE … · CHECKED … </dl>             <!-- always rendered; `.v-src` class kept -->
</section>
```

Common to all four: `--card` ground; 3 px border in the state colour; radius 8 px; posts above;
12 px texture spine; 64 px plate; state word 15 px `--sign` 800 in the state colour; headline 24/800
`--ink`; sentence 16 `--ink`; place 17 `--serif` 600 with pencil underline and a 13 px owner line;
agency strip always visible, never behind a click. `.v-src` content follows November §5.5, laid out
as `SOURCE {cite ↗}` / `CHECKED {d Mon yyyy} · {n} days ago · page unchanged {auto_checked_on}`.
The "page unchanged" part shows only when `auto_status === "match"`. A `RE-CHECK DUE` chip shows past 90
days.

| State | Plate + texture | Word + extras | Headline (`.verdict b`) | Must never |
|---|---|---|---|---|
| **Prohibited** `v-no` | rust, ✕, 45° hatch; hatched spine | PROHIBITED | `No. …` (engine string, e.g. "No. The landowner prohibits takeoff and landing here.") | Animate past the plain hang; celebrate |
| **Permit needed** `v-cond` | ochre, !, dash band; dashed spine | PERMIT NEEDED | `Only with permission, then up to 400 ft.` | Use pine anywhere |
| **Not verified** `v-unk` | slate, ?, stipple, OFF flag; stippled spine | NOT VERIFIED + `TREAT AS NO` tag (cream on ink) | `Unknown. Don't launch until you confirm.` until slice 4, then `Not verified. Don't launch yet.` | Show green, a ✓, a stamp-like yes, sparks, the altitude tape, or a filled primary "go" button. Strip label reads `NO VERIFIED RULE ON FILE · OWNER …`. **Body-size bold ink line under the place: "Not verified never means allowed."** Actions: Ask the landowner, Find a yes nearby. |
| **Permitted** `v-yes` | pine, ✓, solid; solid spine | PERMITTED + altitude tape 0–400 | `Yes, up to 400 ft.` | Hide closure orders: they render as the striped caution box above the strip |

"Yes with the landowner's permission" stays `v-yes`/`v-cond` per the engine, but the strip is prefixed
`PERMISSION STATED BY YOU, NOT VERIFIED ·` and it **never** gets the celebration.

## 7. The "can fly" moment

Only when the class is `v-yes` **and** the deciding rule is a verified landowner rule (not permission
mode, not night/airport downgrades, which are `v-cond` anyway):

1. The card hangs in as usual (§8).
2. The plate stamps down.
3. At 450 ms the small drone in the card's top-right corner (the brand mark's drone) **lifts 9 px off
   its dashed perch and settles 6 px up**, as if taking off (1.1 s).
4. At the same time four sparks (two brass, two pine, 6 px) drift up and out from the two posts and fade
   (900 ms).
5. The sentence under the card reads in ranger voice: "Good spot. Have a good flight, and check TFRs on the
   day."

It plays once per verdict, never loops and never repeats on re-render of the same spot. Gate it with a JS
flag on the card (`.celebrate` added by the render code), not a CSS selector on `.v-yes`, so the engine
decides. Under reduced motion the drone simply sits in its lifted position and no sparks render.

## 8. Motion spec

Replaces November §4.5 for the verdict; sheet detents, flyTo, Layers slide and switches are unchanged.

| What | Spec |
|---|---|
| Verdict hangs in | Card: `translateY(24px) rotate(-2deg)` → `-2px / +0.6deg` at 65% → rest. **450 ms** `cubic-bezier(.2,.9,.3,1.1)`, `transform-origin: top center` (swings from its posts). Shortened from the 0.7 s draft so the answer is never late. |
| Plate stamp | `scale(1.25) rotate(-8deg)`, opacity 0 → rest, **320 ms** `cubic-bezier(.2,.8,.2,1)`, 120 ms delay. One press, no bounce, no SVG filter. |
| Pencil underline | `background-size: 0 → 100% 2px`, 500 ms ease-out, 350 ms delay. |
| Checked-spot pin | Drops 24 px, 400 ms ease-out. Your-spot accuracy ring pulses twice, then stops. |
| Celebration | §7. `v-yes` + verified only. Once. |
| Checking | Unchanged 2 px bar. A `.prop` spin class on the brand drone's rotors may be used **only** while checking. |
| Never | Loops (apart from the checking bar), bouncing answers, motion on Not verified or Prohibited beyond the shared hang. |
| `prefers-reduced-motion: reduce` | All keyframes live inside `@media (prefers-reduced-motion: no-preference)`, and a global `animation:none; transition:none` guard sits under `reduce`. Cards, plates, underline and drone render in their final state; `flyTo` → `setView`; the checking bar becomes the text "Checking…". The mockup screenshot `phone.png` was taken in reduced-motion mode and reads fully. |

All animations are transform/opacity only (compositor-friendly on mid Android).

## 9. Microcopy voice

A park ranger who likes you: short sentences, plain words, says "no" without hedging, names who decided,
never jokes about safety. Rules: verdict headlines keep their e2e prefixes (`No.` / `Only with` /
`Unknown.` → `Not verified.` / `Yes,`); safety lines are literal; warmth goes in the second sentence,
section heads, empty states, buttons and the celebration line. Never "cleared", "approved", "you're good"
or anything that sounds like an FAA authorisation.

1. **Prohibited headline**: "No. Don't take off or land here."
2. **Prohibited sentence**: "Stanford doesn't allow outside drone flights from or over its lands. The nearest yes is below."
3. **Not verified headline**: "Not verified. Don't launch yet."
4. **Not verified sentence**: "We haven't found a rule we can stand behind for this park. That's not permission. Ask the landowner (below) or read the posted signs."
5. **Not verified safety line**: "Not verified never means allowed."
6. **Closure caution**: "Can close on the day. A State Park Peace Officer can close the field. If staff or a sign says closed, it's closed."
7. **Celebration line**: "Good spot. Have a good flight, and check TFRs on the day."
8. **Finder lead**: "Nearest to your spot (Stanford, 37.43, −122.17). 13 places checked so far, each with its source." / foot: "Distances are straight-line from your spot."
9. **Legend**: "Dotted. Treat as a no." · "Solid. The only solid colour on the map."
10. **Empty / blank land**: "Nothing mapped here. It's probably private land or a street. Ask the owner before you take off."
11. **Location off**: "Location is off for this site. Turn it on in your browser settings, or tap the map."

---

## 10. What stays from the Trailhead structure

- **Hierarchy**: quiet map, loud answer; the answer for *here* is first; "Where you can fly" is the
  second section of every sheet; the authority line is inside the verdict; safety copy is never the
  quietest text; saturation is earned (solid pine = can fly).
- **Layout**: November §5.1–5.3 unchanged (top bar, `.fab` top-right, legend chip bottom-left, sheet
  detents peek/half/full on phone, 400 px right rail on desktop ≥ 760 px).
- **Four cues per state**: glyph + texture + word, colour fourth.
- **Selectors e2e depends on (do not rename or restructure)**: `#sheet`, `#sheet.collapsed`,
  `#sheet .grab`, `#sheet-body`, `#sheet h2` (place name, first h2 in the sheet), `#sheet .muted`
  (owner line: keep a `.muted` class on `.own`), `.verdict` with **exactly one `<b>` and one `<span>`**,
  `#intro-spots li`, `#sheet .spots li`, `#sheet .spots li .badge` (text "Open" / "Members / permit"
  unchanged), `#btn-locate`, `#btn-check-me`, `#btn-finder`, `#btn-over` with `.on`, `#btn-air`,
  `#btn-report`, `#report-send`, `#report-status`, `#btn-plan`, `#plan-body .check`, `#plan-when`,
  `#plan-card`, `#card-body .card-head`, `#search`, `#q`, `#results li`, `#perm`, `#btn-copy-ask`,
  `h3:has-text('Ask the landowner')`, `#wind-now`, `#route-bar`, `#rt-status`, and the
  `#sheet h2:has-text('Where can I fly?')` / `startswith("Outside the ")` / `startswith("Route")` texts.
- **Headline prefixes e2e reads**: `No.`, `No. Class B airspace at 0 ft`, `No. This is airport property`,
  `No. Restriction in effect right now`, `Unknown` (until slice 4 updates the test), `Yes`.
- **Engine and data**: untouched. Every place name, citation and date on screen comes from data.

---

## 11. Implementation plan (four PR-sized slices)

Each slice ships alone, keeps `scripts/e2e.py` green, adds no runtime dependency or third-party
request, and attaches 390x844 + 1440x900 screenshots (normal, reduced motion, High sun) to the PR.

### Slice 1: Tokens, type and the board (CSS only)
Scope: replace `:root` tokens in `app/app.css` with §3; add the font stacks in §4; restyle `header.top`
as the wood board with the scalloped edge; paper sheet, panels and about page; remove old `--bad/--ok`
hexes; `tok()`/`PAL` in `app.js` and `route.js` read the new state tokens. No markup changes.
Acceptance:
- `grep -E '#[0-9a-fA-F]{3,6}' app/app.js app/route.js` finds no colour literals.
- Every text pair in §3 measured in the running page meets its listed ratio (script in the PR).
- No `@font-face`, no new origin; CSP unchanged; `app.css` ≤ 18 KB.
- 390 px: `scrollWidth === 390`; e2e passes unchanged.

### Slice 2: The sign (verdict card + authority strip)
Scope: wrap `.verdict` in `section.vcard` with spine, plate, `.word`, owner line, `.v-src` as a `dl`
with mono labels, age in days, "page unchanged" (from `auto_status`/`auto_checked_on`), RE-CHECK DUE
chip; Not verified gets the OFF flag, TREAT AS NO tag and the safety line; closure caution box;
altitude tape on `v-yes`; hang + stamp + pencil motion with the reduced-motion guard.
Acceptance:
- `.verdict` still has exactly one `<b>` and one `<span>`; all existing e2e checks pass.
- New e2e: on Rinconada (Not verified) the card contains "Not verified never means allowed." and
  "TREAT AS NO", contains no `.v-yes`/pine-coloured element and no ✓ glyph.
- New e2e: `.v-src` is visible (non-zero height, in viewport at peek) on every state reached in the
  test, and contains a date.
- Achromatopsia emulation screenshot: the four cards are distinguishable.
- With `reducedMotion: 'reduce'`, `getAnimations().length === 0` on the sheet.

### Slice 3: Map warmth, legend chip, High sun
Scope: warm basemap filter; Leaflet `CanvasPattern` alphas raised to .85; pine launch pins; always-on
`#legend` chip with mini plates; "Sun" `.fab` button (`aria-pressed`, localStorage in try/catch) that
sets `html[data-sun]` and rebuilds patterns at alpha 1.0; fix the oversized Me icon (16 px).
Acceptance:
- Hatch/stipple stroke vs `--map-0` ≥ 3:1 (non-text contrast), pins vs map ≥ 3:1.
- Toggling Sun changes card ground to `#FFFFFF` and persists across reload; page still renders with
  storage blocked.
- Pattern creation < 2 ms; no new requests; `#btn-over.on` toggle e2e still passes.
- Outdoor check on a real phone at midday noted in the PR (photo of A and C screens).

### Slice 4: Delight and voice (finder, celebration, copy, brand)
Scope: brand mark replaces `icon.svg` and regenerated PNG icons; Coast Range line art on finder/empty
state; place cards get arrow-sign distance, compass bearing and a mono source/checked line; the
`.celebrate` moment gated in JS on verified `v-yes`; ranger copy from §9 for sentences, sections and
empty states; headline "Unknown." → "Not verified. Don't launch yet." with `scripts/e2e.py` `startswith`
checks updated in the same PR.
Acceptance:
- Celebration present on a verified yes (Seacliff or Fort Funston) and absent on Prohibited, Not
  verified, Permit and permission mode (e2e checks `.celebrate` count).
- No animation runs longer than 1.2 s and none loops except the checking bar.
- Every place card shows distance, bearing, source and checked date from `data.js`; "Straight-line"
  reference point is stated.
- Copy review: no "cleared", "approved" or FAA-sounding wording; all safety lines are 16 px `--ink`.
- e2e fully green with the updated headline prefix.

## 12. Open risks

1. Paper ground lowers peak contrast (13.8 vs 17.7 on white). Mitigated by High sun; test outdoors.
2. Pine/slate luminance is 1.09:1; any future change that drops the glyph, texture or tag from either
   breaks the greyscale rule.
3. `--sign` and `ui-rounded` fall back to plain system-ui on Android/Windows; the design must still hold
   there (check on a Pixel). A self-hosted condensed font is a later option, not in scope.
4. Wobbly glyphs and the swing must stay subtle or the verdict starts to look unofficial. The agency
   strip is what earns trust; never shrink it.
5. Mockup "Permit needed" park and citation are placeholders; all other names, citations and dates are
   from `app/data.js` (verified 29 Oct 2026, auto-checked 24 Nov 2026).

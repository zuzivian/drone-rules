# Can I launch here? Redesign brief (2026-11)

Status: proposed. The owner's verdict on the current design is "horrible", and every line of the
code was written by agents. This brief starts from first principles and is the spec for the six
redesign issues in the appendix. The implementer can't see the live site, so every value they need
is written down here. Where this brief and the code disagree, the brief wins. Where the brief says
nothing, keep what the code does now. **The rules engine is not part of the redesign.** `statusOf`,
`verdict`, `decide`, `airCheck`, `route-core.js` and the build scripts keep their logic. This is a
redesign of how answers are shown, not of what the answers are.

Inputs: the live-site teardown of 17 Nov 2026 (desktop 1440x900, phone 390x844), a read of
`app/`, `scripts/e2e.py`, `scripts/build.py`, `vercel.json`, `docs/route-spec.json`, `NOTES.md`
and `docs/summary.md`.

---

## 1. Purpose and user

**Who opens this.** A drone pilot standing at the edge of a park, a beach or a parking lot in the
Bay Area, with the drone in the bag and the phone in one hand. Sometimes it's someone the night
before, picking where to go on Saturday. The phone is outdoors, in sun glare, often on a slow
connection or none at all. The pilot is about to do something that can get them a ticket. They
want an answer they can trust and a source they could show a ranger.

**What they don't want.** An airspace app. B4UFLY, Aloft and Airspace Link already answer "can I
fly in this airspace", for free. This product's edge is the other half, which none of them cover:
*does the landowner let me take off and land here, and if not, where is the nearest place that
does?* The data says the honest answer is usually "no" or "we don't know" (6,519 prohibited areas,
5,879 not verified, 13 places you can fly). So the second half of that question matters more than
the first.

**The one job of the product:** give a verdict for the spot I'm standing on, with its source and
date, then show me the nearest place I *can* fly.

**The first 10 seconds**, specified:

| Second | What happens |
|---|---|
| 0 | The page opens. The map is quiet: a grey basemap, restrictions drawn in texture, not loud fills. The only saturated marks are the pins for places you can fly. |
| 0–1 | If the browser has already granted location (`navigator.permissions.query({name:"geolocation"})` returns `granted`), the app checks your spot straight away with no tap. Otherwise the sheet's one primary button, **Check where I am**, is the most visible thing on screen. |
| 1–3 | The verdict card slides up. It has a glyph, a one-line answer, the place name, and the source with its last-checked date. |
| 3–10 | Under the card, **Where you can fly**, nearest to you: the closest two places as cards, each with distance from *you* and a Directions link. |

Everything on the first screen serves the verdict or the nearest legal spot. Everything else goes
one swipe down or behind the Layers button.

---

## 2. Teardown of the current site

**The map says "everything is banned".** Prohibited areas are filled `#d92d20` at 25% opacity,
and FAA 0 ft cells add a dark-red tint around every airport. At zoom 11 the whole Peninsula and
East Bay read as one red sheet. That's technically true and useless: the user can't tell a park
that bans drones from airspace near SFO, and the green "allowed" fills are too rare to notice.
"Not verified" is a 6% grey fill with a dashed line. At a glance it looks like nothing is there,
which is the one reading it must never have.

**Two primary buttons fight.** "◎ Check my spot" and a green "Where can I fly?" are the same size,
side by side in the header. The sheet then repeats "See all places you can fly" as a blue primary
button, next to "Plan a route". That's three competing primary actions before the user has
checked a single spot.

**The header is three rows tall on a phone.** Title plus pilot toggle, then search, then the two
buttons: about 160 px of chrome before any map. The floating buttons had to be shrunk and the
sheet capped (`calc(100dvh - … - 372px)`) so they don't overlap.

**Unlabeled controls.** The left edge has four floating buttons: ◎, ✈︎, a word fragment "Over",
and "?". Nobody can decode "Over" without tapping it. Leaflet's +/− zoom sits bottom-left in a
different style. The legend is hidden behind "?".

**The Recreational | Part 107 toggle is unexplained.** Nothing says what changes when you flip
it. (It changes the airspace guidance and the request email. Landowner rules are the same.)

**The verdict is a coloured slab.** White text on a solid red, orange, grey or green block. The
source and verified date are buried in a collapsed `<details>` several rows down. The legal-safety
sentence ("Gray means we haven't verified the rule, which never means it's allowed") is 13 px
grey, the quietest text on the page.

**Distances have no reference point.** "7.5 mi" from what? The home list measures from a
hard-coded point (37.62, −122.22) in the Bay, and the finder from "you, your pin or the map
centre", but the rows don't say which.

**About is a different website.** White page, system font, a bare blue "← Back to the map" link,
and boxed cards with drop shadows. No header and no shared style.

**No designed motion.** Sheet content swaps instantly, toggles snap, and the sheet only collapses
on a tap.

**Leftovers.** `index.html` loads `data.js` (251 KB) that nothing on the map page reads. It's
there only for the old `list.html`. `list.html` is the October Peninsula prototype ("Peninsula
beta", point-plus-radius places), and it disagrees with the map. The manifest still says "Palo
Alto area". The attribution line crams four sources at unreadable size.

**What's worth keeping**, without change to behaviour: the combined verdict and its precedence,
the `statusOf` safety gates (low confidence, 180-day expiry and seasonal closure all mean Not
verified or Prohibited), the build gate, permission mode, Ask the landowner, live TFRs that say
when they couldn't be checked, the near-boundary and GPS-accuracy warnings, offline caching, route
mode's checks, the report loop and the privacy posture.

---

## 3. Concept: the Trailhead

**One direction: a trailhead sign for wherever you're standing.**

A good trailhead sign answers exactly this product's question. At the place you stand, it says
what's allowed in a pictogram plus one line, and it names the authority that posted it. It doesn't
show you a map of every restriction in the county. It tells you about *here*, and it points to
where you can go instead. So the product has two layers:

1. **A quiet map.** The basemap is greyscale. Restrictions are drawn in *texture*, not loud
   colour: hatching for "no", stipple for "unknown", dashes for "with conditions". Saturation is
   rationed. The only bright, solid marks on the map are places you can fly and the spot you
   checked. Zoomed out, the Bay looks textured and grey, with a few clear teal launch pins: *here
   are your options*.
2. **A loud answer.** The verdict card is the sign. It has a square glyph plate (✕ ! ? ✓), one
   bold line, the place, and under it the authority line: the citation and the date it was last
   checked. A sign without its authority is graffiti, and a verdict without its source is too.

Why this and not the alternatives:

| Option | Verdict |
|---|---|
| **Keep the map, recolour it** (softer red, real legend) | Cut. Halving the red still paints 6,519 polygons in the warning colour. The problem is that saturation is spent on the most common state. |
| **List-first, map second** (AllTrails style) | Cut as the main view. A pilot standing in a field needs "here", and the map is how you say "here" without typing. The AllTrails idea we *keep* is the place card. |
| **Airspace-app clone** (Aloft style, airspace layers first) | Cut. That's B4UFLY's job, and it's free. We keep Aloft's verdict-card pattern and hand off to Aloft with a link. |
| **Trailhead: quiet map, loud answer** | **Chosen.** Texture tells "no", "unknown" and "with conditions" apart without colour and without shouting. The answer for *here* gets the visual weight, and the places you *can* fly are the only bright things on the map. |

Rules that follow from the concept:

- **Saturation is earned.** A solid, saturated fill means "you can fly here". Nothing else on the
  map is solid and saturated.
- **Every state has three cues:** a glyph, a texture and a word. Colour is the fourth cue, never
  the only one. Under achromatopsia (no colour vision at all) the four states must still be told
  apart.
- **The authority line is part of the answer.** The source and last-checked date are in the
  verdict card, never behind a click.
- **Safety copy is never the quietest text.** It is body size in ink colour.
- Anti-tropes, as rules: no gradient hero, no emoji, no illustration, no stock drone photo, no
  marketing copy, no drop shadows on content (the one shadow token is for things floating over the
  map), and no rounded pastel "feature cards".

---

## 4. Design system tokens

All tokens are CSS custom properties on `:root` at the top of `app/app.css`. `about.html` links
`app.css` too, so both pages share one system and no new file is added. JS that styles Leaflet
layers reads tokens through one helper, `const tok = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim()`,
called once at startup into a `PAL` object. There are no hex literals in `app.js` or `route.js`
after issue 2.

### 4.1 Type

- **One family: the system UI stack**, which costs zero bytes and needs no new origin (the CSP has
  no font source, and adding Google Fonts would break it):
  `--font: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;`
- Numbers (distances, feet, times) use `font-variant-numeric: tabular-nums`.

| Token | Size / line | Weight | Use |
|---|---|---|---|
| `--fs-verdict` | 22 / 28 | 700 | The verdict line only. It's the single display size. |
| `--fs-body` | 16 / 24 | 400, 600 | All content: place names, check rows, safety copy, buttons, inputs (16 px also stops iOS zooming on focus). |
| `--fs-small` | 13 / 18 | 400, 600 | Metadata: authority line, distances' "straight line", chip text, legend, and chrome labels (uppercase, `letter-spacing: .06em`, 600). |

So content uses exactly two sizes, 16 and 13, and the verdict line is the only exception. Delete
11, 12, 14, 15, 17 and 18 px from the CSS. `.sheet h2` (place name) is `--fs-body` 600.
Section heads (`.sheet h3`) are `--fs-small` uppercase, in `--ink-2`.

### 4.2 Colour

Each colour has one meaning. Red means *no*, ochre means *only with conditions*, slate means *not
verified*, and teal means *yes*. Ink is the UI accent. Blue appears only on the optional LAANC
layer.

| Token | Value | Meaning / use | On white | On `--sunk` |
|---|---|---|---|---|
| `--ink` | `#15191E` | text, primary button, top bar, your-spot pin, focus ring | 17.7 | 16.0 |
| `--ink-2` | `#4B5561` | secondary text and section heads. **Never** safety copy. | 7.6 | 6.9 |
| `--bg` | `#FFFFFF` | sheet, panels, about page body | | |
| `--sunk` | `#F3F4F1` | check-row background, about page band | | |
| `--line` | `#DADDE1` | hairlines | | |
| `--no` | `#B42318` | prohibited, no-fly airspace, no fly-over | 6.6 | 6.0 |
| `--cond` | `#965A00` | permit, membership or condition needed | 5.6 | 5.1 |
| `--unk` | `#56606D` | not verified | 6.4 | 5.8 |
| `--yes` | `#00766B` | allowed by the landowner, open place to fly | 5.5 | 5.0 |
| `--air` | `#2E5C99` | LAANC ceiling grid (optional layer) | 6.8 | 6.1 |
| `--no-tint` `--cond-tint` `--unk-tint` `--yes-tint` | `#FCEDEB` `#FBF1DF` `#EEF0F2` `#E2F3F0` | verdict card background, one per state | | |

Contrast was computed with the WCAG formula. Each state colour on its own tint is ≥ 4.8:1, and ink
on any tint is ≥ 15:1. The chrome on the top bar (`#FFFFFF` on `--ink`) is 17.7:1, and the muted
chrome `#AEB6BF` on `--ink` is 8.6:1. All text pairs pass AA.

**Why teal and not green for "yes":** red and green collapse for about 1 in 12 men. Teal
(`#00766B`) stays apart from red under deuteranopia and protanopia, and the textures carry the
difference anyway. The four state colours have nearly the same luminance (5.5–6.6:1 on white), so
**in greyscale they look identical. That's why glyph, texture and word are required.**

### 4.3 Map symbology (the core of the redesign)

Leaflet 1.9.4's canvas renderer sets `ctx.fillStyle = options.fillColor`, so a `CanvasPattern`
works as `fillColor` with no plugin. Build the patterns once at startup on a small offscreen
canvas (`document.createElement("canvas")`), and use device-pixel-ratio-aware tiles so hatch lines
stay crisp.

| State | Glyph | Map drawing | Legend label |
|---|---|---|---|
| **Prohibited** (landowner bans takeoff/landing; airport property) | ✕ | `--no` 45° hatch: 1.5 px lines every 7 px, pattern alpha .55. Outline 1.5 px `--no`, opacity .8. **No solid fill.** | Can't take off or land |
| **No-fly airspace** (FAA 0 ft cells, national-security areas, live TFRs, stadium TFR) | ✕ | `--no` 1.5 px solid outline, fill `--no` at .06. 0 ft cells keep their grid squares, so they read as airspace, not land. Live and stadium TFRs use a `6 4` dash. | No-fly airspace |
| **Permit or membership needed** | ! | Outline 2 px `--cond`, dash `8 4`, fill `--cond` at .10. | Only with a permit or membership |
| **Not verified** | ? | Stipple: 1.6 px `--unk` dots on an 8 px grid, alpha .6. Outline 1 px `--unk`, dash `1 4`, round caps. | Not verified: never means allowed |
| **Allowed by the landowner** | ✓ | Solid fill `--yes` at .30, outline 2 px `--yes`. It's the only solid saturated fill. | Allowed by the landowner |
| **Place you can fly** (spot pin) | ↑ | A 30 px circle. Open: filled `--yes`, white launch chevron. Members or permit: white fill, 2.5 px `--cond` ring, `--cond` chevron. 44 px hit area. | Place you can fly |
| **No fly-over** (Layers switch, off by default) | | `--no` 2.5 px dotted outline (`1 6`, round caps). No fill. | No flying over |
| **LAANC ceilings** (Layers switch, off by default) | | Cells outlined `--air` .5 px at .45. Ceiling numbers at zoom ≥ 14 in 13 px 600 `--air` with a white halo. No fill tint. | LAANC ceiling (ft) |
| **Blank** (nothing mapped) | | Basemap only. | Nothing mapped: private land or street. Ask the owner. |
| **Your spot** | | 10 px `--ink` dot, 3 px white ring. GPS accuracy circle `--ink` at .08 fill, 1 px outline. | |

The basemap filter becomes `grayscale(1) brightness(1.03) contrast(.9)`, so no basemap colour
competes with the four states. Route legs (`route.js` `LEGCOL`) use the same four tokens, and
dragging uses `--ink`. Route-leg dashes stay as they are.

### 4.4 Spacing, radii, lines, elevation

- Spacing scale, 4 px base: `--s1 4px; --s2 8px; --s3 12px; --s4 16px; --s5 24px; --s6 32px`.
  Use only these. The sheet gutter is `--s4`.
- Radii: `--r1: 4px` for buttons, inputs, chips and glyph plates. `--r2: 12px` is for the sheet's
  top corners and the Layers panel only. Delete the 999 px pills, except `.badge`, which becomes
  `--r1`.
- Lines: 1 px `--line` hairlines separate rows and sections. There are no boxed sections.
- Elevation: one token, `--lift: 0 1px 0 var(--line), 0 6px 20px rgba(21,25,30,.14)`. It's only
  for surfaces that float over the map (sheet, Layers panel, legend chip, search results). Dialogs
  use a scrim, not a shadow.
- Hit targets: at least 44x44 px everywhere, including legend entries and Layers switches.

### 4.5 Motion

Motion explains where things came from. Nothing bounces and nothing loops, except the "checking"
bar.

| What | Spec |
|---|---|
| Sheet detents | Three heights: **peek** (top of the verdict card fully visible: `176px + env(safe-area-inset-bottom)`), **half** (`52dvh`), **full** (`100dvh` minus the top bar and 8 px). You can drag the handle, or tap it to toggle peek ↔ half. Snap with `transition: height 240ms cubic-bezier(.2,.8,.2,1)`. `.collapsed` stays the class for peek, because e2e uses it. |
| Verdict arrives | The old content fades out over 80 ms. The new card fades in and rises 8 px over 180 ms `ease-out`. The check rows appear with the card, with no stagger. |
| Map on a check | If the spot is off-screen or zoom < 15: `map.flyTo(…, 16, { duration: .5 })`. Otherwise `panInside` with padding for the sheet. Finder: `flyToBounds` at .6 s. |
| Your-spot pin | Scales .6 → 1 over 160 ms. The accuracy circle fades in over 200 ms. |
| Checking | A 2 px indeterminate bar along the sheet's top edge, `--ink` at 40%, on a 1.2 s loop, only while tiles load. No spinner. |
| Layers panel | Slides in from the right edge over 200 ms `ease-out`. It closes on Escape, on the close button, or on a map tap. |
| Switches and segmented controls | The thumb or selection slides over 120 ms. |
| `prefers-reduced-motion: reduce` | Every transition is 0 ms. `flyTo` becomes `setView`. The checking bar becomes static text, "Checking…". Route `leg-flash` runs once instead of three times. |

---

## 5. Layout

### 5.1 Phone, home (390x844, location not yet granted)

```
┌──────────────────────────────────┐
│ [◉] Can I launch?   [ Search ⌕ ] │  top bar, --ink, 48px + safe area
│ BAY AREA BETA    FLYING AS REC|107 ⓘ │  row 2, 32px, --fs-small uppercase
├──────────────────────────────────┤
│ (grey basemap, hatched and       │
│  stippled areas, teal pins)  [◎] │  .fab, top-right: Locate,
│                              [≡] │  then "Layers" (icon + LAYERS label)
│ ┌Legend──────────────┐           │  legend chip, bottom-left, above sheet
│ │✕ No  ! Permit  ? Not verified  ✓ Yes ▸│
├──────────────────────────────────┤
│ ───                              │  sheet, peek detent
│ [ ◎  Check where I am          ] │  primary: --ink, 48px, full width (#btn-check-me)
│ or tap any spot on the map.      │  --fs-body, --ink
│ WHERE YOU CAN FLY · NEAREST TO   │
│ THE MAP CENTRE                   │  (half detent and below)
│ ▌Open  Fort Funston       12 mi  │  place cards (#intro-spots)
│ ▌Members  SF Drone School  9 mi  │
│ See all 13 places →  (#btn-finder)│
│ Stippled grey means we haven't   │  safety line: --fs-body, --ink
│ verified the rule. That never    │
│ means allowed.                   │
│ Not legal advice. Follow posted  │
│ signs. About and sources →       │
└──────────────────────────────────┘
```

### 5.2 Phone, verdict (after a check)

```
├──────────────────────────────────┤
│ ───                              │
│ ┌──┐ No. The landowner prohibits │  .vcard: --no-tint bg, 4px --no left rule
│ │✕ │ takeoff and landing here.   │  glyph plate 40x40, --no, white glyph
│ └──┘ Find a spot below.          │  .verdict b (--fs-verdict) + span (--fs-body)
│ Rinconada Park · City of Palo Alto│  h2 (--fs-body 600) + owner line
│ SOURCE  PAMC 22.04 ↗ · CHECKED 29 OCT 2026 │ .v-src, --fs-small, always visible
├──────────────────────────────────┤  ← peek ends here
│ ✕ Take off / land: Prohibited    │  .checks rows, --sunk bg, glyph plates 24px
│ ? Fly over: not verified         │
│ ✓ Airspace: no FAA grid here     │
│   Answering for recreational     │  pilot-mode note, --fs-small + "Change"
│   flyers · Change                │
│ ✓ Live TFRs: none here           │
│ ✓ Daylight until 4:58 pm         │
│ ✓ Wind now: 6 mph, gusts 11      │
│ ASK THE LANDOWNER (unk/permit only)│
│ WHERE YOU CAN FLY · NEAREST TO   │
│ THIS SPOT                        │
│ ▌Open  Fort Funston   21 mi      │
│ [Plan for later] [Plan a route] [Share] │ secondary row: outline buttons
│ Rule details and source ▸        │  <details>, open unless Not verified
│ Wrong? Report it · Open in Aloft ↗│
│ Not legal advice. Follow posted  │  --fs-body, --ink
│ signs.                           │
└──────────────────────────────────┘
```

### 5.3 Desktop (≥ 760 px)

Same structure. The sheet becomes a right rail, 400 px wide, 12 px from the edges, full height
below the top bar, with no peek detent. The top bar is one row: wordmark, search (360 px), "Bay
Area beta", and "Flying as". `.fab` sits top-right of the map, left of the rail, and adds Zoom
+/− (they're hidden below 760 px, where people pinch). The legend chip sits bottom-left.

### 5.4 Components

| Component | Element / id (keep the ids: e2e uses them) | Notes |
|---|---|---|
| Top bar | `header.top` | Wordmark: the existing icon at 24 px plus "Can I launch?" (`--fs-body` 700). Search `#search` / `#q` / `#results` unchanged. Row 2: "BAY AREA BETA" and the pilot control. |
| Pilot control | `.seg` with `button[data-pilot]`, `aria-pressed` | Labelled `FLYING AS`, buttons `Rec` and `Part 107`. `ⓘ` opens a popover: "Recreational: you fly only for fun and passed TRUST. Part 107: you hold an FAA Remote Pilot Certificate, which any paid or work flight needs. This changes the airspace advice only. Landowner rules are the same for both." |
| Map controls | `.fab` holding `#btn-locate` (aria-label "Check where I am") and `#btn-layers` (icon + visible `LAYERS` label) | It moves to the top-right. `#btn-air`, `#btn-over` and `#btn-legend` leave the stack. |
| Layers panel | `aside#layers`, `role="dialog"`, `aria-label="Map layers"` | Contains the full legend (same rows as §4.3, with swatches drawn by the same pattern code), then two switches: `#btn-air` "LAANC ceilings (FAA grid)" and `#btn-over` "No-fly-over areas". The switches are `role="switch"` + `aria-checked`, **and keep the `.on` class** (e2e checks `#btn-over.on`). "Landowner rules" and "Places you can fly" are always on and listed without switches. A rules layer you can switch off would make the map look open. |
| Legend chip | `#legend` (now always visible) | One row: ✕ No · ! Permit · ? Not verified · ✓ Yes. Tapping it opens the Layers panel. At zoom < 11 it reads "Zoom in to see park rules" (this replaces `#zoom-hint`). |
| Verdict card | `section.vcard` wrapping `.verdict.v-{no,cond,unk,yes}` | **`.verdict` keeps exactly one `<b>` and one `<span>`** (e2e reads both in strict mode). The glyph plate is `.verdict::before`, by class. The authority line is `<p class="v-src">`, *outside* `.verdict` and inside `.vcard`. |
| Check rows | `.checks` > `.check` | They keep their markup. `.ic` becomes a 24 px square plate with `--r1`. Row titles are `--fs-body` 600 and row text `--fs-body` 400 `--ink`. |
| Place card | `ul.spots > li` | A 4 px left rule in the state colour, then `.badge` ("Open" / "Members / permit", **text unchanged**), name 600, one condition line (`--fs-small`), distance right-aligned (`--fs-body` tabular), and "Show on map" and "Directions ↗" links. Hairlines between cards, no boxes. |
| Primary action | `#btn-check-me` | The only filled `--ink` button on the home sheet. After a check, there is no filled button in the sheet at all: the secondary row is outlined. |
| Secondary actions | `#btn-plan` "Plan for later", `#btn-route` "Plan a route", `#btn-share` "Share" | Outline buttons, `--fs-body`, 44 px. |
| Footer links | `#btn-report` "Wrong? Report it", Open in Aloft, About | Text links. `#btn-offer` leaves the verdict (see §6). |

### 5.5 The authority line (`.v-src`)

It's always rendered, and it's always one line that may wrap. It names the source of **the factor
that decided the verdict**:

| Deciding factor | Text |
|---|---|
| Federal restriction or live TFR (`cautions[0]`, severity no) | `SOURCE  {caution.name} ↗` linking `caution.source_url` |
| FAA 0 ft cell | `SOURCE  FAA UAS Facility Map, effective {MAP.meta.faa_effective[0]}` linking `about.html#sources` |
| Airport property | `SOURCE  OpenStreetMap airport outline · airport rules apply` |
| Landowner rule with a source | `SOURCE  {r.section_cite} ↗ · CHECKED {lastChecked(r), as "29 Oct 2026"}`, plus a `Re-check due` chip when it's stale (> 90 days) |
| Not verified, with an owner on file | `NO VERIFIED RULE ON FILE · OWNER {top.owner}` |
| Nothing mapped | `NO PARK OR CAMPUS MAPPED HERE · ASK THE PROPERTY OWNER` |
| Permission mode | Prefixed `PERMISSION STATED BY YOU, NOT VERIFIED ·` |

The full quote, permit path, history and boundary source stay in "Rule details and source".

### 5.6 States

| State | Sheet | Map |
|---|---|---|
| **Home, location unknown** | §5.1. Distances say `NEAREST TO THE MAP CENTRE`. | Quiet map, pins |
| **Home, location already granted** | Auto-check on load, then the verdict (§5.2). Never prompt for location on load. | flyTo your spot |
| **Checking** | Checking bar plus `Checking this spot…` (text unchanged) | Pin drops at once |
| **Prohibited** (`v-no`) | `--no` card, ✕ | |
| **With conditions** (`v-cond`) | `--cond` card, ! (permit needed, night, near a non-towered airport) | |
| **Not verified** (`v-unk`) | `--unk` card, ?, headline **`Not verified. Don't launch until you confirm.`** (was "Unknown."). Ask the landowner follows straight after the check rows. | |
| **Allowed** (`v-yes`) | `--yes` card, ✓ | |
| **Outside the nine counties** | h2 `Outside the Bay Area beta` (unchanged) plus nearest places `NEAREST TO THIS SPOT` | |
| **Finder** | h2 `Where can I fly?` (unchanged), filters as chips, all places, `NEAREST TO YOU / THIS SPOT / THE MAP CENTRE`, `Straight-line distance.` | flyToBounds nearest 3 |
| **Offline** | Top bar row 2 swaps `BAY AREA BETA` for `OFFLINE · RULES FROM {MAP.meta.osm_fetched}`. The TFR row already says it couldn't check, and that stays a `?`, never a ✓. | Cached tiles |
| **Live TFR feed down** | Unchanged logic: TFR row `?`, "Live TFRs: couldn't check". | |
| **Location denied or failed** | An inline line under the primary button (replacing `alert()`): `Location is off for this site. Turn it on in your browser settings, or tap the map.` | |

### 5.7 Accessibility

- Remove `aria-live` from the whole `#sheet`. A visually hidden `#announce` (`role="status"`)
  gets one sentence per check: `"{headline} {place name}."`
- The verdict glyph is decorative (`::before`), because the headline already starts with "No.",
  "Not verified.", "Only with…" or "Yes,". Check-row glyph plates get `aria-hidden="true"`.
- The Layers button gets `aria-expanded` and `aria-controls="layers"`. Focus moves into the panel
  when it opens and back to the button when it closes.
- Focus ring: `outline: 2px solid var(--ink); outline-offset: 2px`. On the ink top bar, use
  `#FFFFFF`.
- Text at 200% zoom: the sheet scrolls, the top bar's row 2 wraps, and nothing truncates the
  verdict.
- Colour-blind check: screenshots under Chrome DevTools' Rendering → Emulate vision deficiencies
  (protanopia, deuteranopia, achromatopsia). All four states must be distinguishable on the map
  and in the card.

### 5.8 Performance budget

| Metric | Budget |
|---|---|
| Scripts on `index.html` | Drop `data.js` (−251 KB raw). Nothing on the map page reads `window.PLACES`. |
| `app.css` | ≤ 26 KB raw (was 18 KB; 22 KB for the Trailhead Warm sign card in slice 2, 26 KB for slice 4: brand, place cards, celebration; whole redesign kept under +10 KB gzip first load vs pre-slice-1) |
| Web fonts | None |
| Third-party origins | Unchanged: OSM tiles, Nominatim and Open-Meteo, exactly as in the CSP. The Vercel analytics script is same-origin. |
| Pattern creation | Once at startup, 4 patterns, < 2 ms |
| Tap → verdict with tiles cached | ≤ 150 ms scripting on an iPhone 13 emulation |

---

## 6. Features: keep, merge, cut

| Feature | Decision | Reason |
|---|---|---|
| **Point verdict** | **Keep, make it the product** | It's the one job. Its logic is unchanged and its presentation is redone (§5.2, §5.5). |
| **"Where can I fly?" finder** | **Merge into the sheet** | It stops being a second header CTA. "Where you can fly" is the second section of every sheet state, and "See all 13 places" (`#btn-finder`) opens the full finder with filters. This answers the second half of the job without a competing button. |
| **List view (`list.html`)** | **Cut** | It's the October Peninsula prototype: point-plus-radius places, an older data shape, and a header that says "Peninsula beta". It disagrees with the map and doubles maintenance. Its no-map use case (browse places) is the finder's job now. Add a `/list.html → /` redirect in `vercel.json` (the `redirects` key, which doesn't touch the CSP) and remove it from `sw.js` `SHELL`. **`scripts/build.py` stays exactly as it is**: it's the rules gate, and `app/data.js` is still its output. Only the `<script src="data.js">` tag and the SHELL entry go. |
| **Route mode** | **Keep, demote** | It's a second product (1,700 lines, 29 unit tests, 51 e2e checks). It's useful to Part 107 pilots, but it isn't the first-10-seconds job. It leaves the home sheet. Entry is "Plan a route" (`#btn-route`) in a verdict's secondary row, and `#route=` links keep working. `route-core.js` is untouched. `route.js` changes colours only. |
| **Flight plan + flight card** | **Merge** | "Plan a flight" becomes **Plan for later** (`#btn-plan`): the same `plan.js` dialog (time-aware verdict, forecast, game windows), restyled, ending in the flight card. The card keeps its print and share and its `?card=1` deep link. |
| **"Over" button** | **Cut the button, keep the feature** | Every verdict already lists no-fly-over areas within 400 m. The map layer becomes the labelled switch "No-fly-over areas" in the Layers panel (`#btn-over`, `.on` kept). |
| **✈︎ FAA grid button** | **Move** | It becomes the switch "LAANC ceilings (FAA grid)" (`#btn-air`) in the Layers panel, off by default as now. 0 ft cells are always drawn, as now. |
| **"?" legend button** | **Cut** | It's replaced by the always-visible legend chip and the legend inside the Layers panel. |
| **Rec / Part 107 toggle** | **Keep, explain** | It changes real guidance: LAANC wording, 0 ft advice, DroneZone, and the request email. It gets a label ("Flying as"), an ⓘ explainer, and a note in the Airspace row saying which mode it answered for, with a Change link. |
| **Offline** | **Keep, surface** | It's a field tool, and the service worker already works. Add the offline indicator (§5.6). The TFR row's "couldn't check" stays a `?`. |
| **Pilot reports** | **Keep, quieter entry** | This is the trust loop. "Report a problem" becomes the footer link "Wrong? Report it". The dialog is restyled and its content is unchanged. |
| **"Offer a launch spot" button** | **Cut from the verdict** | It's already a radio option in the report dialog. It stays as a link in the finder footer, where landowners actually look. |
| **Ask the landowner, permission checkbox** | **Keep** | This is the path from "Not verified" to "yes". |
| **Plan a route on the home sheet** | **Cut** | It was a second action before any check. |
| **Leaflet +/− zoom** | **Phone: cut. Desktop: move into `.fab`.** | People pinch on phones, and the control clashed with the custom controls. |
| **Attribution line** | **Trim** | `© OpenStreetMap` stays on the map (the OSM tile policy requires it), plus a "Sources" link to `about.html#sources`, where CPAD and the FAA are credited. |
| **Bay Area beta pill** | **Restyle** | It becomes text in top bar row 2. |
| **Blue accent `#1849a9`** | **Cut** | Ink is the accent. Blue only means LAANC. |

---

## 7. The about page

`about.html` links `app.css` and uses the same top bar (wordmark plus a "← Map" text button in
place of the search). Content sits in a 640 px column, with hairline-separated sections instead of
shadowed cards. All text is `--fs-body` / `--fs-small`. Sections, with anchors:
`#read` How to read an answer (it reuses the legend rows and glyph plates from §4.3, so the about
page and the map can't drift apart), `#sources`, `#privacy`, `#legal` Not legal advice (body size,
ink, **not muted**, and the "[not yet reviewed by a lawyer]" note stays visible), `#current` How we
keep it current, and `#report` Found a mistake. The copy is unchanged except: "Unknown" becomes
"Not verified", the list view is no longer mentioned, and the "Over" button is renamed "No-fly-over
areas switch in Layers". The manifest `description` becomes "Bay Area drone takeoff and landing
rules, with citations." and `theme_color` / `background_color` become `#15191E`.

---

## 8. Hard constraints (each issue's PR must keep all of these)

1. **Legal safety.** Every verdict shows its authority line (§5.5) with a source and a
   last-checked date, or says plainly that there's no verified rule. "Not verified" never uses
   `--yes`, ✓, a solid fill, or the words "Open" or "allowed". Blank map is labelled in the legend
   as "Nothing mapped: private land or street. Ask the owner." Safety copy (not legal advice,
   follow posted signs, check tfr.faa.gov, "never means allowed") is `--fs-body` in `--ink`. It
   is never `--fs-small`, never `--ink-2`, and never removed. Permission mode keeps saying it's
   based on what you told us.
2. **No logic changes** to `statusOf`, `verdict`, `decide`, `airCheck`, `checkNow`'s precedence,
   `route-core.js` or `plan.js`'s checks. The only wording change to a verdict is "Unknown." →
   "Not verified." (issue 3), updated in `scripts/e2e.py` in the same PR.
3. **Stack.** No framework, no build step, no npm dependencies for the front end. Vendored Leaflet
   1.9.4 stays and no plugins are added. Plain `<script src>` files.
4. **`vercel.json`.** The CSP string is byte-for-byte unchanged: no new origins, no font source,
   no CDN. `Permissions-Policy` keeps `geolocation=(self)`. The only allowed edit is adding a
   `redirects` entry for `/list.html` (issue 4).
5. **Gates.** `python3 scripts/build.py` passes (the "no status without source and verified_on"
   rule is untouched). `npm test` (route-core) is green. `scripts/e2e.py` prints `ALL PASS`.
   Selectors are kept where §5.4 says so. Where an assertion has to change, it changes in the same
   PR and keeps or strengthens its safety meaning. No assertion is deleted to make a PR pass.
6. **Service worker.** Any file added or removed under `app/` is reflected in `sw.js` `SHELL`, and
   `VERSION` is recomputed with the `build_map.py` hash formula.
7. **Mobile-first.** Design and test at 390x844 and 375x667 first. Desktop is the adaptation.
8. **Privacy.** There are no new network calls. The auto-check on load uses only a location
   permission the user already granted, and usage events keep their 2 dp rounding.
9. **No personal data** is added to the code, the copy or the docs.

---

## 9. Delivery plan

The work ships as six issues, in this order. Each one is a single coding-agent PR that leaves
`build.py`, `npm test` and `e2e.py` green. The full issue texts are in the appendix.

1. Foundation: tokens, type scale, top bar and pilot explainer.
2. Map symbology: textures, on-map legend and a labelled Layers panel.
3. Verdict card: answer first, authority line, safety copy at full volume.
4. Where you can fly: place cards, one primary action, auto-check, cut the list view.
5. Branded about page and restyled dialogs.
6. Motion, states and the accessibility/performance pass.

Out of scope: new data, new rules, unifying route mode's verdict words ("Don't fly", "Not
confirmed", "Looks good") with the point verdict (`route-core` tests assert them, so that's a
separate issue), dark mode (it would need a dark tile origin, which the CSP doesn't allow), and any
backend change.

---

## Appendix: issue texts

### Issue 1. Foundation: tokens, type scale, top bar and pilot explainer

**Scope.** Add the token set (§4.1, §4.2, §4.4) at the top of `app/app.css` and rewrite the
existing rules to use it. Delete every font size other than 22, 16 and 13, and the blue accent.
Rebuild `header.top` as the two-row bar in §5.1: wordmark, search, then "BAY AREA BETA" and the
`FLYING AS` `.seg` control with an ⓘ popover holding the explainer copy from §5.4. Remove the
`.quick` buttons from the header, but keep `#btn-check-me` in the DOM, moved into the home sheet
as a plain button (issue 4 styles it). Remove `<script src="data.js">` from `index.html` and
`data.js` from `sw.js` `SHELL` (the file and `build.py` stay). Update the manifest description and
colours (§7) and `<meta name="theme-color">`. Recompute `sw.js` `VERSION`.

**Acceptance criteria.**
- No hex colour literal is left in `app.css` outside `:root`. `grep -E "font-size: ?(11|12|14|15|17|18)px" app/app.css` returns nothing.
- At 390x844 the top bar plus safe area is ≤ 96 px tall, compared with about 160 px now.
- Tapping ⓘ shows the Rec/107 explainer, Escape closes it, and it's reachable by keyboard.
- `.seg button[data-pilot]` still switches the Airspace row text (e2e step at line ~133 passes).
- `index.html` no longer requests `data.js`. `python3 scripts/build.py` still writes it and passes.
- CSP and Permissions-Policy in `vercel.json` are unchanged. `build.py`, `npm test` and `e2e.py` pass.

**Files.** `app/app.css`, `app/index.html`, `app/app.js` (pilot popover only),
`app/manifest.webmanifest`, `app/sw.js`.

---

### Issue 2. Map symbology: textures, on-map legend and a labelled Layers panel

**Scope.** Implement §4.3. Build the four canvas patterns once (hatch, stipple, and the two
outline styles), plus a `PAL` object read from the tokens. Restyle the area polygons in `addTile`,
the 0 ft and LAANC cells, the cautions, live TFRs, the fly-over layer, spot pins (open vs members
or permit) and the your-spot pin. Switch the basemap filter. In `route.js`, swap `LEGCOL` and the
inline hexes for `PAL`. Replace the left floating stack with the top-right `.fab` (`#btn-locate`,
`#btn-layers`). Add the `aside#layers` panel with the full legend and the two switches (`#btn-air`,
`#btn-over`, `role="switch"`, `.on` kept). Make `#legend` the always-visible legend chip, which
also takes over the `#zoom-hint` message. Hide Leaflet zoom below 760 px and move it into `.fab`
above. Trim the attribution to OSM plus a Sources link.

**Acceptance criteria.**
- At zoom 11 over the Peninsula (37.45, −122.17), no polygon has a solid red fill, and the spot
  pins are the only solid saturated marks. Attach before/after screenshots at 390x844.
- Under DevTools achromatopsia emulation, a screenshot showing a prohibited, a permit, a
  not-verified and an allowed area (for example around Fort Funston and Lake Merced) tells all
  four apart by texture. Attach it.
- The legend chip is visible on first load without a tap. The Layers panel lists every symbol in
  §4.3, including "Nothing mapped: private land or street. Ask the owner."
- `#btn-over` toggles `.on` and `aria-checked` (e2e line ~212). `#btn-air` still persists in
  `localStorage["air"]`.
- R17 (375x667) still passes: the `.fab` buttons sit above the collapsed sheet.
- No hex literals remain in `app.js` or `route.js` map styling. `npm test` passes and `route-core.js` is untouched.

**Files.** `app/app.js`, `app/route.js` (colours only), `app/app.css`, `app/index.html`,
`scripts/e2e.py` (only if a selector moves; keep the assertion meaning).

---

### Issue 3. Verdict card: answer first, authority line, safety copy at full volume

**Scope.** Wrap the verdict in `section.vcard` (§5.2, §5.4). Use a tint background, a 4 px state
rule and a `::before` glyph plate by class, with `.verdict` keeping exactly one `<b>` and one
`<span>`. Add `<p class="v-src">` built from the deciding factor (table in §5.5), with the stale
chip. Restyle `.checks` with square glyph plates and body-size text in `--ink`. Add the pilot-mode
note with a Change link to the Airspace row. Change the Not verified headline from "Unknown. Don't
launch until you confirm." to "Not verified. Don't launch until you confirm." in `app.js`.
`plan.js` keeps its own label ("Not confirmed"), which it shares with route mode. Move "Ask the landowner" directly under the check rows
for `v-unk` and `v-cond`. Every safety sentence moves to `--fs-body` `--ink`. Apply the same card
to `plan.js`'s and the flight card's verdict blocks, and to print (`print-color-adjust: exact`).

**Acceptance criteria.**
- In every verdict state, including permission mode, nothing mapped, airport property, a 0 ft cell
  and a federal restriction, `.v-src` is visible inside the peek detent. It has a link or an
  explicit "no verified rule on file", and for landowner rules a `CHECKED` date equal to
  `lastChecked(r)`.
- `scripts/e2e.py`: the three `startswith("Unknown")` assertions (Rinconada, the permission reset,
  the unresearched city park) become `startswith("Not verified")`. Add one new assertion that
  `.v-src` contains "CHECKED" for Burgess Park and "NO VERIFIED RULE" for Rinconada.
  `.verdict b` and `.verdict span` stay strict single matches. R18 still sees one `.verdict b`.
- No safety sentence renders below 16 px or in `--ink-2` (checked by computed style in a new e2e
  check on the home sheet and on a Not verified verdict).
- The flight card prints with the glyph plate and the authority line.
- `statusOf`, `verdict()` and the precedence code are unchanged except for the one headline string
  (the diff shows it).

**Files.** `app/app.js`, `app/plan.js`, `app/app.css`, `scripts/e2e.py`.

---

### Issue 4. Where you can fly: place cards, one primary action, auto-check, cut the list view

**Scope.** Rebuild `spotsHtml` and `openFinder` output as place cards (§5.4), keeping `ul.spots >
li` and the badge text. Every list heading names its reference point (`NEAREST TO YOU`,
`THIS SPOT`, `THE MAP CENTRE`). The home list measures from the map centre, not the hard-coded
(37.62, −122.22). Add `Straight-line distance.` once per list. Build the home sheet per §5.1:
`#btn-check-me` is the single filled primary button, then the hint line, `#intro-spots`,
`#btn-finder` "See all N places", and the safety lines. Remove "See all places you can fly" and
"Plan a route" from the home sheet. In the verdict sheet, the secondary row is `#btn-plan` "Plan
for later", `#btn-route` "Plan a route" and `#btn-share`, all outlined. The footer holds
`#btn-report` "Wrong? Report it", Aloft and About. `#btn-offer` moves to the finder footer only.
Auto-check on load when `navigator.permissions.query({name:"geolocation"})` resolves `granted`,
and never call `getCurrentPosition` on load otherwise. Replace the geolocation `alert()`s with the
inline line (§5.6). Delete `app/list.html`, its links and its `sw.js` SHELL entry, and add the
`/list.html → /` redirect to `vercel.json`. Update the README lines that mention the list view.

**Acceptance criteria.**
- On the home sheet exactly one filled button exists (`#btn-check-me`). After a check, no filled
  button exists in the sheet.
- Every distance in the UI sits under a heading that names its origin.
- With geolocation granted (the main e2e context), first load shows a `.verdict` with no tap. Add
  that as an e2e check. The existing "home lists places you can fly" check moves to a context with
  no geolocation permission, where `#intro-spots li` count ≥ 2 still holds.
- The finder (`#btn-finder`, h2 "Where can I fly?", `[data-filter='open']`) still lists ≥ 8 places,
  and the open filter shows only "Open" badges.
- `/list.html` returns a redirect to `/` under `scripts/serve.py`, or is documented as Vercel-only
  if `serve.py` doesn't read `redirects`. `vercel.json` headers, including the CSP and
  Permissions-Policy, are unchanged.
- `python3 scripts/build.py` is unchanged and passes. `npm test` and `e2e.py` pass.

**Files.** `app/app.js`, `app/index.html`, `app/app.css`, `app/list.html` (deleted), `app/sw.js`,
`vercel.json` (redirects only), `scripts/e2e.py`, `README.md`.

---

### Issue 5. Branded about page and restyled dialogs

**Scope.** Rebuild `about.html` per §7. It links `app.css`, shares the top bar with a "← Map"
button, uses a 640 px column with hairline sections and anchors (`#read`, `#sources`, `#privacy`,
`#legal`, `#current`, `#report`), and has a legend block that reuses the swatch and glyph classes
from issue 2. Delete its inline `<style>` and the shadowed `.card`s. Update the copy only where §7
says. Restyle the three dialogs (`#report`, `#plan`, `#card`) to the tokens: a scrim instead of a
shadow, 16 px inputs, an ink primary button, and `--r2` only on the dialog. Keep every form field,
id and behaviour. The map's Sources link points to `about.html#sources`.

**Acceptance criteria.**
- At 390x844 and 1440x900, the about page and the map share the wordmark, type, colours and
  focus ring. Attach screenshots.
- The "Not legal advice" section is `--fs-body` `--ink`, and the "[not yet reviewed by a lawyer]"
  note is visible.
- The legend on the about page matches the Layers panel legend exactly (same classes, same labels).
- The report dialog still sends (e2e `#report-send` / `#report-status` pass). The plan dialog
  still opens the flight card (e2e `#plan-card`, `#card-body` pass). Print still shows only the
  card.
- `about.html` loads no new origin. The CSP is unchanged. `sw.js` `VERSION` is recomputed.

**Files.** `app/about.html`, `app/app.css`, `app/index.html` (dialog markup classes only),
`app/sw.js`.

---

### Issue 6. Motion, states and the accessibility/performance pass

**Scope.** Implement §4.5: sheet detents with drag and tap (`.collapsed` = peek), the verdict
arrival transition, `flyTo`/`panInside` on a check, the pin drop, the checking bar, the Layers
panel slide and the `prefers-reduced-motion` overrides. Implement the remaining states in §5.6:
the offline indicator from `navigator.onLine` plus `online`/`offline` events, and the location-off
inline line if issue 4 didn't land it. Accessibility per §5.7: remove `aria-live` from `#sheet`,
add `#announce`, mark glyphs `aria-hidden`, add Layers focus management, focus rings, and a 200%
text check. Check the budget in §5.8.

**Acceptance criteria.**
- Dragging the handle snaps to the three detents. Tapping toggles peek ↔ half. R17 passes at
  375x667, and e2e's `collapse()`/`expand()` helpers still work.
- With `prefers-reduced-motion: reduce` emulated, no CSS transition or animation lasts longer than
  0 ms, and checks use `setView`.
- `ctx.set_offline(True)` in e2e shows `OFFLINE` in the top bar. Add that assertion next to the
  existing offline check. The TFR row is a `?`, never a ✓, while offline.
- A screen reader hears one announcement per check (the `#announce` text), not the whole sheet.
- Lighthouse accessibility ≥ 95 on `/` and `/about.html` (mobile).
- The tap → verdict path with tiles cached is ≤ 150 ms scripting in a Performance trace on iPhone
  13 emulation. Attach the trace numbers.
- `build.py`, `npm test` and `e2e.py` all pass. The CSP is unchanged.

**Files.** `app/app.js`, `app/app.css`, `app/index.html`, `app/route.js` (`leg-flash`
reduced-motion only), `scripts/e2e.py`.

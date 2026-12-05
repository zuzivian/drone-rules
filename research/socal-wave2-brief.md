# Research brief: Southern California rules, wave 2

For: the research runner (web access required).

**Process.** The process, hard rules and JSONL schema are the same as [`socal-wave1-brief.md`](socal-wave1-brief.md) (itself
based on `norcal-wave1-brief.md`): `agency_match: "*"` for State Parks unit or district rows, `county:A|B` scopes, `socal` / `ca`
scopes, and `-vN` ids for replacements.

**Output.** `data/research/socal_wave2.jsonl`, plus a short summary listing rows by status, blocked pages and unconfirmed CPAD
names. 15 targets, about 20–30 rows. Nonprofit and private land is out of scope, as in NorCal; the one exception is Catalina (target 6).

**Sources.** Same rules as wave 1:
- Every row needs a primary `source_url` (or `quote_url`), even a Not verified row.
- Quote the order or code section itself and put its number in `section_cite`.
- A FAQ, brochure or web page is weaker evidence: say so in `flags`.
- If the code or rules page says nothing about drones, UAS or model aircraft, the row is Not verified. Say what you read in
  `flags`. Never infer permission from silence.

**Names.** Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service, limited to the SoCal counties. The names below are
from CPAD 2026a.

**Scope.** An agency-wide row (empty `unit_match`) needs an explicit `scope` (`socal`, or `county:A|B`), because an empty
scope means the Bay counties.

**Already handled, so no rows needed:**
- **NPS, USFWS, CDFW wildlife areas, USACE and Reclamation.** The reviewer is re-scoping the statewide rows for these to all of
  California.
- **Military installations.** Summary only, no land rows (as in wave 1).
- **Every wave-1 row.**

## Targets (ranked by uncovered acres × county population; wave-1 gaps first)

1. **Forest Service: Angeles National Forest** (CPAD `United States Forest Service` / `Angeles National Forest`, Los Angeles and
   San Bernardino; includes the San Gabriel Mountains NM). Wave 1's `usfs-socal` source named only San Bernardino, Cleveland and
   Los Padres.
   - Does the national "Recreational Drone Tips" page apply on Angeles, or does an Angeles forest order (36 CFR 261.50)
     restrict UAS?
   - If no order: one row (`usfs-angeles`, `unit_match: Angeles National Forest`) quoting a page that covers Angeles. If nothing
     names Angeles, mark it Not verified.
   - Closure orders: list current ones with their numbers and dates. If an order publishes a boundary map or GIS layer (for
     example Eaton Fire, Forest Order 05-01-26-04), give its URL in `flags`. Don't make a unit row for a closure area.
2. **Forest Service: Sequoia National Forest, Kern County part** (`Sequoia National Forest`, Kern; includes Giant Sequoia NM and
   the Kern River Ranger District). Same questions as target 1. One row, `usfs-sequoia-kern`.
3. **California State Lands Commission school lands** (`California State Lands Commission`, mainly San Bernardino, Riverside
   and Imperial: about 285,000 acres of desert parcels).
   - Is there a public-use rule for these lands (2 CCR, or a Commission policy)?
   - Does it address aircraft, UAS or model aircraft? One agency row, scope `socal`.
4. **State Parks OHMVR Division SVRAs** (`agency_match: "*"`): Ocotillo Wells SVRA (Imperial and San Diego) and Eastern Kern
   County Onyx Ranch SVRA. For each, give any superintendent's posted order or OHMVR rule on drones. One row per order.
5. **State Parks units with no district order** (`agency_match: "*"`): Montaña de Oro SP, Morro Bay SP, Cambria SMP (SLO
   Coast), Silver Strand SB (San Diego Coast) and Saddleback Butte SP (Great Basin, formerly Tehachapi). Wave 1 found no
   district-wide order for SLO Coast. Check each unit's own posted orders.
6. **Santa Catalina Island Conservancy** (Los Angeles, about 42,000 acres). Drone policy for Conservancy lands: rules page,
   permit system, Avalon or Two Harbors ordinances where Conservancy land is concerned.
7. **City of San Diego, other parks and reservoirs.** Units: Mission Bay Park, Los Penasquitos Canyon Preserve, Black Mountain
   Open Space Park, Pamo Valley, San Pasqual Trails Open Space, San Vicente Reservoir, Lower Otay Lakes and Lake Morena County
   Park (city-owned).
   - Wave 1's `sd-city-parks` covers only motorless model gliders. Does the SDMC regulate powered UAS anywhere in parks
     (ch. 6 art. 3) or at Public Utilities reservoirs?
   - Mission Bay has its own rules: check them.
8. **Metropolitan Water District of Southern California**: Desert Land Ranch, and the Norton and Henderson parcels (Riverside),
    plus the LA-area reservoir sites in CPAD. Public-access rules, if any. Fenced or closed land without a drone rule is Not
    verified.
9. **Santa Monica Mountains Conservancy** (Los Angeles and Ventura). It's a separate agency from MRCA (wave 1). Does SMMC have
    its own park rules on drones, or adopt MRCA's (Ordinance No. 1-2004 or its current text)?
10. **City of Santa Clarita open space** (Los Angeles, about 8,000 acres). Municipal code or open-space rules on drones or model
    aircraft.
11. **Glendale, Burbank and Pasadena parks** (Los Angeles), for example Deukmejian Wilderness Park, Brand Park, Wildwood Canyon
    and Hahamongna/Arroyo Seco. Each city's municipal code section on drones or model aircraft in parks. One row per city.
12. **California Department of Water Resources, SoCal lands** (Los Angeles, San Luis Obispo and San Bernardino; State Water
    Project land outside the State Parks SRAs, for example around Pyramid Lake, Castaic and the California Aqueduct).
    - DWR public-use rules (23 CCR) on aircraft, UAS or model aircraft.
    - One agency row, scope `socal`.
13. **Riverside, County of** (county-held land outside the Regional Park and Open Space District, which wave 1 covered).
    - County ordinance on drones or model aircraft on county property.
    - One agency row, scope `county:Riverside`.
14. **Puente Hills Habitat Preservation Authority** (Los Angeles). Preserve rules or ordinance on drones.
15. **Claremont, Escondido, Irvine and Long Beach parks and open space**, for example Claremont Hills Wilderness Park, Daley
    Ranch and Lake Dixon (Escondido), Irvine Open Space Preserve, and the Long Beach parks and beaches.
    - Each city's municipal code section on drones or model aircraft in parks.
    - One row per city.

**Also note in the summary (no rows needed):** the CPAD name for Castle Mountains National Monument (wave 1 could not find it
under NPS), and the units each closure order covers in targets 1–2.

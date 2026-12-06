# Research brief: Southern California rules, wave 3

For: the research runner (web access required).

**Process.** The process, hard rules and JSONL schema are the same as waves 1, 1b and 2 (`socal-wave1-brief.md`,
`socal-wave2-brief.md`):
- `agency_match: "*"` for State Parks unit or district rows.
- `county:A|B`, `socal`, `ca` and `ca-ex-bay` scopes.
- `-vN` ids for replacements.

**Output.** `data/research/socal_wave3.jsonl`, plus a short summary listing rows by status, blocked pages and unconfirmed CPAD
names. 15 targets, about 20–30 rows.

**Out of scope.** Public agencies only. Nonprofit land, private land, homeowner associations and private names are out of scope.
Military land stays summary-only, as in wave 1.

**Sources.** Same rules as before:
- Every row needs a primary `source_url` (or `quote_url`), even a Not verified row.
- Official agency or .gov document ids stay in the URL; give the full link.
- Quote the order, regulation or code section itself, and put its number in `section_cite`.
- A FAQ, brochure or web page is weaker evidence: say so in `flags`.
- If the rule says nothing about drones, UAS or model aircraft, the row is Not verified. Say what you read in `flags`. Never
  infer permission from silence.
- A filming permit, special-event guideline or commercial-use form is not a rule for recreational flying: Not verified, with a
  flag saying what it covers.

**Names.** Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service, limited to the SoCal counties. The names below are
from CPAD 2026a.

**Scope.** An agency-wide row (empty `unit_match`) needs an explicit `scope`, because an empty scope means the Bay counties.

**Spots.** A designated flying field is a spot row only when you give its own coordinates (not a street address) and a radius
that stays on the field. Without coordinates, leave the spot out and note the field in the summary.

**Already handled, so no rows needed:**
- Every wave-1, 1b and 2 row.
- NPS, USFWS, CDFW wildlife areas, USACE and Reclamation, which have statewide rows.
- Forest Service: San Bernardino, Cleveland, Los Padres, Angeles and Sequoia national forests (`usfs-socal`).

## Targets (ranked by uncovered acres × county population on the live statewide build, main 5bfb153; statewide gaps first)

1. **BLM, California Desert District: a definite rule to replace `blm-socal` (Not verified).** Wave 1 found no UAS language in
   the CDCA supplementary rules. Check each of these for a UAS or aircraft rule:
   - Mojave Trails NM, Sand to Snow NM, and Santa Rosa and San Jacinto Mountains NM: monument management plans or interim
     guidance;
   - Imperial Sand Dunes RA: special rules / RAMP;
   - Rasor and El Mirage OHV areas;
   - any California State Office instruction memorandum on recreational UAS.

   Give one unit row per rule found. Then confirm whether `blm-socal` stays Not verified.
2. **Forest Service, Region 5 (Pacific Southwest).** Is there a regional order or policy on recreational UAS covering all
   California national forests (36 CFR 261.50 regional order, R5 web guidance)? The reviewer needs this to decide whether one
   statewide Forest Service row can replace `usfs-norcal` and `usfs-socal`.
   - Also list any current SoCal forest order that names UAS or drones, with its number, dates and boundary map URL.
   - Small Forest Service units with their own CPAD names are also uncovered: Eagle Canyon (Riverside), Applewhite Campground,
     Baylis Park Picnic Area, Day Canyon Preserve (San Bernardino) and Southern California Edison mitigation (Los Angeles).
     Say which forest administers each.
3. **State Parks units with no row** (`agency_match: "*"`). Wave 1 found no district-wide order for Channel Coast or San Luis
   Obispo Coast, so check each unit's own posted superintendent's order (14 CCR 4301(i)) on drones:
   - Gaviota SP, El Capitán SB, Refugio SB and La Purísima Mission SHP (Santa Barbara);
   - Hearst San Simeon SP (SLO);
   - Tule Elk SR (Kern);
   - San Timoteo Canyon (Riverside), Wildwood Canyon (San Bernardino).

   Give one row per order. Where a unit has no posted order, give a Not verified row that cites the orders index you read.
4. **Conejo Open Space Conservation Agency** (Ventura, about 10,000 acres). COSCA rules or ordinance on drones or model aircraft.
   Thousand Oaks and Conejo Recreation and Park District codes apply where COSCA adopts them; say which.
5. **Rancho Simi Recreation and Park District** (Ventura, about 7,700 acres). District ordinance or park rules on drones.
6. **San Dieguito River Park Joint Powers Authority** (San Diego). JPA rules for the River Park and Coast to Crest Trail lands.
7. **State conservancies:** Coachella Valley Mountains Conservancy (Riverside) and Desert and Mountain Conservation Authority
   (Los Angeles). Each one's rules on drones; DMCA may adopt the MRCA ordinance (as SMMC does). One row each.
8. **Los Angeles County Flood Control District and Sanitation Districts of Los Angeles County.** Public-use rules for their open
   land (spreading grounds, landfills turned parks). Fenced or closed land without a drone rule is Not verified. One row each.
9. **San Diego County water agencies: Sweetwater Authority** (Sweetwater and Loveland reservoirs) **and Helix Water District**
   (Lake Jennings). Reservoir recreation rules on drones or model aircraft. One row each.
10. **Las Virgenes Municipal Water District** (Los Angeles), Las Virgenes Reservoir and open space. Public-use rules.
11. **San Diego State University field stations.** Santa Margarita Ecological Reserve and others in CPAD under the university
    (Riverside, San Diego). Is there a CSU or SDSU UAS policy covering field stations? (Compare the UC NRS row.)
12. **CAL FIRE state forests in SoCal:** Kuchamaa Experimental Forest (San Diego) and Sawmill Demonstration State Forest (San
    Bernardino). Public-use rules on drones (14 CCR state forest regulations).
13. **San Diego County cities:** Chula Vista, Poway and Oceanside parks and open space. Each city's municipal code section on
    drones or model aircraft in parks. One row per city.
14. **Inland cities:** Lake Elsinore, Palm Springs, Riverside, Chino Hills and Bakersfield (Kern River Parkway). Each city's
    code on drones or model aircraft in parks, one row per city. Bakersfield: wave 1 noted §12.56.050 (motor-driven model
    aircraft in city parks); confirm its text.
15. **San Gabriel foothill and coast cities:** Whittier, Monrovia, Glendora, Sierra Madre and Rancho Palos Verdes (the Palos
    Verdes Nature Preserve is co-managed with a land conservancy; give the city's rule only). Municipal code on drones in
    parks, one row per city.

**Also note in the summary (no rows needed):**
- Any designated model-aircraft or drone fields found, with coordinates.
- The CPAD entries "Unnamed site - Other Federal" in Riverside (about 3,900 acres) and Imperial: which federal agency holds
  them, if a public source says.

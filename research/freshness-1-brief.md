# Research brief: freshness re-check, wave 1

For: the research runner (web access required).

**Why.** Every answer is shown as Not verified once its `verified_on` is more than 180 days old (`EXPIRE_DAYS`,
app/route-core.js). The oldest cited rows were verified on 29–31 October 2026, so they start to expire on 27 April 2027.
This wave re-reads their sources early, while there is time to fix whatever has moved.

**Which rows.** I picked from every row that has a `source_url`, a `verified_on` in October 2026 and a definite answer
(Prohibited, Permit needed or Permitted). That is 118 rows. I ranked them by the CPAD acreage each one decides on the live
statewide build (main 76b37eb), then grouped rows that share one source document into one target.
- I added every old Permitted spot on public land, whatever its acreage, because a stale "yes" is the costliest kind of
  error.
- I left out Solano Land Trust (a nonprofit) and Richardson Field (a private club).
- I left out old Not verified rows: re-checking them can't stop a wrong answer from showing.

That gives **23 targets and 51 rows, covering about 830,000 CPAD acres**. Almost all of it is in the Bay Area, because these
were the first rows written.

**Process.** The hard rules and JSONL schema are the same as waves 1–4 (`socal-wave4-brief.md` and earlier). In short:
- **Public agencies only.** Never contact an agency: read only what is published.
- **Never invent rules.** Silence about drones is Not verified, never Permitted.
- **No private names.** Military land stays summary-only.
- **Sources.** Give a full primary `source_url` (or `quote_url`). A relay-shortened document id is not a link. Official
  agency and .gov document ids stay in the URL.
- **Weak sources.** A FAQ, brochure or web page is weaker evidence than the order or code itself: say so in `flags`. A
  filming permit, special-event or commercial-use page is not a rule for recreational flying: Not verified.

## What to do for each row

1. Open the row's `source_url` (and `quote_url` if it has one). Say whether it resolves, redirects or is blocked. If it
   redirects, give the final URL.
2. Find the row's quoted text (listed below) and say whether it is still there word for word. If it isn't, quote what is
   there now.
3. Check that the document is still the current version:
   - the order number or ordinance number;
   - the effective or adoption date;
   - any later amendment, superseding order or updated compendium you can find on the agency's own site.
4. Record exactly one of these outcomes:
   - **unchanged:** the page resolves, the text matches, and nothing supersedes it. Write a line in `freshness_1_checks.jsonl`
     (format below). No rules row.
   - **changed:** the text, document version, order number, URL or scope has changed, or you found a better primary source
     (for example the ordinance itself, where the row cited a park page). Write a full `-vN` replacement row in
     `freshness_1.jsonl`, plus a checks line with `result: "changed"`. A row with no `-vN` yet gets `-v2`; a `-v2` gets `-v3`.
   - **gone:** the page or rule has been removed and you can't find a current version. Write a checks line with
     `result: "gone"`. If the agency's current rules are silent on drones, also write a `-vN` replacement row that is
     **Not verified**, with what you read in `flags`. A removed ban is never evidence that flying is allowed.
   - **blocked:** you couldn't read it (403, CAPTCHA, a JavaScript-only page, a scan with no text). Write a checks line with
     `result: "blocked"` and what you tried. Don't write a rules row from a search snippet.
5. Every `-vN` row is a complete row under the usual schema, with the same `agency_match`, `unit_match` and `scope` unless the
   source itself changed them. Put `replaces <old id>; <what changed>` at the start of `flags`.

A replacement must never be less restrictive than the old row unless a primary source says so, quoted and cited. If the
evidence is weaker than before, choose the stricter answer or Not verified, and explain it in `flags`.

## Output

Write two files:

- **`data/research/freshness_1.jsonl`** holds the `-vN` replacement rows only, in the usual schema.
- **`data/research/freshness_1_checks.jsonl`** holds one line for every one of the 51 row ids below:

  ```json
  {"id": "ebrpd-tilden", "result": "unchanged", "checked_on": "YYYY-MM-DD", "final_url": "https://…", "quote_found": true,
   "version_seen": "Ord. 38, amended 9/5/2023", "replacement_id": "", "note": ""}
  ```

  - `result` is `unchanged`, `changed`, `gone` or `blocked`.
  - `quote_found` is `true`, `false` or `null` (for blocked).
  - `replacement_id` is the `-vN` id when there is one.

Also write a short summary that lists the ids under each outcome, any newer document you found, and any row whose evidence
got weaker.

## Targets

The acreage figures are CPAD acres decided on main today. Rows that share a source are checked once and reported once per id.

1. **East Bay Regional Park District, Ordinance 38.** Rows `ebrpd-tilden`, `ebrpd-mission-peak`, `ebrpd-coyote-hills` and
   `sp-lake-del-valle` (about 121,000 acres).
   - Source: https://www.ebparks.org/sites/default/files/Ord38-09052023FINAL.pdf
   - Quoted §409.3: "Operate self-propelled (motor driven) Unmanned Aircraft System (UAS aka "drone") model aircraft"
   - `sp-lake-del-valle` also quotes "fly any UAS closer than 500 feet above District parklands" and §905. Check that
     parks.ca.gov page_id=537 still says EBRPD operates the unit.
   - Is there an Ordinance 38 amendment after 9/5/2023?
2. **Henry W. Coe State Park.** Row `sp-henry-coe` (about 86,700 acres).
   - Source: https://www.parks.ca.gov/?page_id=561
   - Quote: "Unmanned Aerial Systems, or drones, may not be flown inside the park."
   - The row cites only the park page. Also find the district superintendent's order behind it, if one is posted.
3. **CDFW department lands, 14 CCR 550(aa) and 630.** Rows `cdfw-wildlife-areas` and `cdfw-ecological-reserves` (about
   95,300 acres).
   - Source: https://www.law.cornell.edu/regulations/california/14-CCR-550 and …/14-CCR-630
   - Quote: "No visitor shall operate any aircraft, drone, or other unmanned aircraft system (UAS), hovercraft, or hot air
     balloon within department lands except as authorized by a Special Use Permit issued by the department."
   - Confirm it against an official copy (the California Code of Regulations on the state's official host, or wildlife.ca.gov),
     not only the Cornell mirror. Note any rulemaking since October 2026.
4. **Midpeninsula Regional Open Space District, Regulations §409.4.** Rows `midpen-district` and `midpen-rsa` (about 64,700
   acres).
   - Source: https://www.openspace.org/sites/default/files/District_Regulations.pdf
   - Quote: "No person shall operate, or possess any self-propelled or remote controlled drones, model airplanes ... on, over,
     or into any portion of District Lands"
   - The row cites Ord. 24-02 (Jul 24, 2024). Is there a later ordinance?
5. **Santa Clara County Parks, Ordinance Code B14-45.3(b).** Rows `santa-clara-county-parks`,
   `scc-parks-rancho-san-antonio-model-airfield` and `scc-parks-coyote-creek-model-airfield` (about 53,900 acres, plus 2
   spots).
   - Source: the gocodebook.com copy of B14 Article 5.
   - Quote: "no person shall launch or land a Drone, aircraft, or personal air vehicle within any Park Area …"
   - The row was read only on a third-party mirror. Confirm it on the county's official code host or a certified ordinance PDF.
   - For the two model-airfield spots, find the county's own page naming each field and giving its location. Both were taken
     from search summaries, and one has guessed coordinates. If the county page gives coordinates or a map, report them. If no
     official page names a field, say so.
6. **Point Reyes National Seashore compendium.** Row `pore` (about 53,800 acres).
   - Source: https://www.nps.gov/pore/learn/management/lawsandpolicies_superintendents_compendium.htm
   - Quote: "Launching, landing, or operating an unmanned aircraft ... within the boundaries of Point Reyes National Seashore is
     prohibited except as approved in writing by the Superintendent."
   - The row cites the November 2025 compendium. Is there a newer one?
7. **Don Edwards San Francisco Bay NWR.** Row `usfws-don-edwards` (about 46,100 acres).
   - Source: https://www.fws.gov/refuge/don-edwards-san-francisco-bay/what-we-do/laws-regulations
   - Quote: "Launching, landing or disturbing wildlife by Uncrewed Aircraft Systems (drones) on national wildlife refuges is
     prohibited."
8. **Golden Gate NRA compendium, including the two designated UAS areas.** Rows `ggnra-general`, `nps-muir-woods`,
   `ggnra-fort-funston` (Permitted spot) and `ggnra-tick-point` (Permitted spot, seasonal) (about 35,000 acres, plus 2 spots).
   - Source: https://www.nps.gov/goga/learn/management/superintendents-compendium.htm
   - Quote: "Launching, landing, or operating an unmanned aircraft from or on lands and waters administered by the National Park
     Service within the boundaries of Golden Gate National Recreation Area is prohibited except as approved in writing by the
     Regional Director."
   - The row cites the 2025 compendium (approved Dec 30, 2025). Is a 2026 compendium posted?
   - **Spots (top priority):**
     - Quote the designated-area text for Fort Funston and Tick Point word for word: area description, season, hours and
       conditions. The Fort Funston row has no quote at all. The Tick Point row quotes only "except between February 1 and
       July 31".
     - If the compendium has a map or coordinates for either area, give them. If either area is no longer listed, the outcome
       is `gone` with a Not verified replacement.
9. **EBMUD Watershed and Recreation Rules.** Row `ebmud-watershed` (about 29,400 acres).
   - Source: the EBMUD download link for the rules PDF dated Dec 11, 2018.
   - Quote: "To operate self-propelled and/or remote controlled model airplanes, drones,"
   - Look for a newer edition of the rules.
10. **Marin Water, Code Title 9 §9.02.10(2).** Row `mmwd-watershed` (about 21,600 acres).
    - Sources: https://marinwater.org/mt-tam-watershed/visitor-information/permits/ and the Land-Use-Regulations.pdf.
    - Quote: "Operating a motor-driven model airplane, boat, automobile or other model craft"
    - Check the current Marin Water code (Ord. 422 of 2011 or later) and whether a drone-specific rule has been added.
11. **Contra Costa Water District, Ordinance 14-01.** Row `ccwd-los-vaqueros` (about 20,600 acres).
    - Source: https://www.ccwater.com/DocumentCenter/View/489/Ordinance-No-14-01-PDF
    - Quote: "or other model craft, of any kind or description, including"
    - Is there a later Los Vaqueros watershed ordinance or rules page?
12. **Santa Clara Valley Open Space Authority, §11.01.02.** Row `osa-coyote-valley` (about 19,400 acres).
    - Source: the OSA Access and Use Regulations PDF (Reso 18-10).
    - Quote: "Launching, landing, or operating UAS from or on Authority Land is prohibited unless a Permit is granted by the
      Authority."
13. **Diablo Range District, Order 004-25-680-680.** Rows `sp-mount-diablo`, `sp-marsh-creek` and `sp-franks-tract` (about
    25,800 acres).
    - Sources: https://www.parks.ca.gov/?page_id=517 and the district order PDF.
    - Quotes: "No person shall launch, land, or operate a powered unmanned aircraft" and "at Mount Diablo State Park is
      prohibited".
    - Confirm the list of covered units.
14. **Santa Cruz District, including the Seacliff field.** Rows `sp-big-basin`, `sp-castle-rock`, `sp-butano`,
    `sp-portola-redwoods`, `sp-ano-nuevo` and `sp-seacliff` (Permitted spot) (about 35,200 acres, plus 1 spot).
    - Sources: parks.ca.gov page_id 540, 538, 536, 539, 523 and 543.
    - Quotes: "DRONES are not allowed in the park" (four pages), "Drone use is prohibited." (Año Nuevo).
    - Five rows cite only a park page. Find the district superintendent's order and its number. Do the pages still say this?
    - **Seacliff (top priority):**
      - Quote: "DRONES are only allowed above the field on the southern end of the primary day use parking lot."
      - Confirm Order 715-001-17 (May 2, 2017) is still in force.
      - If the order's map gives the field's location, report it.
15. **Corps of Engineers, 36 CFR 327.4.** Row `usace-general` (about 16,800 acres).
    - Source: https://www.ecfr.gov/current/title-36/section-327.4
    - Quote: "The operation of aircraft on project lands at locations other than those designated by the District Commander is
      prohibited."
    - Note any amendment. Also try once more for the Corps' own UAS guidance page, which returned 503 last time.
16. **Marin County Open Space District, §02.02.080.** Row `mcosd-preserves` (about 16,000 acres).
    - Sources: the Ordinance No. 20 PDF and the Granicus link.
    - Quote: "Operating self-propelled model airplanes, drones, boats, automobiles or other model craft"
    - The current codified text was blocked before. Try another official host.
17. **Sonoma County Regional Parks.** Rows `sonoma-regional-parks` and `sonoma-county-other` (about 15,400 acres).
    - Source: https://parks.sonomacounty.gov/visit/park-policies
    - Quote: "The use of drones, model airplanes, boats and cars are not allowed."
    - Find the county code section behind the policy (Chapter 20, on an official host).
    - `sonoma-county-other` is Not verified. Report it only if a countywide rule turns up.
18. **San Mateo County Parks, Rule 16.** Rows `smc-parks`, `smc-huddart` and `smc-edgewood` (about 14,600 acres).
    - Source: https://www.smcgov.org/parks/rules-regulations
    - Quote: "The operation of drones or other self-propelled model vehicles ... is prohibited in San Mateo County Parks."
    - The ordinance section was never confirmed (Chapter 3.68 is suspected). Find and quote it.
19. **Sonoma-Mendocino Coast District drone policy.** Rows `sp-sonoma-coast`, `sp-salt-point`, `sp-austin-creek` and
    `sp-fort-ross` (about 24,500 acres).
    - Sources: parks.ca.gov page_id 451, 453, 452 and 449, plus the district brochure
      https://www.parks.ca.gov/pages/450/files/SMCD_Drone_Brochure240826.pdf
    - Quote: "do not allow launching, landing or the operation of drones on State Park property"
    - Find the superintendent's order number behind the policy, if one is posted.
20. **Bay Area District, Order 660-16-038 and the Mount Tamalpais order 22-660-002.** Rows `sp-mt-tam`,
    `sp-robert-louis-stevenson`, `sp-sugarloaf-ridge`, `sp-trione-annadel`, `sp-samuel-p-taylor` and `sp-tomales-bay` (about
    26,900 acres).
    - Sources: parks.ca.gov page_id 471, 472, 481, 480, 469 and 470.
    - The 2016 district order was read only from an Internet Archive copy. Find the current copy on parks.ca.gov.
    - Read Order 22-660-002 itself. The Mt Tam row cites it without having read it.
    - Settle the 660-16-036 vs 660-16-038 number on the Trione-Annadel page.
    - Say whether the "Airplane Hill" exception exists in any official text.
21. **San José, SJMC 13.44.160.** Row `san-jose-parks` (about 4,900 acres, low confidence).
    - Source: the gocodebook.com copy.
    - Quote: "No person shall operate in any park, any model airplane, boat, car, rocket or other device that is powered by …"
    - Confirm it on the city's official code host. Find the director's designated areas, if any are published.
22. **Concord, Hillcrest Park model airplane area.** Row `concord-hillcrest-model-airplane-area` (Permitted spot, low
    confidence).
    - Source: https://www.cityofconcord.org/832/Park-Rules
    - Quote: "… except that operation of model airplanes is permitted at the designated model airplane area at Hillcrest Park."
    - Confirm Concord Municipal Code 4.05.020 on the city's code host.
    - Do any city sources say the area still exists, or whether drones are excluded there?
    - If the area can't be confirmed, the outcome is `gone` with a Not verified replacement.
23. **San Francisco Recreation and Park, Park Code §3.09.** Row `sf-ggp` (about 3,000 acres).
    - Source: https://sfrecpark.org/428/Film-Video-and-Photo
    - Quote: "any UAS flight that is on, from, within or over"
    - This row rests on a film-permit page, which the rules treat as weak.
    - Read Park Code §3.09 itself, on an official host, and quote its drone or model-aircraft text.
    - If §3.09 can't be read and only the film page supports the row, say so in the checks line (`result: "changed"`) and give
      a Not verified `-v2` row with what you read in `flags`.

**Out of scope.** No new agencies; waves 1–4 cover those. No nonprofit or private land, no private names, and no contact with
any agency.

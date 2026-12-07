# Research brief: freshness re-check, wave 2

For: the research runner (web access required).

**Why.** Every answer is shown as Not verified once its `verified_on` is more than 180 days old. Freshness wave 1 re-checked the
51 oldest rows covering the most acreage. This wave re-checks **every other row verified in October 2026 that gives a definite
answer** (Prohibited, Permit needed or Permitted). They expire between 27 and 29 April 2027.

That is **15 targets and 61 rows, about 36,000 CPAD acres**, all in the Bay Area. Most are city parks codes and State Parks
units, with small acreage each, but they cover the places people actually fly from: neighbourhood parks, beaches and city open
space.

**Left out:**
- nonprofit land (Solano Land Trust, John Muir Land Trust);
- private land (Stanford University);
- club fields with no stated public owner (AMA-listed fields at Union City, Livermore and Treasure Island, and Richardson
  Field);
- Not verified rows, because re-checking them can't stop a wrong answer from showing.

**Process.** Same as wave 1 (`freshness-1-brief.md`). Hard rules and JSONL schema as in every wave:
- **Public agencies only.** No contact with any agency, no private names.
- **Never invent rules.** Silence about drones is Not verified.
- **Full primary links.** Official .gov document ids stay in the URL.
- **Weak sources.** A FAQ, brochure or web page is weaker than the code or order: say so in `flags`. A filming permit,
  special-event or commercial-use page is not a rule for recreational flying, so it gives Not verified.

## What to do for each row (as in wave 1)

1. **Open the source.** Open `source_url` (and `quote_url`) and say whether it resolves, redirects (give the final URL) or is
   blocked.
2. **Check the quote.** Is the quoted text still there word for word? If not, quote what is there now.
3. **Check the version.** Confirm the current version: order or ordinance number, effective date, and any later amendment or
   superseding order on the agency's own site. Where a row rests on a third-party mirror (gocodebook) or a web page, try to
   confirm it on the official code host or the order itself. That is a `changed` outcome if it succeeds.
4. **Record one outcome:**
   - **unchanged:** a checks line only, no rules row.
   - **changed:** a full `-vN` replacement row. A row with no `-vN` yet gets `-v2`; a `-v2` gets `-v3`. Put
     `replaces <old id>; <what changed>` at the start of `flags`.
   - **gone:** if current rules are silent, a Not verified `-vN` row. A removed ban is never evidence that flying is allowed.
   - **blocked:** a checks line saying what you tried. No row from search snippets.
5. **Never loosen.** A replacement is never less restrictive than the old row unless a primary source says so, quoted and
   cited. If the evidence is weaker, give the stricter answer or Not verified, and explain in `flags`.

## Output

- **`data/research/freshness_2.jsonl`:** the `-vN` replacement rows only.
- **`research/freshness_2_checks.jsonl`:** one line for each of the 61 ids below, in the same format as wave 1:
  `{"id", "result", "checked_on", "final_url", "quote_found", "version_seen", "replacement_id", "note"}`.

  Note the folder: the checks file goes in `research/`, not `data/research/`, so the rules merge never reads it as rule rows.
- **A short summary:** ids by outcome, newer documents found, and rows whose evidence got weaker.

## Targets

Each line gives the row id, its current answer and confidence, its citation, its source and its quoted text.

1. **Bay Area District (State Parks), Order 660-16-038** (5 rows, about 5,730 acres). Find the current copy of Order 660-16-038 on parks.ca.gov (freshness wave 1 found only an archived-document stub and a blocked Internet Archive copy) and confirm each unit is on its list. Angel Island is Permit needed: quote the permit text.
   - `sp-bothe-napa-valley`: Prohibited, medium. Bay Area District Superintendent's Order No. 660-16-038, Posted Order - Model Aircraft/UAS/Glider Use, effecti. <https://www.parks.ca.gov/?page_id=477> Quote: "Sugarloaf, Jack London, Bothe-Napa and Robert Luis Stevenson"
   - `sp-jack-london`: Prohibited, medium. Bay Area District Superintendent's Order No. 660-16-038, Posted Order - Model Aircraft/UAS/Glider Use, effecti. <https://www.parks.ca.gov/?page_id=478> Quote: "Sugarloaf, Jack London, Bothe-Napa and Robert Luis Stevenson"
   - `sp-china-camp`: Prohibited, high. Bay Area District Superintendent's Order No. 660-16-038, Posted Order - Model Aircraft/UAS/Glider Use, effecti. <https://www.parks.ca.gov/?page_id=466> Quote: "drones are prohibited at China Camp State Park"
   - `sp-angel-island`: Permit needed, high. Bay Area District Superintendent's Order No. 660-16-038, Posted Order - Model Aircraft/UAS/Glider Use, effecti. <https://www.parks.ca.gov/?page_id=468> Quote: "Drones and drone filming are NOT allowed without a permit."
   - `sp-candlestick-point`: Prohibited, medium. Bay Area District Superintendent's Order No. 660-16-038, Posted Order - Model Aircraft/UAS/Glider Use, effecti. <https://www.parks.ca.gov/?page_id=519> Quote: "Bay Area District Posted Order - Model Aircraft/Unmanned Aircraft Systems (UAS)/Glider Use"
2. **San Mateo coast State Parks (park pages citing a district order)** (6 rows, about 4,108 acres). Most cite only the park page. Find the district superintendent's order behind them (the Santa Cruz District order 715-001-17 or a San Mateo coast sector order), with its number and date.
   - `sp-montara`: Prohibited, medium. Park page, citing the District Superintendent's order. <https://www.parks.ca.gov/?page_id=532> Quote: "DRONES are not allowed in the park"
   - `sp-pescadero`: Prohibited, medium. Park page, citing the District Superintendent's order. <https://www.parks.ca.gov/?page_id=522> Quote: "DRONES are not allowed in the park"
   - `sp-san-gregorio`: Prohibited, medium. Park page, citing the District Superintendent's order. <https://www.parks.ca.gov/?page_id=529> Quote: "DRONES are not allowed in the park"
   - `sp-half-moon-bay`: Prohibited, medium. Park page, citing the District Superintendent's order. <https://www.parks.ca.gov/?page_id=531> Quote: "DRONES are not allowed in the park"
   - `sp-burleigh-murray`: Prohibited, high. Superintendent closure stated on unit page (order number not given). <https://www.parks.ca.gov/?page_id=535> Quote: "the park is closed to the use of Model Aircraft, Unmanned Aircraft Systems (UAS), and Gliders in flight"
   - `sp-pomponio`: Prohibited, high. Superintendent closure stated on unit page (order number not given). <https://www.parks.ca.gov/?page_id=521> Quote: "the park is closed to the use of Model Aircraft, Unmanned Aircraft Systems (UAS), and Gliders in flight"
3. **Diablo Range District, Order 004-25-680-680** (2 rows, about 1,937 acres). Confirm both units are on the 2026 order's list.
   - `sp-carnegie-svra`: Prohibited, high. Diablo Range District Superintendent's Posted Order No. 004-25-680-680 (Unmanned Aircraft Systems), effective . <https://www.parks.ca.gov/?page_id=1172> Quote: "No person shall launch, land, or operate a powered unmanned aircraft"
   - `sp-benicia-sra`: Prohibited, high. Diablo Range District Superintendent's Posted Order No. 004-25-680-680 (Unmanned Aircraft Systems), effective . <https://www.parks.ca.gov/?page_id=476> Quote: "No person shall launch, land, or operate a powered unmanned aircraft"
4. **Sonoma-Mendocino Coast District, Order 651-24-002** (2 rows, about 1,092 acres). Wave 1 found the order number in the district brochure. Confirm these two units are covered and cite it.
   - `sp-armstrong-redwoods`: Prohibited, high. Sonoma-Mendocino Coast District drone policy ("No Drones Allowed in Park" notice on unit page; district brochu. <https://www.parks.ca.gov/?page_id=450> Quote: "do not allow launching, landing or the operation of drones on State Park property"
   - `sp-kruse-rhododendron`: Prohibited, high. Sonoma-Mendocino Coast District drone policy ("No Drones Allowed in Park" notice on unit page; district brochu. <https://www.parks.ca.gov/?page_id=448> Quote: "do not allow launching, landing or the operation of drones on State Park property"
5. **State Parks units operated by others** (2 rows, about 2,177 acres). McLaughlin Eastshore cites EBRPD Ordinance 38; San Bruno Mountain cites San Mateo County Parks rules. Confirm the operator and that its rule still says this.
   - `sp-mclaughlin-eastshore`: Prohibited, medium. EBRPD Ordinance 38 (Sept 2023) Sec. 409.3 (UAS) and Sec. 905 (aircraft flight); Sec. 101 defines District land. <https://www.parks.ca.gov/?page_id=520> Quote: "fly any UAS closer than 500 feet above District parklands"
   - `sp-san-bruno-mountain`: Prohibited, medium. San Mateo County Parks, San Bruno Mountain Park Regulations. <https://www.smcgov.org/parks/san-bruno-mountain-park-regulations> Quote: "The operation of drones or other self-propelled model vehicles (remote control airplanes, automobiles, boats, etc.) is prohibited."
6. **Midpeninsula ROSD** (3 rows, about 1,378 acres). Regulations §409.4 (unchanged in wave 1). Check the Windy Hill page, the Model Aircraft Rules PDF (updated Jun 6, 2016: is there a newer version?) and the Cooley Landing page.
   - `midpen-windy-hill`: Prohibited, high. Windy Hill preserve page; Midpen Regulations §409.4. <https://www.openspace.org/preserves/windy-hill> Quote: "Drones, model airplanes and model rockets are NOT allowed."
   - `rsa-model-field`: Prohibited, medium. Model Aircraft Rules (updated Jun 6, 2016); preserve page confirms. <https://www.openspace.org/sites/default/files/Model_Aircraft_Rules.pdf> Quote: "Drones are prohibited."
   - `epa-cooley-landing`: Prohibited, medium. City page; Midpen Regulations §409.4. <https://www.cityofepa.org/parksrec/page/cooley-landing-park> Quote: "Cooley Landing Park is on the Ravenswood Open Space Preserve which is owned and operated by Midpenisula Open Space"
7. **Presidio Trust** (1 row, about 1,314 acres). Re-read the operating-drones page and the cited 36 CFR sections.
   - `presidio-drones`: Prohibited, high. 36 CFR 1002.50, 1005.3 (as cited on the Presidio Trust page). <https://presidio.gov/about/operating-drones> Quote: "Recreational flights of Unmanned Aircraft Systems are prohibited within all areas of the Presidio (Area A and Area B)."
8. **BLM** (2 rows, about 1,160 acres). California Coastal NM rests on a Know Before You Go page with no regulation number: find the regulation or order behind it. Cedar Roughs: re-read 43 CFR 6302.20.
   - `blm-california-coastal-nm`: Prohibited, medium. BLM CCNM Know Before You Go page (no regulation number given). <https://www.blm.gov/programs/national-conservation-lands/california/california-coastal-national-monument/know-before-you-go> Quote: "aircraft (motorized or non-motorized, drones), or start a fire as all of these are prohibited"
   - `blm-cedar-roughs-wilderness`: Prohibited, high. 43 CFR 6302.20(d),(e) (ecfr.gov/current/title-43/section-6302.20, read); BLM AZ Permits and Regulations page i. <https://www.blm.gov/visit/cedar-roughs-wilderness> Quote: "the landing of aircraft including helicopters, unless provided for in specific legislation"
9. **NPS John Muir NHS** (1 row, about 384 acres). Is there a newer superintendent's compendium?
   - `nps-john-muir-nhs`: Prohibited, high. John Muir NHS Superintendent's Compendium (36 CFR 1.5 closure), Unmanned Aircraft. <https://www.nps.gov/jomu/learn/management/lawsandpolicies.htm> Quote: "within the boundaries of John Muir NHS is prohibited except as approved in writing by the Superintendent."
10. **Solano County Parks** (1 row, about 1,952 acres). Re-read Solano County Code 19-160(aa) and (k) on the official code host.
   - `solano-county-parks`: Permit needed, high. Solano County Code Ch. 19, Sec. 19-160(aa) (also 19-160(k): no landing aircraft except emergency). <https://www.codepublishing.com/CA/SolanoCounty/html/SolanoCounty1900.html> Quote: "model aircraft, boats, automobiles, or other model craft of any kind or description without a permit issued by the parks manager or designee."
11. **East Bay park districts** (7 rows, about 3,140 acres). H.A.R.D. Ordinance 001-03 (amended through Nov 6, 2023) and LARPD Ordinance 8 (Oct 14, 2016): any later amendment?
   - `hard-parks`: Permit needed, high. H.A.R.D. Ordinance No. 001-03 (amended through Nov 6, 2023), Sec. 9(a), 9(d), 9(e); fine schedule item 9e 'Use. <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "No person shall use a drone"
   - `hard-deerview-park`: Prohibited, high. H.A.R.D. Ordinance No. 001-03, Sec. 9(d). <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "at Deerview Park, Eden Greenway, Five Canyons Park, Kennedy Park, or San Lorenzo"
   - `hard-eden-greenway`: Prohibited, high. H.A.R.D. Ordinance No. 001-03, Sec. 9(d). <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "at Deerview Park, Eden Greenway, Five Canyons Park, Kennedy Park, or San Lorenzo"
   - `hard-five-canyons-park`: Prohibited, high. H.A.R.D. Ordinance No. 001-03, Sec. 9(d). <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "at Deerview Park, Eden Greenway, Five Canyons Park, Kennedy Park, or San Lorenzo"
   - `hard-kennedy-park`: Prohibited, high. H.A.R.D. Ordinance No. 001-03, Sec. 9(d). <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "at Deerview Park, Eden Greenway, Five Canyons Park, Kennedy Park, or San Lorenzo"
   - `hard-san-lorenzo-community-park`: Prohibited, high. H.A.R.D. Ordinance No. 001-03, Sec. 9(d). <https://www.haywardrec.org/DocumentCenter/View/10386/Park-Ordinance-and-Regulations> Quote: "at Deerview Park, Eden Greenway, Five Canyons Park, Kennedy Park, or San Lorenzo"
   - `larpd-parks`: Prohibited, high. LARPD Ordinance No. 8 (third revision effective Oct 14, 2016), §506(a)-(c), §807(a)-(d). <https://www.larpd.org/files/322cd8d3d/LARPD+Rules+and+Regulations.pdf> Quote: "It shall be unlawful to operate model crafts of any kind or description, whether"
12. **East Bay cities** (5 rows, about 3,539 acres). Oakland rests on a Film Office page, which this project treats as weak. Find the Oakland Municipal Code section on drones or model aircraft in parks; if none is found, the replacement row is Not verified. Dublin and Concord rest on web pages: find the code sections. Alameda: is the Bill Osborne model airplane field still a model-aircraft field, and are drones allowed?
   - `oakland-city-property`: Permit needed, medium. City of Oakland Film Office, Filming with Drones in Oakland. <https://www.oaklandca.gov/topics/filming-with-drones-in-oakland> Quote: "Permits are required for all drone flight on, from, within, and over City property."
   - `concord-parks`: Prohibited, medium. Concord Municipal Code 4.05.020 (as posted on the city's Park Rules page). <https://www.cityofconcord.org/832/Park-Rules> Quote: "Golf, archery, horseshoes, boating, and the flying of motor-powered model airplanes shall be permitted only at locations specifically designated for that purpose."
   - `dublin-parks`: Prohibited, medium. Park Hours & Regulations, Prohibited Activities (see also DMC Ch. 5.100 and 5.116). <https://www.dublin.ca.gov/321/Park-Hours-Regulations> Quote: "Operating drones"
   - `danville-parks`: Permit needed, medium. Danville Municipal Code Ch. 13, Motorized Boats and Planes, item f (13-2.3 f), per Oct 9, 2024 Parks, Recreati. <https://danville-ca.granicus.com/MetaViewer.php?view_id=9&clip_id=3398&meta_id=61486> Quote: "plane, drone, rocket or missile, without the"
   - `alameda-bill-osborne-field`: Prohibited, medium. City of Alameda Recreation & Parks field page. <https://www.alamedaca.gov/Departments/Recreation-Parks/Bill-Osborne-Model-Airplane-Field> Quote: "Radio controlled planes are not allowed on this field."
13. **Santa Clara County cities** (12 rows, about 5,452 acres). Palo Alto's open space rows rest on a web page with no code section: find the PAMC section. Gilroy and Cupertino were read on gocodebook (a third-party mirror): confirm on the official host.
   - `pa-openspace-foothills`: Prohibited, medium. City open space Rules & Regulations web page, 'General Reminders' (no code section cited; undated). <https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations> Quote: "Remote-controlled devices are not permitted."
   - `pa-openspace-arastradero`: Prohibited, medium. City open space Rules & Regulations web page (no code section cited; undated). <https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations> Quote: "Remote-controlled devices are not permitted."
   - `pa-openspace-baylands`: Prohibited, medium. City open space Rules & Regulations web page (no code section cited; undated). <https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations> Quote: "Remote-controlled devices are not permitted."
   - `pa-openspace-other`: Prohibited, high. Esther Clark Park page, posted Park Rules (undated); listed as an Open Space Preserve in Park and Open Space R. <https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Neighborhood-Parks/Esther-Clark-Park> Quote: "No remote-control devices, including devices such as boats, planes, quadcopters"
   - `pao-airport`: Permit needed, low. PAO Rules and Regulations 3.18 (12/01/2017). <https://www.paloalto.gov/files/assets/public/v/1/public-works/palo-alto-airport/rules-and-regulations-pao.pdf> Quote: "notifying and obtaining written permission from the Airport Manager to fly UAV or UAS Aircraft within protected airspace"
   - `santa-clara-city-parks`: Permit needed, high. SCCC 8.60.030(a)(3), 8.60.040(b) (Ord. 2080, adopted 11/4/2025). <https://santaclara.legistar.com/View.ashx?M=F&ID=14906999&GUID=5BAC1FAD-151B-45B2-A722-2224DC35A170> Quote: "(3) In any City of Santa Clara public park."
   - `gilroy-parks`: Prohibited, low. Gilroy City Code Sec. 18.5(o). <https://gocodebook.com/library/us/ca/gilroy/chapter-18-public-parks> Quote: "fly powered model airplanes, or engage in any other activity which may be hazardous to other persons or property except in designated areas, without prior written permission of the…"
   - `morgan-hill-parks`: Prohibited, medium. MHMC 12.20.060(U), as amended by Ord. 2260 N.S. (adopted 9/27/2017, effective 10/28/2017). <https://morganhillca.iqm2.com/Citizens/FileOpen.aspx?Type=4&ID=2044&MeetingID=1611> Quote: "Use unmanned aircraft in a manner that is inconsistent with the state or federal law, including FAA regulations, or at a park not designated for unmanned aircraft use by the City M…"
   - `los-gatos-parks`: Prohibited, medium. Town of Los Gatos Parks Rules and Regulations, p.4, 'NOT ALLOWED' list (the rules cite Town Code Ch. 19). <https://losgatosca.gov/DocumentCenter/View/1229/Parks-Rules-and-Regulations> Quote: "Radio-controlled airplanes, helicopters, and drones are not allowed."
   - `cupertino-parks`: Prohibited, medium. CMC 13.04.130(L) Behavior of Persons in Parks. <https://gocodebook.com/library/us/ca/cupertino/title-13-parks/chapter-13.04-parks> Quote: "Use or allow the use of powered model airplanes or drones except in areas so designated by the department of parks and recreation"
   - `saratoga-parks`: Prohibited, medium. Saratoga City Code 11-05.040(g), Acts prohibited except in designated areas. <https://saratoga.granicus.com/MetaViewer.php?view_id=9&clip_id=748&meta_id=33223> Quote: "Practice or play golf, or operate any motor-driven model airplanes, boats or cars, or swim or bathe, or engage in any archery or target practice or fishing, except in such areas as…"
   - `lah-byrne`: Prohibited, medium. LAHMC 12-1.04, Ord. 593 (adopted May 20, 2021, 5-0). <https://losaltoshills.ca.gov/AgendaCenter/ViewFile/Minutes/_05202021-1794> Quote: "Prohibition on Remote Control Cars and Drones in Byrne Preserve"
14. **San Mateo County cities** (11 rows, about 2,532 acres). Several were read only on gocodebook (low confidence). Confirm each on the city's official code host and raise confidence where you can.
   - `san-mateo-parks`: Prohibited, high. Picnic Area Rules & Regulations; SMMC 13.20.010(i),(j). <https://www.cityofsanmateo.org/719/Picnic-Area-Rules-Regulations> Quote: "Model airplanes, drones, motorized scooters, and/or any other motor driven vehicles are prohibited."
   - `pacifica-parks`: Prohibited, low. PMC 4-10.118(a)(11). <https://gocodebook.com/library/us/ca/pacifica/title-4-public-safety/chapter-10-parks-beaches-and-recreation-facilities/article-1-regulation-of-public-beaches-parks-parking-areas-and-recreation-facilities> Quote: "Using motor-driven model airplanes, except in places designated for this activity by the Director;"
   - `belmont-parks`: Prohibited, medium. BCC Sec. 16-29 (Ord. 2017-1121). <https://gocodebook.com/library/us/ca/belmont/chapter-16-parks-and-recreation-1/article-ii-use-regulations-3> Quote: "It is unlawful for a person to engage in flying model airplanes or drones"
   - `daly-city-parks`: Prohibited, medium. DCMC 12.36.050(P) (Ord. 1402, 11-9-2015). <https://gocodebook.com/library/us/ca/daly-city/title-12-streets-sidewalks-and-public-places/chapter-12.36-parks-and-recreational-areas> Quote: "Use unmanned aircraft systems (drones) of any size."
   - `burlingame-parks`: Prohibited, low. BMC 10.55.028(d). <https://gocodebook.com/library/us/ca/burlingame/title-10-public-peace-morals-and-safety/chapter-10.55-regulations-for-park-and-recreational-areas> Quote: "fly or operate motor-driven models, except in areas specifically designated and posted for such purposes"
   - `san-bruno-parks`: Prohibited, low. SBMC 9.20.010. <https://gocodebook.com/library/us/ca/san-bruno/title-9-parks-and-recreation/chapter-9.20-use-regulations> Quote: "The flying of model airplanes, playing of archery and golf, batting of baseballs or softballs, throwing of the shotput, discus and javelin are prohibited upon city parks"
   - `foster-city-parks`: Prohibited, low. FCMC 12.36.060 Model crafts. <https://gocodebook.com/library/us/ca/foster-city/title-12-public-property/chapter-12.36-general-park-and-building-rules-and-regulations> Quote: "No person shall fly model airplanes or operate model crafts of any kind or description in any area of a park or in a programmed water area except in areas set aside and posted for …"
   - `half-moon-bay-parks`: Prohibited, medium. HMBMC 9.13.050(A). <https://gocodebook.com/library/us/ca/half-moon-bay/title-9-public-peace-morals-and-welfare/part-iii-offenses-against-public-health-and-safety/chapter-9.13-park-and-beach-regulations> Quote: "model airplanes, rockets or drones, except in areas set apart for such forms of recreation"
   - `mp-bedwell`: Prohibited, high. Bedwell Bayfront Park page, 'Park rules'; basis MPMC 8.28.130(5). <https://www.menlopark.gov/Parks/Bedwell-Bayfront-Park> Quote: "No drones or other unmanned aircraft systems (UAS)"
   - `mp-city-parks`: Prohibited, high. MPMC 8.28.130(5), as amended by Ord. 1017 (adopted Aug 30, 2016); violation is an infraction (MPMC 1.12.010(b). <https://menlopark.granicus.com/DocumentViewer.php?file=menlopark_a81b7ec71ddee7f53e5d8e8faf359485.pdf&view=1> Quote: "(5) Motor-driven vehicles or models, including drones and unmanned aircraft systems, except in designated areas;"
   - `atherton-holbrook`: Prohibited, medium. Atherton Municipal Code 9.06.060 (effective Apr 14, 2017). <https://athertonca.gov/DocumentCenter/View/4385/ITEM-17> Quote: "No person shall operate any Model UAS in Holbrook-Palmer Park."
15. **Coyote Creek model airfield: possible duplicate** (1 row, about 0 acres). This club-run field row (AMA listing) may be the same field as scc-parks-coyote-creek-model-airfield-v2 (37.1731, -121.6817), corrected in wave 1. Confirm whether they are one field. If so, say so in the summary; no new row is needed.
   - `sccmas-coyote-creek`: Permit needed, medium. AMA site listing (allows Multi-Rotor); SCCMAS 2022 safety rules; SCCMAS membership page. <https://www.modelaircraft.org/site/santa-clara-county-model-aircraft-monterey-rd> Quote: "AMA coverage and a current SCCMAS membership card present at the field is required to fly."

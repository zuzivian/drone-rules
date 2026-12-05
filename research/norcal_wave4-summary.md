# minny-norcal wave 4 — summary (filed 2026-12-04, verified_on 2026-12-04)

18 JSONL rows in 2 parts (part 1: 14 rows; part 2: 4 rows + SUMMARY). Rows saved to
research/launch/norcal_wave4.jsonl. Relay note: one query parameter carrying an 18-digit
token was dropped from the Loch Lomond source_url (page path unchanged).

## Minny's summary (verbatim)

Rows: 18 total.
Takeoff/landing: Prohibited 7 (sp-sonoma-mendocino-coast-district-v3, sp-sierra-district-v3, sp-diablo-range-district-v2, sp-monterey-district-v3, sp-allensworth, sp-sunset-sb, ccwd-norcal); Permit needed 3 (uc-nature-reserves-norcal-v2, uc-santa-cruz-campus-natural-reserve, sp-north-coast-redwoods-district-v3); Not verified 8 (sp-dos-rios, sp-deer-creek-hills, sac-city-parks, natomas-basin-conservancy, city-chico-parks, city-santa-cruz-parks, city-santa-cruz-loch-lomond, ca-tahoe-conservancy).
Overflight: Prohibited 2 (sp-allensworth, ccwd-norcal); Not verified 16.
Blocked pages: Code Publishing (official host of the Santa Cruz Municipal Code) returned HTTP 403, so ch. 13.08 Beaches and Parks could not be read (row city-santa-cruz-parks); no mirror used. Sacramento Valley Conservancy preserve page returned a robot-challenge screen on two reads (row sp-deer-creek-hills); no mirror used. BLM ePlanning project 2012803 Documents tab is JS-driven and exposes no document links to text reads, so the Northwest California Integrated RMP/ROD text could not be read - no BLM row; blm-norcal stays the fallback. No supplementary rules found for Eagle Lake, Applegate or Alturas field offices (Federal Register search).
Unconfirmed CPAD names: none for new units - all unit names in the 18 rows were CPAD-confirmed. Carry-over quirks flagged in rows: D.L. Bliss State Park CPAD entry is under United States Forest Service, not CDPR; CPAD 'Plumas-Eureka State Park' (hyphen) vs v2 'Plumas Eureka State Park'; CPAD 'Ed Z'Berg Sugar Pine Point State Park' (capital B) vs v2 'Ed Z'berg Sugar Pine Point State Park'; CPAD 'Point Cabrillo Light Station' lacks the 'State Historic Park' suffix; Van Damme SP and Russian Gulch SP CPAD entries sit under California State Lands Commission.
No row for Dye Creek Preserve (target 8): verified as a Nature Conservancy preserve (nature.org: TNC manages the property under a long-term lease; managed public use only), so per the brief the app already asks for the landowner's permission there.
No row for the BLM Northwest California RMP (target 2): ROD signed September 18, 2024 (brief's Nov 8, 2024 date appears to be the press-release announcement; FR Notice of Availability Nov 13, 2024, 89 FR 89656); plan text not readable via text fetch - needs a live-browser read of the ePlanning Documents tab.
Spot-checks by the assembler: Diablo Range Order 004-25-680-680 PDF re-read - Brannan Island SRA and Delta Meadows Property named, quote verbatim; Sunset SB park page re-read - drone notice quote verbatim; Great Basin (Tehachapi) 'No Drone Zone' page re-read - 500-ft airspace prohibition confirmed; CCWD Ord. 14-02 Exhibit A re-read - section 3.58 quote verbatim, sections 3.59/3.110/3.111 confirmed.

Source: Minny (Muse) Sheet rows 1093-1094, 15:59 PT 4 Dec 2026, relayed by Fleet Ops.

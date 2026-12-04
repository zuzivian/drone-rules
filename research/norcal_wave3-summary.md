# minny-norcal wave 3 — summary (filed 2026-12-04, verified_on 2026-12-04)

17 JSONL rows in 2 parts (part 1: 13 rows; part 2: 4 rows + SUMMARY). sha256
d26fe4a0899de71ce8bed4517027e9088a11f0eb4e4a5be64bea6d2b1501dc3c (33,512 chars).

## Rows by status
- Takeoff/landing: Prohibited 5, Permit needed 4, Not verified 8.
- Overflight: Prohibited 1 (sp-sonoma-mendocino-coast-district-v2), Permit needed 1
  (slc-mono-lake-tufa), Not verified 15.

## Target 1 — Sierra vs Gold Fields (verdict: Sierra)
Empire Mine SHP, Malakoff Diggins SHP and South Yuba River SP are all Sierra
District units (parks.ca.gov Publications page; Order 683-25-005 names Malakoff
Diggins among Sierra District Parks; Gold Fields staff report May 20, 2022 lists
only Auburn SRA, Folsom Lake SRA, Marshall Gold Discovery SHP, Folsom Powerhouse
SHP, Prairie City SVRA). sp-sierra-district-v2: Prohibited, 11 units (adds Empire
Mine, South Yuba River, Burton Creek). It also supersedes
sp-gold-fields-south-yuba. sp-gold-fields-district-v2: Not verified (Folsom Lake
SRA, Marshall Gold Discovery SHP, Auburn SRA only — no district order, no drone
rule on their unit pages; the old Permit needed rested on a filming-page notice
verified only for the Sierra Gold Sector units).

## Target 2 — Alabama Hills boundary (no row; summary only)
Official layer: BLM California NLCS FeatureServer
https://gis.blm.gov/caarcgis/rest/services/NCL/BLM_CA_National_Monuments_Other/FeatureServer,
layer 0 "BLM CA NM NCA Forest Reserves and Other". Identifying fields: NLCS_NAME
= "Alabama Hills National Scenic Area" (verified present, NLCS_ID "NLCS000319"),
NLCS_TYPE = "National Scenic Area". Query form:
.../FeatureServer/0/query?where=NLCS_NAME='Alabama Hills National Scenic Area'&outFields=NLCS_NAME,NLCS_TYPE,NLCS_ID&returnGeometry=false&f=json
(GeoJSON via f=geojson). Same dataset behind the BLM EGIS Hub item
BLM-EGIS::blm-ca-national-monuments-nca-forest-reserves-other-poly. No data downloaded.

## Target 3 — BLM field offices: 0 rows
No readable drone/UAS rule in any supplementary rules checked: Redding (Swasey
Drive 71 FR 20725), Arcata (King Range 71 FR 29974; Headwaters 70 FR 68077),
Ukiah (78 FR, Feb 13 2013 — only "aircraft" hit is the hang-glider/paraglider
definition), Mother Lode (75 FR 26981; Kanaka Valley 79 FR 65985), Fort Ord NM
(84 FR 32845). Eagle Lake, Applegate, Alturas: no supplementary rules found at
all. Per the brief, no rows emitted; blm-norcal keeps covering them. Counties
per office for the blm-norcal narrowing record: Redding — Butte, Shasta,
Siskiyou, Tehama, Trinity; Arcata — Del Norte, Humboldt, Mendocino, Trinity;
Ukiah — Colusa, Glenn, Lake, Napa, Marin, Mendocino (south of Willits), Solano,
Sonoma, Yolo; Eagle Lake — Lassen, Plumas, Sierra, eastern Shasta, eastern
Siskiyou; Applegate — Modoc, Lassen, Siskiyou, Shasta; Mother Lode — Yuba,
Nevada, Placer, El Dorado, Amador, Calaveras, Tuolumne, Mariposa, Sacramento,
Stanislaus. Residual gap: Northwest California Integrated RMP (approved Nov 8,
2024) plan text itself unverified — lives on BLM ePlanning (project 2012803/510,
JS app), no supplementary rules issued under it yet.

## Other targets
- LADWP (ladwp-owens-valley): Not verified — Eastern Sierra Land Use Regulations
  page has no drone provision; LADWP's FAA sUAS waiver covers its own ops only.
- State Lands Commission (slc-norcal): Not verified — no public-use/drone rule
  found in 2 CCR or SLC pages.
- Mono Lake Tufa (slc-mono-lake-tufa): Permit needed — State Parks notice on the
  unit page, quote spot-verified verbatim by the runner.
- CAL FIRE demo forests (calfire-state-forests): Not verified — 14 CCR §§ 1400–1439
  has no drone provision found; Jackson/Boggs/Soquel/Mountain Home pages silent.
- DWR (dwr-norcal): Not verified — no drone rule on water.ca.gov; Twitchell
  Island currently has no public access.
- USACE (usace-norcal): Permit needed — 36 CFR 327.4(b), operation only at
  District Commander-designated locations; no Sacramento District designation
  found for the 7 named lakes. Confidence medium (327.4 never names UAS).
- UC reserves (uc-nature-reserves-norcal): Permit needed — UCOP system-wide rule,
  all UAS use pre-approved by the campus point of contact.
- EBMUD foothills (ebmud-foothills): Prohibited — "No. All remote controlled
  devices are prohibited on EBMUD land." Quote spot-verified verbatim by the
  runner. Scope county:Amador|Calaveras|San Joaquin.
- MWD Delta islands (mwd-delta-islands): Not verified — leased farmland/
  restoration sites, no public-access or drone rule published.
- Monterey County Water Resources Agency (mcwra): Not verified — ordinances cover
  docks/houseboats; lake recreation is County Parks (MCC ch. 14.12).
- Monterey Peninsula Regional Park District (mprpd): Not verified — General Park
  Regulations list no drone provision; the "Regulations for Use of District
  lands" text was not locatable as a readable document.
- Stanislaus County parks (county-stanislaus-parks): Permit needed — SCC
  § 18.06.220(D), model airplanes only in designated areas or with the
  Director's written permission (code says "model airplanes", not drones).

## -v2 replacements (reviewer retires the old row by hand)
- sp-sierra-district-v2 replaces sp-sierra-district (also supersedes
  sp-gold-fields-south-yuba)
- sp-gold-fields-district-v2 replaces sp-gold-fields-district
- sp-sonoma-mendocino-coast-district-v2 replaces sp-sonoma-mendocino-coast-district
- sp-north-coast-redwoods-district-v2 replaces sp-north-coast-redwoods-district

## Blocked pages
None. No 403s. Justia CCR pages are reCAPTCHA-blocked (noted in the CAL FIRE
row's flags only; regulation text read via Cornell LII instead). BLM EGIS Hub
dataset page returned no extractable text; the underlying REST service was
queried directly instead.

## Unconfirmed CPAD names
None. All agency/unit names confirmed on the CPAD service.

## Runner spot-check
2 of 17 quotes re-read by hand and verified verbatim on their source pages:
ebmud-foothills and slc-mono-lake-tufa.

Rows saved to research/launch/norcal_wave3.jsonl (17 rows).

Source: Minny (Muse) Sheet rows 1088-1089, 15:01 PT 4 Dec 2026, relayed by Fleet Ops.

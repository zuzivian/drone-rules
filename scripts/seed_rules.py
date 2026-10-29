"""One-time seed of data/rules.csv from the 2026-10-29 verification pass. Edit the CSV directly after this."""
import csv, pathlib
V = "2026-10-29"
COLS = ["id","region","landowner","unit_name","jurisdiction_type","takeoff_landing","overflight_note","permit_path","contact","source_url","section_cite","quote","verified_on","confidence","flags","lat","lon","radius_m","closed_dates"]
R = []
def add(**k): R.append(k)

# ---------- Peninsula ----------
add(id="stanford", region="Peninsula", landowner="Stanford University", unit_name="Stanford University lands", jurisdiction_type="Private university policy",
    takeoff_landing="Prohibited", overflight_note="Also prohibited: policy covers flights 'within or above University lands'.",
    permit_path="Third parties: none. Stanford students/staff: UFV Committee certificate of approval (allow 10+ business days); recreational flying requires a sanctioned club (Stanford Flight Club, formerly SUAVE) at pre-approved locations.",
    contact="ufvcommittee@stanford.edu", source_url="https://doresearch.stanford.edu/policies/research-policy-handbook/environmental-health-and-safety/operation-unmanned-flying-vehicles",
    section_cite="Research Policy Handbook 7.10, §1 and §5 (current version Jan 28, 2026)", quote="This policy prohibits Third Party flights from within or above University lands.",
    verified_on=V, confidence="high", flags="FAQ (Feb 6, 2026) confirms SUAVE renamed Stanford Flight Club. No-fly map in FAQ not opened.", lat=37.4275, lon=-122.1697, radius_m=2500)
add(id="pa-openspace-foothills", region="Peninsula", landowner="City of Palo Alto", unit_name="Foothills Nature Preserve (Palo Alto)", jurisdiction_type="City open space",
    takeoff_landing="Prohibited", overflight_note="[not addressed in sources read]", permit_path="[none found]", contact="Foothills ranger 650-329-2423",
    source_url="https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations",
    section_cite="City open space Rules & Regulations web page, 'General Reminders' (no code section cited; undated)", quote="Remote-controlled devices are not permitted.",
    verified_on=V, confidence="medium", flags="Web guidance, not tied to a code section. PAMC 22.04.200 text could not be loaded. 2023 Park and Open Space Regulations do not mention drones.", lat=37.3612, lon=-122.1813, radius_m=1500)
add(id="pa-openspace-arastradero", region="Peninsula", landowner="City of Palo Alto", unit_name="Pearson-Arastradero Preserve", jurisdiction_type="City open space",
    takeoff_landing="Prohibited", overflight_note="[not addressed in sources read]", permit_path="[none found]", contact="[Arastradero ranger contact]",
    source_url="https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations",
    section_cite="City open space Rules & Regulations web page (no code section cited; undated)", quote="Remote-controlled devices are not permitted.",
    verified_on=V, confidence="medium", flags="Same web-page basis as Foothills.", lat=37.3820, lon=-122.1530, radius_m=800)
add(id="pa-openspace-baylands", region="Peninsula", landowner="City of Palo Alto", unit_name="Palo Alto Baylands Nature Preserve", jurisdiction_type="City open space",
    takeoff_landing="Prohibited", overflight_note="Next to Palo Alto Airport (PAO): federal airspace authorization also needed.", permit_path="[none found]", contact="Baylands ranger 650-617-3156",
    source_url="https://www.paloalto.gov/Departments/Community-Services/Parks-Open-Space-Golf-Division/Open-Space-Preserves/Rules-Regulations",
    section_cite="City open space Rules & Regulations web page (no code section cited; undated)", quote="Remote-controlled devices are not permitted.",
    verified_on=V, confidence="medium", flags="PAMC 22.04.200(b) reportedly bans kites in Baylands/Byxbee (snippet only).", lat=37.4590, lon=-122.1080, radius_m=1500)
add(id="pa-city-parks", region="Peninsula", landowner="City of Palo Alto", unit_name="Palo Alto neighborhood parks (e.g. Mitchell Park)", jurisdiction_type="City park",
    takeoff_landing="Not verified", overflight_note="[unknown]", permit_path="[unknown; penalty schedule wording 'Unauthorized models' suggests a permit path]", contact="[Palo Alto Community Services]",
    source_url="https://codelibrary.amlegal.com/codes/paloalto/latest/paloalto_ca/0-0-0-83694", section_cite="PAMC 22.04.200 'Models, kites' (text not loaded); Reso 9639 lists '22.04.200 Unauthorized models and kites in parks. 100'",
    quote="", verified_on="", confidence="low", flags="Code host returned 403. Need 22.04.200(a) text and ordinance history.", lat=37.4215, lon=-122.1110, radius_m=300)
add(id="mp-city-parks", region="Peninsula", landowner="City of Menlo Park", unit_name="Menlo Park city parks (e.g. Burgess Park)", jurisdiction_type="City park",
    takeoff_landing="Prohibited", overflight_note="Not restricted by the city: City Attorney stated the ordinance covers takeoff and landing only; airspace is FAA's.",
    permit_path="Code reportedly allows 'designated areas' [none found]. Public-safety drones exempt.", contact="City 650-330-6600",
    source_url="https://menlopark.granicus.com/DocumentViewer.php?file=menlopark_a81b7ec71ddee7f53e5d8e8faf359485.pdf&view=1",
    section_cite="MPMC 8.28.130(5), as amended by Ord. 1017 (adopted Aug 30, 2016); violation is an infraction (MPMC 1.12.010(b))",
    quote="adopt Ordinance 1017 amending Menlo Park Municipal Code Section 8.28.130(5) including drones and unmanned aircraft in the list of prohibited park activities",
    verified_on=V, confidence="high", flags="Current code text on ecode360 not loaded (403); later amendments not checked.", lat=37.4545, lon=-122.1830, radius_m=300)
add(id="mp-bedwell", region="Peninsula", landowner="City of Menlo Park", unit_name="Bedwell Bayfront Park", jurisdiction_type="City park",
    takeoff_landing="Prohibited", overflight_note="Not restricted by the city (see Menlo Park city parks).", permit_path="[none found]", contact="City 650-330-6600",
    source_url="https://www.menlopark.gov/Parks/Bedwell-Bayfront-Park", section_cite="Bedwell Bayfront Park page, 'Park rules'; basis MPMC 8.28.130(5)",
    quote="No drones or other unmanned aircraft systems (UAS)", verified_on=V, confidence="high", flags="", lat=37.4935, lon=-122.1735, radius_m=700)
add(id="mv-shoreline", region="Peninsula", landowner="City of Mountain View", unit_name="Shoreline at Mountain View", jurisdiction_type="City regional park",
    takeoff_landing="Not verified", overflight_note="[unknown]; near Moffett Field airspace.", permit_path="[unknown; possibly city film/photo permit for commercial]", contact="[Shoreline office]",
    source_url="https://www.mountainview.gov/our-city/departments/community-services/shoreline-at-mountain-view/use-guidelines-and-permits",
    section_cite="Reportedly MVCC §38.18(j) (text not loaded)", quote="", verified_on="", confidence="low",
    flags="Search summaries say drones prohibited under §38.18j, but city site and Municode returned 403. No evidence of a current RC field.", lat=37.4300, lon=-122.0860, radius_m=1200)
add(id="sv-baylands", region="Peninsula", landowner="Santa Clara County (owner, unconfirmed); City of Sunnyvale (manager)", unit_name="Sunnyvale Baylands Park", jurisdiction_type="City-managed county park",
    takeoff_landing="Not verified", overflight_note="[unknown]; near Moffett Field airspace.", permit_path="[unknown] AMA lists a Bayside RC Club field here (multirotor/FPV allowed per club listing).", contact="[Sunnyvale Parks]",
    source_url="https://www.sunnyvale.ca.gov/recreation-and-community/parks-and-trails/park-use-rules", section_cite="[unknown]", quote="", verified_on="", confidence="low",
    flags="Best lead for a legal Peninsula drone spot. City site 403. Confirm with city and club.", lat=37.4120, lon=-122.0170, radius_m=600)
add(id="lah-byrne", region="Peninsula", landowner="Town of Los Altos Hills", unit_name="Byrne Preserve", jurisdiction_type="Town preserve",
    takeoff_landing="Not verified", overflight_note="[unknown]", permit_path="[reportedly City Manager authorization]", contact="Town 650-941-7222",
    source_url="https://ecode360.com/44000696", section_cite="LAH code 'Parks, Preserves and Public Areas' [section unknown]", quote="", verified_on="", confidence="low",
    flags="Snippet: 'powered model vehicle' banned at listed sites unless authorized; unclear if that covers drones. 403.", lat=37.3655, lon=-122.1400, radius_m=400)
add(id="midpen-rsa", region="Peninsula", landowner="Midpeninsula Regional Open Space District", unit_name="Rancho San Antonio Preserve", jurisdiction_type="Special district",
    takeoff_landing="Prohibited", overflight_note="Also prohibited: 'on, over, or into' District lands.", permit_path="Written permit in theory; Midpen permits page says drone use is not permitted.", contact="Midpen 650-691-1200",
    source_url="https://www.openspace.org/sites/default/files/District_Regulations.pdf", section_cite="Midpen Regulations §409.4 Model Craft (Ord. 24-02, Jul 24, 2024)",
    quote="No person shall operate, or possess any self-propelled or remote controlled drones, model airplanes ... on, over, or into any portion of District Lands",
    verified_on=V, confidence="high", flags="", lat=37.3290, lon=-122.0950, radius_m=1500)
add(id="rsa-model-field", region="Peninsula", landowner="Santa Clara County Parks (managed by Midpen) [parcel owner unconfirmed]", unit_name="Rancho San Antonio model airplane field", jurisdiction_type="County park, designated area",
    takeoff_landing="Prohibited", overflight_note="Drones prohibited. Front-propeller model airplanes only, AMA membership required.", permit_path="Model airplanes only, per field rules. Not a drone spot.", contact="Midpen 650-691-1200",
    source_url="https://www.openspace.org/sites/default/files/Model_Aircraft_Rules.pdf", section_cite="Model Aircraft Rules (updated Jun 6, 2016); preserve page confirms",
    quote="Drones are prohibited.", verified_on=V, confidence="medium", flags="2016 rules doc, still linked from current preserve page.", lat=37.3335, lon=-122.0865, radius_m=150)
add(id="midpen-windy-hill", region="Peninsula", landowner="Midpeninsula Regional Open Space District", unit_name="Windy Hill Preserve", jurisdiction_type="Special district",
    takeoff_landing="Prohibited", overflight_note="Also prohibited (§409.4).", permit_path="Unpowered RC gliders only, by Midpen permit. No drones.", contact="Midpen 650-691-1200",
    source_url="https://www.openspace.org/preserves/windy-hill", section_cite="Windy Hill preserve page; Midpen Regulations §409.4",
    quote="Drones, model airplanes and model rockets are NOT allowed.", verified_on=V, confidence="high", flags="", lat=37.3640, lon=-122.2450, radius_m=1200)
add(id="osa-coyote-valley", region="Peninsula", landowner="Santa Clara Valley Open Space Authority", unit_name="Open Space Authority lands (e.g. Coyote Valley OSP)", jurisdiction_type="Special district",
    takeoff_landing="Permit needed", overflight_note="Also needs a permit: 'Authority Airspace' below FAA navigable airspace.", permit_path="Permit under §11.01.04 at Authority discretion: VLOS, insurance or AMA membership, no flying over people, set launch area.", contact="[OSA contact]",
    source_url="https://www.openspaceauthority.org/sites/default/files/2024-11/BRD-015-02%20--%20Access%20and%20Use%20Regulations%20--%2002-22-2018%20--%20Reso%2018-10.pdf",
    section_cite="OSA Access and Use Regulations §11.01.02(A)-(B) (Reso 18-10, Feb 22, 2018)", quote="Launching, landing, or operating UAS from or on Authority Land is prohibited unless a Permit is granted by the Authority.",
    verified_on=V, confidence="high", flags="Only permit-based path found on the Peninsula/South Bay.", lat=37.2050, lon=-121.7300, radius_m=2000)
add(id="scc-parks", region="Peninsula", landowner="Santa Clara County Parks", unit_name="Santa Clara County parks (general)", jurisdiction_type="County park",
    takeoff_landing="Not verified", overflight_note="[unknown]", permit_path="[County reportedly runs model airfields at Coyote Creek Parkway and Rancho San Antonio]", contact="[SCC Parks]",
    source_url="https://library.municode.com/ca/santa_clara_county/codes/code_of_ordinances", section_cite="Ord. Code Div. B14, reportedly §B14-33.2 (not read)", quote="", verified_on="", confidence="low",
    flags="Municode and county site 403.", lat=37.2420, lon=-121.9640, radius_m=500)
add(id="smc-huddart", region="Peninsula", landowner="San Mateo County Parks", unit_name="Huddart Park (and all SMC parks)", jurisdiction_type="County park",
    takeoff_landing="Prohibited", overflight_note="[not addressed]", permit_path="[none stated]", contact="[SMC Parks]",
    source_url="https://www.smcgov.org/parks/rules-regulations", section_cite="SMC Parks rules page, Rule 16 (ordinance basis, likely Ch. 3.68, not read; page undated)",
    quote="The operation of drones or other self-propelled model vehicles ... is prohibited in San Mateo County Parks.", verified_on=V, confidence="medium", flags="Ordinance section not confirmed.", lat=37.4410, lon=-122.2930, radius_m=1000)
add(id="smc-edgewood", region="Peninsula", landowner="San Mateo County Parks", unit_name="Edgewood Park", jurisdiction_type="County park",
    takeoff_landing="Prohibited", overflight_note="[not addressed]", permit_path="[none stated]", contact="[SMC Parks]",
    source_url="https://www.smcgov.org/parks/rules-regulations", section_cite="SMC Parks rules page, Rule 16", quote="The operation of drones or other self-propelled model vehicles ... is prohibited in San Mateo County Parks.",
    verified_on=V, confidence="medium", flags="Same basis as Huddart.", lat=37.4710, lon=-122.2840, radius_m=800)

# ---------- Wider Bay Area ----------
for pid, name, lat, lon, rad in [("ebrpd-tilden","Tilden Regional Park",37.8950,-122.2440,2500),("ebrpd-mission-peak","Mission Peak Regional Preserve",37.5120,-121.8800,2000),("ebrpd-coyote-hills","Coyote Hills Regional Park",37.5540,-122.0900,1200)]:
    add(id=pid, region="East Bay", landowner="East Bay Regional Park District", unit_name=name, jurisdiction_type="Special district",
        takeoff_landing="Prohibited", overflight_note="Also restricted: no flying closer than 500 ft above District parklands (§409.3; conflicts with FAA 400 ft ceiling, so effectively no overflight).",
        permit_path="None for drones (film permits have no drone exception, 2015 release). Unpowered RC gliders in designated areas at Coyote Hills, Mission Peak, Del Valle.", contact="[EBRPD]",
        source_url="https://www.ebparks.org/sites/default/files/Ord38-09052023FINAL.pdf", section_cite="EBRPD Ord. 38 §409.3 (rev. 4/19/2016; ordinance amended 9/5/2023)",
        quote="Operate self-propelled (motor driven) Unmanned Aircraft System (UAS aka \"drone\") model aircraft", verified_on=V, confidence="high",
        flags="~$300 citation figure is from a Dec 2015 news release; current fine set by resolution [not found].", lat=lat, lon=lon, radius_m=rad)
add(id="sf-ggp", region="San Francisco", landowner="SF Recreation and Park Department", unit_name="Golden Gate Park (and all SF Rec & Park property)", jurisdiction_type="City/county park",
    takeoff_landing="Permit needed", overflight_note="Department policy says permits cover any flight 'on, from, within or over' its property. Whether Park Code §3.09 itself covers overflight: [not verified].",
    permit_path="Film permit: licensed pilot, $2M aviation liability insurance, ranger (3 hr min). Often straight up-and-down only. No recreational path stated.", contact="RPDReservations@sfgov.org, 415-831-5500 x4",
    source_url="https://sfrecpark.org/428/Film-Video-and-Photo", section_cite="SF Rec & Park film/photo permit page (undated); Park Code §3.09 text not loaded",
    quote="any UAS flight that is on, from, within or over", verified_on=V, confidence="high", flags="Forum claim that §3.09 is takeoff/landing only is unverified and conflicts with department page.", lat=37.7694, lon=-122.4862, radius_m=2500)
add(id="ggnra-general", region="San Francisco / Marin", landowner="National Park Service", unit_name="Golden Gate National Recreation Area (e.g. Crissy Field)", jurisdiction_type="Federal (NPS)",
    takeoff_landing="Prohibited", overflight_note="Operating within GGNRA boundaries also prohibited (launch from outside to overfly: [unclear]).", permit_path="Written approval of the NPS Regional Director.", contact="GGNRA comms center 415-561-5510",
    source_url="https://www.nps.gov/goga/learn/management/superintendents-compendium.htm", section_cite="GGNRA Superintendent's Compendium 2025 (approved Dec 30, 2025), under 36 CFR 1.5",
    quote="Launching, landing, or operating an unmanned aircraft from or on lands and waters administered by the National Park Service within the boundaries of Golden Gate National Recreation Area is prohibited except as approved in writing by the Regional Director.",
    verified_on=V, confidence="high", flags="", lat=37.8040, lon=-122.4660, radius_m=1500)
add(id="ggnra-fort-funston", region="San Francisco", landowner="National Park Service", unit_name="Fort Funston designated UAS area", jurisdiction_type="Federal (NPS), designated area",
    takeoff_landing="Permitted", overflight_note="Only when no hang gliders or paragliders are flying. Federal airspace rules still apply.", permit_path="No permit; designated area under the compendium.", contact="GGNRA comms center 415-561-5510",
    source_url="https://www.nps.gov/goga/learn/management/superintendents-compendium.htm", section_cite="GGNRA Superintendent's Compendium 2025, UAS designated areas",
    quote="", verified_on=V, confidence="medium", flags="Exact boundary of the designated area not mapped. Check compendium text before relying.", lat=37.7140, lon=-122.5020, radius_m=400)
add(id="ggnra-tick-point", region="Marin", landowner="National Park Service", unit_name="Tick Point (Shoreline Hwy, north of Muir Beach Overlook)", jurisdiction_type="Federal (NPS), designated area",
    takeoff_landing="Permitted", overflight_note="Seasonal: closed Feb 1 to Jul 31. Federal airspace rules still apply.", permit_path="No permit; designated area, coast-side shoulder past mile marker 7.0.", contact="GGNRA comms center 415-561-5510",
    source_url="https://www.nps.gov/goga/learn/management/superintendents-compendium.htm", section_cite="GGNRA Superintendent's Compendium 2025, UAS designated areas",
    quote="except between February 1 and July 31", verified_on=V, confidence="medium", flags="Coordinates approximate. Seasonal closure must be shown in app.", lat=37.8700, lon=-122.5970, radius_m=300, closed_dates="02-01/07-31")
add(id="pore", region="Marin", landowner="National Park Service", unit_name="Point Reyes National Seashore", jurisdiction_type="Federal (NPS)",
    takeoff_landing="Prohibited", overflight_note="Operating within boundaries also prohibited.", permit_path="Written approval of the Superintendent.", contact="[PORE]",
    source_url="https://www.nps.gov/pore/learn/management/lawsandpolicies_superintendents_compendium.htm", section_cite="PORE Superintendent's Compendium (updated Nov 2025)",
    quote="Launching, landing, or operating an unmanned aircraft ... within the boundaries of Point Reyes National Seashore is prohibited except as approved in writing by the Superintendent.",
    verified_on=V, confidence="high", flags="", lat=38.0700, lon=-122.8800, radius_m=8000)
add(id="sp-mt-tam", region="Marin", landowner="California State Parks", unit_name="Mount Tamalpais State Park", jurisdiction_type="State park",
    takeoff_landing="Prohibited", overflight_note="[order text not read]", permit_path="Written exemption request to District Superintendent [unconfirmed for this order].", contact="415-388-2070",
    source_url="https://www.parks.ca.gov/?page_id=471", section_cite="Superintendent's Order 22-660-002 (cited on park page; order text not read)",
    quote="DRONES are prohibited at Mount Tamalpais State Park per Superintendent's Order 22-660-002.", verified_on=V, confidence="medium",
    flags="Bay Area District-wide order (Marin/Sonoma) still unverified. 'Airplane Hill' exception: secondary only.", lat=37.9050, lon=-122.6000, radius_m=3000)
add(id="marin-osd", region="Marin", landowner="Marin County Parks / Open Space District", unit_name="Marin County open space preserves", jurisdiction_type="County special district",
    takeoff_landing="Not verified", overflight_note="[unknown]", permit_path="[unknown]", contact="[Marin County Parks]",
    source_url="https://parks.marincounty.gov", section_cite="Reportedly MCOSD Code Appendix A (not read)", quote="", verified_on="", confidence="low", flags="Site 403. Snippet suggests drones not allowed.", lat=38.1450, lon=-122.5950, radius_m=1500)
add(id="sp-seacliff", region="Outside 9 counties (Santa Cruz)", landowner="California State Parks", unit_name="Seacliff State Beach drone field", jurisdiction_type="State beach, designated area",
    takeoff_landing="Permitted", overflight_note="Only above the field at the south end of the main day-use lot. Federal airspace rules still apply.", permit_path="No permit; designated field.", contact="831-685-6500",
    source_url="https://www.parks.ca.gov/?page_id=543", section_cite="Seacliff SB park page (undated)", quote="DRONES are only allowed above the field on the southern end of the primary day use parking lot.",
    verified_on=V, confidence="medium", flags="Coordinates approximate.", lat=36.9720, lon=-121.9150, radius_m=200)

with open(pathlib.Path(__file__).resolve().parent.parent / "data" / "rules.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(R)
print(len(R), "rows")

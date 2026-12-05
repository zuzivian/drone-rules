# Research brief: Southern California rules, wave 1b (targets 11–15, ranked)

These are the ranked targets that complete [`socal-wave1-brief.md`](socal-wave1-brief.md), which has targets 1–10. The process,
schema and conventions are the same.

**Output.** `data/research/socal_wave1b.jsonl`, plus a short summary. About 6–12 rows.

**How the targets were picked.** `scripts/rank_agencies.py --region ca` on the statewide build. This used SoCal CPAD from the
2026-12-05 fetch, `data/norcal-raw` f4fdab6, and counted State Parks district rows correctly. The largest uncited public agencies
not already covered by targets 1–10 or by an approved re-scope are below. Names come from CPAD; confirm them on the CPAD service.

## Targets

11. **City of San Diego** (`San Diego, City of`; 73k acres).
    - Units: Mission Trails Regional Park, San Pasqual Valley Agricultural and Open Space Preserve, and the reservoir open space
      (Barrett, El Capitan; CPAD lists the San Diego Public Utilities Department as manager).
    - Find: the San Diego Municipal Code parks chapter on model aircraft or drones, and the reservoir recreation rules.
12. **City of Los Angeles** (`Los Angeles, City of`; 16k acres, managed by the Department of Recreation and Parks).
    - Units: Griffith Park, Hansen Dam Recreation Area, O'Melveny Park, and the LADWP reservoir lands (e.g. Stone Canyon).
    - Find: Los Angeles Municipal Code (park rules, e.g. §63.44) on model aircraft or drones.
13. **Habitat conservation agencies in Riverside County.** For each, find its public-access rules for conserved land:
    - Western Riverside County Regional Conservation Authority (52k acres, mostly "Conserved Land").
    - Coachella Valley Conservation Commission (25.5k acres).
    - Note when the land is closed to the public, in which case the row is Not verified with that fact in flags.
14. **SoCal water districts with large recreation or reserve land:**
    - Imperial Irrigation District (106k acres, mostly the Salton Sea).
    - Vista Irrigation District (Lake Henshaw, 41k acres).
    - Metropolitan Water District of Southern California's SoCal reserves (Southwestern Riverside County Multi-Species Reserve,
      Lake Mathews–Estelle Mountain Reserve; CPAD lists the Riverside County Habitat Conservation Agency as manager).

    The existing `mwd-delta-islands` row is Delta-only.
15. **UC Natural Reserve System, SoCal units** (`University of California`): Boyd Deep Canyon Desert Research Center, Sedgwick
    Reserve, Sweeney Granite Mountains Desert Research Center, Motte Rimrock Reserve, and any other SoCal NRS units in CPAD.
    - Confirm each is an NRS reserve.
    - Return `uc-nature-reserves-norcal-v3`, listing all NorCal and SoCal units, under the same UCOP UAS policy, plus any
      reserve-specific rule.

## Not in scope
- Anything in targets 1–10.
- Rules to be re-scoped statewide by the reviewer: NPS 36 CFR 1.5, USFWS 50 CFR 27.34, CDFW wildlife areas 14 CCR 550, USACE
  36 CFR 327.4, Reclamation 43 CFR 423.
- Nonprofit and private land.

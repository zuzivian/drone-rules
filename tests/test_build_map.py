"""Tests for scripts/build_map.py on a small synthetic region (no network, no real data needed).
Run: python3 -I tests/test_build_map.py   (also run by `npm test`)

The fixture is two edge-matched "counties" outside the Bay Area with: a BLM holding (the Bay-scoped BLM rule must NOT
apply there), a Forest Service holding big enough to be stored once as a shared shape, a CPAD federal unit named
"... Wilderness", a Wilderness-layer polygon, FAA cells inside and outside the coverage, and one national-security area.
"""
import contextlib
import csv
import gzip
import importlib.util
import io
import json
import pathlib
import re
import shutil
import sys
import subprocess
import tempfile
import urllib.parse
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_map", REPO / "scripts" / "build_map.py")
bm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bm)

# Two counties sharing the edge x = -121.0 (same vertices on both sides, like TIGER), covering 2 x 1 degrees.
WEST = [[-122.0, 40.0], [-121.0, 40.0], [-121.0, 40.5], [-121.0, 41.0], [-122.0, 41.0], [-122.0, 40.0]]
EAST = [[-121.0, 40.0], [-120.0, 40.0], [-120.0, 41.0], [-121.0, 41.0], [-121.0, 40.5], [-121.0, 40.0]]


def box(w, s, e, n):
    return [[w, s], [e, s], [e, n], [w, n], [w, s]]


def feat(props, ring):
    return {"type": "Feature", "properties": props, "geometry": {"type": "Polygon", "coordinates": [ring]}}


def holding(hid, agency, level, unit, county, ring):
    return feat({"HOLDING_ID": hid, "UNIT_ID": hid, "UNIT_NAME": unit, "AGNCY_NAME": agency, "AGNCY_LEV": level,
                 "ACCESS_TYP": "Open Access", "CITY": "", "COUNTY": county, "ACRES": 100}, ring)


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def faa_cell(w, s, ceil):
    return feat({"CEILING": ceil, "MAP_EFF": "10/1/2026", "APT1_FAAID": "TST", "AIRSPACE_1": "D"}, box(w, s, w + 0.0083, s + 0.0083))


def expand_derived(R):
    """Python mirror of the map-data.js loader for managing-agency copies (base rule's fields, then the copy's own)."""
    for k, x in list(R.items()):
        if not x.get("derived_from") or x["derived_from"] not in R:
            continue
        b = R[x["derived_from"]]
        y = {**b, **x, **{c: "" for c in bm.DERIVED_CLEAR}, "radius_m": "0"}
        if y.get("overflight") not in ("Prohibited", "Permit needed"):
            y["overflight"] = "Not verified"
        y["flags"] = f"{x.get('flags_pre', '')} {b.get('flags', '')}".strip()
        y.pop("flags_pre", None)
        R[k] = y


class Fixture:
    def __init__(self, budgets=None, extra_rows=()):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        d = self.dir
        (d / "data" / "raw").mkdir(parents=True)
        (d / "app").mkdir()
        (d / "api").mkdir()
        for f in ("sw.js", "index.html", "about.html"):
            shutil.copy(REPO / "app" / f, d / "app" / f)
        shutil.copy(REPO / "data" / "cautions.json", d / "data" / "cautions.json")
        rows = list(csv.DictReader(open(REPO / "data" / "rules.csv", newline="")))
        cols = list(rows[0].keys())
        for extra in extra_rows:
            rows.append({c: "" for c in cols} | extra)
        with open(d / "data" / "rules.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        raw = d / "data" / "raw"
        gz = lambda name, obj: (raw / name).write_bytes(gzip.compress(json.dumps(obj).encode(), mtime=0))
        gz("counties.geojson.gz", fc([feat({"BASENAME": "Westco"}, WEST), feat({"BASENAME": "Eastco"}, EAST)]))
        gz("cpad.geojson.gz", fc([
            holding(1, "United States Bureau of Land Management", "Federal", "Test BLM Land", "Westco", box(-121.9, 40.1, -121.8, 40.2)),
            holding(2, "United States Forest Service", "Federal", "Test National Forest", "Eastco", box(-120.95, 40.05, -120.05, 40.95)),
            holding(3, "United States Forest Service", "Federal", "Test Peak Wilderness", "Eastco", box(-120.5, 40.5, -120.4, 40.6)),
            holding(4, "Test County Parks", "County", "Test County Park", "Westco", box(-121.5, 40.5, -121.49, 40.51)),
            holding(5, "United States Bureau of Land Management", "Federal", "Not In Region", "Kern", box(-121.7, 40.7, -121.6, 40.8)),
        ]))
        gz("faa.geojson.gz", fc([faa_cell(-121.5, 40.5, 100), faa_cell(-125.0, 40.5, 0)]))
        (raw / "nsufr.geojson").write_text(json.dumps(fc([feat({"FAA_ID": "X-DOD-TEST-SITE", "Floor": "Surface", "Ceiling": "400 ft"},
                                                              box(-121.3, 40.3, -121.29, 40.31))])))
        gz("airports.json.gz", {"elements": []})
        pt = lambda props, lon, lat: {"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [lon, lat]}}
        (raw / "faa_apt.geojson").write_text(json.dumps(fc([
            pt({"NAME": "QUIET FIELD", "IDENT": "Q01", "TYPE_CODE": "AD", "OPERSTATUS": "OPERATIONAL"}, -121.40, 40.40),  # advisory
            pt({"NAME": "TOWER FIELD", "IDENT": "TST", "TYPE_CODE": "AD"}, -121.496, 40.504),   # under the FAA grid cell: controlled
            pt({"NAME": "HOSPITAL", "IDENT": "H1", "TYPE_CODE": "HP"}, -121.60, 40.60),          # heliport: skipped
            pt({"NAME": "OLD STRIP", "IDENT": "X1", "TYPE_CODE": "AD", "OPERSTATUS": "CLOSED INDEFINITELY"}, -121.70, 40.70),
            pt({"NAME": "FAR AWAY", "IDENT": "F1", "TYPE_CODE": "AD"}, -125.0, 40.5),            # outside the coverage
        ])))
        gz("wild.geojson.gz", fc([feat({"WILDERNESSNAME": "Layer Lakes", "AGENCY": "FS", "_src": 0}, box(-121.2, 40.8, -121.1, 40.9)),
                                   feat({"wildernessname": "Lower Field", "_src": 0}, box(-121.8, 40.6, -121.7, 40.7)),  # lowercase fields (USFS EDW)
                                   feat({"NAME": "Layer Lakes Wilderness", "_src": 1}, box(-121.2, 40.8, -121.1, 40.9))]))  # same one, 2nd layer
        self.regions = {"active": "test", "regions": {
            "bay": bm.REGIONS["regions"]["bay"], "norcal": bm.REGIONS["regions"]["norcal"], "socal": bm.REGIONS["regions"]["socal"], "ca": bm.REGIONS["regions"]["ca"],
            "test": {"label": "Test Region", "long": "the two test counties", "counties": ["Westco", "Eastco"], "bbox": [-122, 40, -120, 41],
                     "raw": {"cpad": "cpad.geojson.gz", "counties": "counties.geojson.gz", "faa": "faa.geojson.gz", "nsufr": "nsufr.geojson",
                             "airports": "airports.json.gz", "faa_airports": "faa_apt.geojson", "wilderness": "wild.geojson.gz", "population": None},
                     "search_groups": {"w": ["Westco"], "e": ["Eastco"]}}},
            "budgets": budgets or bm.REGIONS["budgets"]}

    def build(self):
        saved = bm.ROOT, bm.RAW, bm.REGIONS
        bm.ROOT, bm.RAW, bm.REGIONS = self.dir, self.dir / "data" / "raw", self.regions
        try:
            bm.main([])
        finally:
            bm.ROOT, bm.RAW, bm.REGIONS = saved
        s = (self.dir / "app" / "map-data.js").read_text()
        self.map = json.loads(s[len("window.MAP = "):s.index(";\n")])
        self.compact_rules = {k: dict(v) for k, v in self.map["rules"].items()}
        for k, v in self.map["rules"].items():  # the map-data.js loader restores auto rules' ids from their keys
            if v.get("auto") == "yes":
                v.setdefault("id", k)
        expand_derived(self.map["rules"])
        ct = self.map.pop("caution_text", [])  # as the map-data.js loader does: caution text back from its index
        for c in self.map["cautions"]:
            if "dt" in c:
                c["detail"] = ct[c.pop("dt")]
            if "su" in c:
                c["source_url"] = ct[c.pop("su")]
        self.detail = json.loads((self.dir / "app" / "rules-detail.json").read_text())
        self.map["history"] = self.detail.get("_history", {})  # as the app does once tiles load
        for k, d in self.detail.items():  # as the app does once tiles load
            if k in self.map["rules"]:
                self.map["rules"][k].update(d)
        self.sizes = json.loads((self.dir / "data" / "weekly" / "sizes.json").read_text())
        self.areas = {}
        for f in list((self.dir / "app" / "tiles").glob("*.json")) + list((self.dir / "app" / "tiles" / "s").glob("*.json")):
            for a in bm.decode_tile(json.loads(f.read_text()))["areas"]:
                self.areas[a["id"]] = a
        return self


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = Fixture().build()

    def rule_of(self, area_id):
        return self.fx.map["rules"][self.fx.areas[area_id]["rule"]]

    def test_coverage_is_union_of_counties(self):
        cov = self.fx.map["counties"]
        self.assertEqual(self.fx.sizes["coverage"], "union")
        self.assertEqual(len(cov), 1)
        self.assertEqual(len(cov[0]["outer"]), 1, "two edge-matched counties make one outline")
        self.assertAlmostEqual(abs(bm.signed_area(cov[0]["outer"][0])), 2.0, places=6)
        self.assertEqual(self.fx.map["meta"]["region"]["label"], "Test Region")

    def test_bay_scoped_agency_rule_does_not_spread(self):
        # blm-general was researched for the Bay counties only: outside them BLM land is an automatic Not verified.
        r = self.rule_of("cpad-1")
        self.assertNotEqual(r["id"], "blm-general")
        self.assertEqual(r.get("auto"), "yes")
        self.assertEqual(r.get("takeoff_landing", "Not verified"), "Not verified")

    def test_agency_rules_meta_says_where_researched(self):
        ar = self.fx.map["meta"]["agency_rules"]
        self.assertEqual(dict(ar["United States Bureau of Land Management"])["blm-general"], "the nine Bay Area counties")

    def test_auto_rules_are_compacted_and_expand(self):
        r = self.fx.map["rules"][self.fx.areas["cpad-4"]["rule"]]
        self.assertNotIn("takeoff_landing", r, "index stores only what differs")
        js = (self.fx.dir / "app" / "map-data.js").read_text()
        self.assertIn("takeoff_landing:'Not verified'", js)
        self.assertIn("R[k].auto==='yes'", js)

    def test_holdings_outside_region_counties_are_dropped(self):
        self.assertNotIn("cpad-5", self.fx.areas)

    def test_wilderness_overlay_is_prohibited(self):
        wild = [a for a in self.fx.areas.values() if a["kind"] == "wilderness"]
        names = sorted(a["name"] for a in wild)
        self.assertEqual(names, ["Layer Lakes Wilderness", "Lower Field Wilderness", "Test Peak Wilderness"])
        for a in wild:
            r = self.fx.map["rules"][a["rule"]]
            self.assertEqual(r["takeoff_landing"], "Prohibited")
            self.assertTrue(r["source_url"] and r["verified_on"], "a no-launch rule still needs a citation and date")

    def test_big_area_is_a_shared_shape(self):
        shape = self.fx.dir / "app" / "tiles" / "s" / "cpad-2.json"
        self.assertTrue(shape.exists())
        refs = [k for k in self.fx.map["meta"]["tiles"]
                if "cpad-2" in json.loads((self.fx.dir / "app" / "tiles" / f"{k}.json").read_text()).get("shapes", [])]
        self.assertGreaterEqual(len(refs), bm.SHAPE_MIN_TILES)
        for k in refs:
            t = bm.decode_tile(json.loads((self.fx.dir / "app" / "tiles" / f"{k}.json").read_text()))
            self.assertNotIn("cpad-2", [a["id"] for a in t["areas"]], "stored once, not copied into each tile")

    def test_faa_cells_outside_coverage_dropped(self):
        cells = [c for k in self.fx.map["meta"]["tiles"] for c in bm.decode_tile(json.loads((self.fx.dir / "app" / "tiles" / f"{k}.json").read_text()))["faa"]]
        self.assertEqual(len(cells), 1)
        self.assertEqual(cells[0][4], 100)

    def test_federal_no_fly_in_index(self):
        ns = [c for c in self.fx.map["cautions"] if c["id"] == "X-DOD-TEST-SITE"]
        self.assertEqual(len(ns), 1)
        self.assertEqual(ns[0]["severity"], "no")

    def test_tfr_area_and_copy(self):
        area = json.loads((self.fx.dir / "api" / "_area.json").read_text())
        self.assertEqual(area, [-122.31, 39.69, -119.69, 41.31])
        about = (self.fx.dir / "app" / "about.html").read_text()
        self.assertIn("<!--region-long-->the two test counties<!--/region-long-->", about)
        self.assertIn("<title>Can I launch here? Test Region drone rules map", (self.fx.dir / "app" / "index.html").read_text())

    def test_faa_airport_points_feed_only_the_advisory(self):
        apts = self.fx.map["uncontrolled_airports"]
        self.assertEqual([a["code"] for a in apts], ["Q01"], "only the open, uncontrolled, in-coverage aerodrome")
        a = apts[0]
        self.assertIn("advisory only", a["src"])
        self.assertEqual(a["name"], "Quiet Field")
        self.assertFalse(any(x["kind"] == "airport" for x in self.fx.areas.values()), "a point never becomes airport property")
        self.assertEqual((a["pt"], a["r"]), ([-121.4, 40.4], 1000))  # map-data.js builds the 1 km stand-in circle on load
        self.assertNotIn("outer", a)
        js = (self.fx.dir / "app" / "map-data.js").read_text()
        self.assertIn("uncontrolled_airports", js.split(";\n", 1)[1])

    def test_search_single_file_under_budget(self):
        self.assertEqual(self.fx.map["meta"]["search"], ["search.json"])


class BudgetAndShardTest(unittest.TestCase):
    def test_search_shards_by_county_group_when_over_budget(self):
        b = dict(bm.REGIONS["budgets"], search_gz_kb_per_file=0)
        fx = Fixture(budgets=b)
        with self.assertRaises(SystemExit):  # shards are still over a 0 KB budget, so the build fails
            fx.build()
        files = sorted(p.name for p in (fx.dir / "app" / "search").glob("*.json"))
        self.assertEqual(files, ["e.json", "w.json"])

    def test_missing_faa_airports_is_a_warning_not_a_failure(self):
        fx = Fixture()
        (fx.dir / "data" / "raw" / "faa_apt.geojson").unlink()
        fx.build()
        self.assertEqual(fx.map["uncontrolled_airports"], [])
        self.assertTrue(any("faa_apt.geojson" in w for w in fx.sizes["warnings"]))

    def test_tile_budget_fails_build(self):
        fx = Fixture(budgets=dict(bm.REGIONS["budgets"], tile_max_kb=0))
        with self.assertRaises(SystemExit) as cm:
            fx.build()
        self.assertIn("largest tile", str(cm.exception))

    def test_overlapping_scopes_clash(self):
        row = {"id": "blm-test-statewide", "landowner": "BLM", "agency_match": "United States Bureau of Land Management", "scope": "statewide",
               "unit_name": "x", "takeoff_landing": "Not verified", "overflight": "Not verified", "radius_m": "0"}
        with self.assertRaises(SystemExit) as cm:
            Fixture(extra_rows=[row]).build()
        self.assertIn("overlapping scope", str(cm.exception))

    def test_county_scope_applies_only_there(self):
        row = {"id": "blm-test-westco", "landowner": "BLM", "agency_match": "United States Bureau of Land Management", "scope": "county:Westco",
               "unit_name": "x", "takeoff_landing": "Not verified", "overflight": "Not verified", "radius_m": "0"}
        fx = Fixture(extra_rows=[row]).build()
        self.assertEqual(fx.areas["cpad-1"]["rule"], "blm-test-westco")


class ScopeTest(unittest.TestCase):
    def test_scopes(self):
        self.assertIn("Marin", bm.rule_scope({"id": "x", "scope": ""}))
        self.assertNotIn("Shasta", bm.rule_scope({"id": "x", "scope": ""}))
        ex = bm.rule_scope({"id": "x", "scope": "norcal-ex-bay"})
        self.assertIn("Shasta", ex)
        self.assertNotIn("Marin", ex)
        self.assertEqual(len(ex), 39)
        self.assertIsNone(bm.rule_scope({"id": "x", "scope": "statewide"}))
        with self.assertRaises(SystemExit):
            bm.rule_scope({"id": "x", "scope": "everywhere"})


class TileFormatTest(unittest.TestCase):
    def test_v2_round_trip(self):
        areas = [{"id": "cpad-77", "name": "Park", "rule": "auto-x", "kind": "park", "owner": "City of X", "access": "", "city": "X",
                  "county": "Westco", "geom_source": "CPAD holding 77 (GreenInfo Network)", "outer": [box(0, 0, 1, 1)], "inner": [], "pt": [0.5, 0.5]},
                 {"id": "wild-a-0", "name": "A Wilderness", "rule": "wilderness", "kind": "wilderness", "owner": "FS", "access": "",
                  "city": "", "geom_source": "Federal Wilderness boundary", "outer": [box(0, 0, 2, 2)], "inner": [box(0.5, 0.5, 0.6, 0.6)], "pt": [1, 1]}]
        enc = bm.encode_tile({"areas": areas, "faa": [[0, 0, 1, 1, 100, "TST", "D"]], "shapes": ["cpad-9"]})
        self.assertEqual(enc["v"], 2)
        self.assertIsNone(enc["a"][0][8], "CPAD source string is rebuilt from the id, not stored")
        dec = bm.decode_tile(json.loads(json.dumps(enc)))
        self.assertEqual(dec["areas"], areas)
        self.assertEqual(dec["shapes"], ["cpad-9"])
        self.assertEqual(dec["faa"][0][4], 100)


class ManagingAgencyTest(unittest.TestCase):
    """CPAD MNG_AGNCY: an unresearched owner's land takes the managing agency's rule only if that rule is Prohibited or
    Permit needed (never Permitted), and it is labeled as the managing agency's rule."""
    @classmethod
    def setUpClass(cls):
        mk = lambda rid, ag, st: {"id": rid, "landowner": ag, "agency_match": ag, "scope": "county:Westco", "unit_name": "x",
                                  "takeoff_landing": st, "overflight": "Not verified", "source_url": "https://example.gov/rules",
                                  "verified_on": "2026-12-04", "confidence": "high", "quote": "q", "radius_m": "0"}
        rows = [mk("mgr-no-test", "Strict Parks Dept", "Prohibited"), mk("mgr-yes-test", "Lenient Parks Dept", "Permitted")]
        rows[0]["overflight"] = "Permitted"  # a manager's "yes" for flying over must not pass on either
        fx = Fixture(extra_rows=rows)
        raw = fx.dir / "data" / "raw" / "cpad.geojson.gz"
        d = json.loads(gzip.decompress(raw.read_bytes()))
        h = lambda hid, owner, mgr, ring: (lambda f: (f["properties"].__setitem__("MNG_AGNCY", mgr), f)[1])(
            holding(hid, owner, "Special District", f"Unit {hid}", "Westco", ring))
        d["features"] += [h(6, "Test Water District", "Strict Parks Dept", box(-121.3, 40.2, -121.29, 40.21)),
                          h(7, "Other Water District", "Lenient Parks Dept", box(-121.2, 40.2, -121.19, 40.21)),
                          h(8, "Third District", "Third District", box(-121.1, 40.2, -121.09, 40.21))]
        raw.write_bytes(gzip.compress(json.dumps(d).encode(), mtime=0))
        cls.fx = fx.build()

    def test_prohibited_manager_rule_is_applied_and_labeled(self):
        r = self.fx.map["rules"][self.fx.areas["cpad-6"]["rule"]]
        self.assertEqual(r["takeoff_landing"], "Prohibited")
        self.assertEqual(r["derived_from"], "mgr-no-test")
        self.assertEqual(r["landowner"], "Test Water District")
        self.assertIn("Rule of the managing agency (Strict Parks Dept), applied because it operates this land", r["jurisdiction_type"])
        self.assertIn("not a researched rule of Test Water District", r["flags"])
        self.assertTrue(r["source_url"] and r["verified_on"])
        self.assertEqual(r["overflight"], "Not verified")

    def test_permitted_manager_rule_is_never_inferred(self):
        r = self.fx.map["rules"][self.fx.areas["cpad-7"]["rule"]]
        self.assertEqual(r.get("auto"), "yes")
        self.assertEqual(r.get("takeoff_landing", "Not verified"), "Not verified")

    def test_same_owner_and_manager_is_unchanged(self):
        self.assertEqual(self.fx.map["rules"][self.fx.areas["cpad-8"]["rule"]].get("auto"), "yes")

    def test_no_inferred_rule_is_permitted(self):
        for r in self.fx.map["rules"].values():
            if r.get("derived_from"):
                self.assertIn(r["takeoff_landing"], ("Prohibited", "Permit needed"))
        self.assertEqual(self.fx.sizes["managed_by_inference"], {"Prohibited": 1, "Permit needed": 0})


class ManagerOverNotVerifiedTest(unittest.TestCase):
    """Extension: an owner whose own researched rule is Not verified takes an order-based, cited Prohibited / Permit needed
    rule of the agency managing its land. Never over a definite owner answer, never from a FAQ/brochure-based rule."""
    @classmethod
    def setUpClass(cls):
        mk = lambda rid, ag, st, cite: {"id": rid, "landowner": ag, "agency_match": ag, "scope": "county:Westco", "unit_name": "x",
                                        "takeoff_landing": st, "overflight": "Not verified", "source_url": "https://example.gov/rules",
                                        "verified_on": "2026-12-04", "confidence": "high", "quote": "q", "radius_m": "0",
                                        "section_cite": cite, "flags": "Base flags."}
        rows = [mk("ord-mgr", "Order Parks Dept", "Prohibited", "Park District Ordinance No. 12, Sec. 4"),
                mk("faq-mgr", "Faq Parks Dept", "Prohibited", "Parks FAQ page"),
                mk("nv-owner", "Unclear Water District", "Not verified", ""),
                mk("pn-owner", "Permit Water District", "Permit needed", "Water District Code Sec. 2"),
                mk("yes-owner", "Open Water District", "Permitted", "Water District Code Sec. 3")]
        fx = Fixture(extra_rows=rows)
        raw = fx.dir / "data" / "raw" / "cpad.geojson.gz"
        d = json.loads(gzip.decompress(raw.read_bytes()))
        h = lambda hid, owner, mgr, x: (lambda f: (f["properties"].__setitem__("MNG_AGNCY", mgr), f)[1])(
            holding(hid, owner, "Special District", f"Unit {hid}", "Westco", box(x, 40.2, x + 0.01, 40.21)))
        d["features"] += [h(11, "Unclear Water District", "Order Parks Dept", -121.3),   # extension applies
                          h(12, "Unclear Water District", "Faq Parks Dept", -121.25),    # manager rule not order-based: stays
                          h(13, "Permit Water District", "Order Parks Dept", -121.2),    # definite owner answer: never overridden
                          h(14, "Open Water District", "Order Parks Dept", -121.15),     # Permitted owner + operator's order-based ban: ban wins
                          h(15, "Open Water District", "Faq Parks Dept", -121.1)]        # ... but not a FAQ-based ban
        raw.write_bytes(gzip.compress(json.dumps(d).encode(), mtime=0))
        cls.fx = fx.build()
        cls.rule = lambda self, hid: self.fx.map["rules"][self.fx.areas[f"cpad-{hid}"]["rule"]]

    def test_order_based_manager_overrides_owner_not_verified_and_says_so(self):
        r = self.rule(11)
        self.assertEqual((r["takeoff_landing"], r["derived_from"], r["owner_rule"]), ("Prohibited", "ord-mgr", "nv-owner"))
        self.assertTrue(r["jurisdiction_type"].startswith("Owner's own rule: not verified. Rule of the managing agency (Order Parks Dept)"))
        self.assertIn("own rule (nv-owner) is researched but not verified", r["flags"])
        self.assertTrue(r["flags"].endswith("Base flags."))
        self.assertEqual(r["landowner"], "Unclear Water District")
        self.assertTrue(r["id"].endswith("-nv"))

    def test_faq_based_manager_rule_does_not_override(self):
        self.assertEqual(self.fx.areas["cpad-12"]["rule"], "nv-owner")
        self.assertEqual(self.fx.areas["cpad-15"]["rule"], "yes-owner", "a Permitted owner answer yields only to an order-based ban")

    def test_manager_ban_beats_owner_permit_but_never_a_yes_owner_is_loosened(self):
        # SoCal wave 3 (no-loosening rule): over an owner's Permit needed, the manager's cited ban applies (stricter).
        r = self.rule(13)
        self.assertEqual((r["takeoff_landing"], r["owner_status"], r["owner_rule"]), ("Prohibited", "Permit needed", "pn-owner"))
        self.assertTrue(r["jurisdiction_type"].startswith("Owner's own rule: permit needed. Rule of the managing agency"))
        # Strict "most restrictive wins" (Sinny, 2026-12-06): the operator's cited, order-based ban also beats an owner's
        # Permitted, as a labeled copy that names both sources. Never the reverse.
        y = self.rule(14)
        self.assertEqual((y["takeoff_landing"], y["owner_status"], y["owner_rule"]), ("Prohibited", "Permitted", "yes-owner"))
        self.assertTrue(y["id"].endswith("-p"))
        self.assertEqual(y["owner_cite"], "Water District Code Sec. 3")
        self.assertTrue(y["jurisdiction_type"].startswith("Owner's own rule: allowed. Rule of the managing agency (Order Parks Dept)"))

    def test_index_stores_only_what_differs(self):
        c = self.fx.compact_rules[self.fx.areas["cpad-11"]["rule"]]
        self.assertNotIn("quote", c)
        self.assertNotIn("source_url", c)
        self.assertIn("ord-mgr", self.fx.map["rules"], "base rule shipped for the copy")

    def test_order_based_filter(self):
        ok = lambda cite, conf="high": bm.order_based({"source_url": "u", "verified_on": "d", "confidence": conf, "section_cite": cite})
        self.assertTrue(ok("14 CCR 550(aa)"))
        self.assertTrue(ok("Superintendent's Compendium (approved 6/8/2026), 36 CFR 1.5"))
        self.assertTrue(ok("DCMC 12.36.050(P) (Ord. 1402)"))
        self.assertFalse(ok("EBMUD Trail Use Permits FAQ"))
        self.assertFalse(ok("Park page, citing the District Superintendent's order"))
        self.assertFalse(ok("Park Code §3.09 text not loaded"))
        self.assertFalse(ok("City open space Rules & Regulations web page"))
        self.assertFalse(ok("14 CCR 550(aa)", conf="low"))


class NlcsBoundaryTest(unittest.TestCase):
    """A BLM area with no CPAD unit (Alabama Hills): BLM holdings mostly inside its NLCS boundary take the row's rule."""
    @classmethod
    def setUpClass(cls):
        fx = Fixture()  # uses the real blm-bishop-alabama-hills row (unit "Alabama Hills Recreation Area")
        fx.regions["regions"]["test"]["raw"]["nlcs"] = "nlcs.geojson"
        (fx.dir / "data" / "raw" / "nlcs.geojson").write_text(json.dumps(fc([
            feat({"NLCS_NAME": "Alabama Hills National Scenic Area"}, box(-121.95, 40.05, -121.75, 40.25)),
            feat({"NLCS_NAME": "Some Other Monument"}, box(-121.7, 40.6, -121.5, 40.9))])))
        raw = fx.dir / "data" / "raw" / "cpad.geojson.gz"
        d = json.loads(gzip.decompress(raw.read_bytes()))
        blm = "United States Bureau of Land Management"
        d["features"] += [holding(21, blm, "Federal", "Straddling BLM", "Westco", box(-121.80, 40.1, -121.6, 40.2)),
                          holding(22, "Test County Parks", "County", "County Bit", "Westco", box(-121.9, 40.21, -121.89, 40.22))]
        raw.write_bytes(gzip.compress(json.dumps(d).encode(), mtime=0))
        cls.fx = fx.build()

    def test_blm_holding_inside_takes_the_area_rule(self):
        # holding 1 (fixture "Test BLM Land", box -121.9..-121.8 x 40.1..40.2) lies inside the Alabama Hills box
        self.assertEqual(self.fx.areas["cpad-1"]["rule"], "blm-bishop-alabama-hills")
        self.assertEqual(self.fx.sizes["nlcs_holdings"], 1)

    def test_straddling_holding_and_other_owners_keep_their_rule(self):
        self.assertNotEqual(self.fx.areas["cpad-21"]["rule"], "blm-bishop-alabama-hills")   # mostly outside the boundary
        self.assertNotEqual(self.fx.areas["cpad-22"]["rule"], "blm-bishop-alabama-hills")   # not BLM land

    def test_missing_nlcs_file_is_a_warning(self):
        self.assertFalse(any("nlcs" in w for w in self.fx.sizes["warnings"]))
        fx = Fixture()
        fx.regions["regions"]["test"]["raw"]["nlcs"] = "nlcs.geojson"
        fx.build()
        self.assertTrue(any("nlcs.geojson missing" in w for w in fx.sizes["warnings"]))
        self.assertEqual(fx.sizes["nlcs_holdings"], 0)

    def test_fetch_names_match_build_mapping(self):
        spec = importlib.util.spec_from_file_location("weekly", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        self.assertEqual(set(wk.NLCS_NAMES), set(bm.NLCS_UNITS))
        self.assertIn("blm_nlcs_norcal.geojson", wk.region_sources("norcal"))


class QuoteMatchTest(unittest.TestCase):
    """2026-12-22: scanned PDFs run words together ('ofany'), so quote_found also matches a fragment with spaces removed;
    '…' still splits a quote that skips subsections. A fragment must still appear whole."""
    def test_quote_found(self):
        spec = importlib.util.spec_from_file_location("weekly_q", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        q = "No person shall engage or abet in the playing of any game"
        self.assertTrue(wk.quote_found(q, "No person shall engage or abet in the playing ofany game involving"))
        self.assertFalse(wk.quote_found(q, "No person shall engage in the playing of any game"))
        self.assertTrue(wk.quote_found("prohibited: … (x) Unmanned Aircraft.", "prohibited: (a) x (w) y (x) Unmanned Aircraft. No"))
        self.assertFalse(wk.quote_found("prohibited: (x) Unmanned Aircraft.", "prohibited: (a) x (w) y (x) Unmanned Aircraft. No"))
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.assertIn("City: … (x) Unmanned Aircraft.", rows["city-watsonville-parks"]["quote"])
        self.assertIn("are prohibited: … (b) Camping", rows["fmfcd-basins"]["quote"])


class WeeklyTimeBudgetTest(unittest.TestCase):
    """2026-12-08: the first statewide weekly run was cancelled at weekly.yml's 40-minute job limit, still inside
    'weekly.py fetch'. fetch and check now have time budgets: sources the budget doesn't reach keep last week's committed
    data (status skipped-budget, which doesn't hold the deploy) and go first next week; rows check doesn't reach keep
    their machine columns (freshness is never extended without a check)."""
    def load(self):
        spec = importlib.util.spec_from_file_location("weekly_budget", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        tmp = pathlib.Path(tempfile.mkdtemp())
        wk.RAW, wk.STATE = tmp / "raw", tmp / "weekly"
        wk.RAW.mkdir(); wk.STATE.mkdir()
        return wk, tmp

    def fc(self, n):
        return json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": None}] * n}).encode()

    def test_fetch_budget_skips_and_rotates(self):
        wk, tmp = self.load()
        calls = []
        def slow():
            calls.append("slow"); wk._DEADLINE = wk.time.monotonic() - 1  # this source uses up the budget
            return self.fc(3)
        def never():
            calls.append("never"); return self.fc(3)
        def mid_source():
            calls.append("mid"); wk._DEADLINE = wk.time.monotonic() - 1  # the budget runs out during this source...
            wk.sleep(5); return self.fc(3)  # ...so its next backoff stops it
        (wk.RAW / "b.geojson").write_bytes(self.fc(2))
        (wk.STATE / "fetch.json").write_text(json.dumps({"a.geojson": {"fetched_at": "2026-12-01"}, "b.geojson": {"fetched_at": "2026-11-24"}}))
        wk.SOURCES = {}
        wk.region_sources = lambda name=None: {"a.geojson": slow, "b.geojson": mid_source, "c.geojson": never}
        wk.REGIONS = {"active": "x", "regions": {"x": {"raw": {}}}, "prefetch": []}
        with contextlib.redirect_stdout(io.StringIO()):
            wk.fetch(["--no-legacy", "--budget-min", "1"])
        res = json.loads((wk.STATE / "fetch.json").read_text())
        self.assertEqual(res["a.geojson"]["status"], "skipped-budget"); self.assertNotIn("slow", calls)  # budget gone before it
        self.assertEqual(res["a.geojson"]["fetched_at"], "2026-12-01")
        # Order: never recorded (c) first, then oldest (b), then a.
        self.assertEqual(calls[0], "never")
        self.assertEqual(res["c.geojson"]["status"], "updated"); self.assertEqual(res["c.geojson"]["fetched_at"], wk.TODAY)
        self.assertEqual(calls[1], "mid")
        self.assertEqual(res["b.geojson"]["status"], "skipped-budget")  # stopped mid-source: old file untouched
        self.assertEqual((wk.RAW / "b.geojson").read_bytes(), self.fc(2)); self.assertEqual(res["b.geojson"]["fetched_at"], "2026-11-24")
        self.assertIsNone(wk._DEADLINE)
        # Skipped sources don't hold the deploy (their data is last week's, already deployed); errors still do.
        (wk.STATE / "check.json").write_text("[]")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            wk.report()
        guard = json.loads((wk.STATE / "guard.json").read_text())
        self.assertTrue(guard["auto_deploy"], guard)
        self.assertIn("tried first next week", out.getvalue() + (wk.STATE / f"{wk.TODAY}.md").read_text())

    def test_socal_osm_airports_failure_is_optional_and_keeps_the_old_file(self):
        """2026-12-08 run: Overpass answered 502 for SoCal airport outlines. That input is optional (regions.json raw
        'optional'; FAA airport points still give the advisories): the old file stays, and it doesn't hold the deploy."""
        wk, tmp = self.load()
        self.assertIn("osm_socal_airports.json.gz", wk.REGIONS["regions"]["socal"]["raw"]["optional"])
        name = "osm_socal_airports.json.gz"
        old = gzip.compress(json.dumps({"elements": [{"type": "way", "id": 1}]}).encode(), 9, mtime=0)
        (wk.RAW / name).write_bytes(old)
        def overpass_down():
            raise RuntimeError("overpass: overpass-api.de: HTTP Error 502: Bad Gateway")
        wk.SOURCES = {}
        wk.region_sources = lambda n=None: {name: overpass_down, "cpad_socal.geojson.gz": lambda: self.fc(3)}
        wk.REGIONS = dict(wk.REGIONS, prefetch=[])
        with contextlib.redirect_stdout(io.StringIO()):
            wk.fetch(["--no-legacy", "--region", "socal"])
        res = json.loads((wk.STATE / "fetch.json").read_text())
        self.assertEqual(res[name]["status"], "error-optional")
        self.assertEqual((wk.RAW / name).read_bytes(), old)  # never replaced by an empty layer
        (wk.STATE / "check.json").write_text("[]")
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        self.assertTrue(json.loads((wk.STATE / "guard.json").read_text())["auto_deploy"])

    def test_check_budget_leaves_unreached_rows_unchanged(self):
        wk, tmp = self.load()
        wk.ROOT = tmp
        (tmp / "data").mkdir()
        rows = [{"id": "old", "source_url": "https://a.example/x", "quote": "", "auto_checked_on": "2026-11-01", "auto_status": "match", "source_hash": "h1"},
                {"id": "new", "source_url": "https://b.example/y", "quote": "", "auto_checked_on": "2026-11-24", "auto_status": "match", "source_hash": "h2"}]
        with open(tmp / "data" / "rules.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]) + ["pilot_confirmed_on", "pilot_reports"]); w.writeheader(); w.writerows(rows)
        seen = []
        def fake_get(url, data=None, timeout=90):
            seen.append(url); wk._DEADLINE = wk.time.monotonic() - 1
            return 200, "text/html", b"<p>page</p>"
        wk.get = fake_get
        with contextlib.redirect_stdout(io.StringIO()):
            wk.check()
        self.assertEqual(seen, ["https://a.example/x"])  # oldest check first; budget then runs out
        after = {r["id"]: r for r in csv.DictReader(open(tmp / "data" / "rules.csv", newline=""))}
        self.assertEqual(after["old"]["auto_checked_on"], wk.TODAY)
        self.assertEqual((after["new"]["auto_checked_on"], after["new"]["auto_status"]), ("2026-11-24", "match"))
        self.assertIn(["new", "not-checked", "https://b.example/y"], json.loads((wk.STATE / "check.json").read_text()))


class CheckerStatusTest(unittest.TestCase):
    """2026-12-08 review of the first statewide check: (b) a quote not found on a document-viewer page (Laserfiche,
    Granicus, AgendaCenter) is "unreadable", not "missing-quote"; (c) a page edited since the last check is "page-edited",
    which never extends freshness and stays until the row is re-verified. Only "match" extends (route-core lastChecked)."""
    QUOTE = "Drones are prohibited in all parks."
    PAGE = b"<p>Rules. Drones are prohibited in all parks. More text.</p>"

    def run_check(self, rows, page=None):
        spec = importlib.util.spec_from_file_location("weekly_status", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        tmp = pathlib.Path(tempfile.mkdtemp())
        wk.ROOT, wk.STATE = tmp, tmp / "weekly"
        (tmp / "data").mkdir()
        cols = ["id", "source_url", "quote_url", "quote", "verified_on", "auto_checked_on", "auto_status", "source_hash", "pilot_confirmed_on", "pilot_reports"]
        with open(tmp / "data" / "rules.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows([{c: r.get(c, "") for c in cols} for r in rows])
        wk.get = lambda url, data=None, timeout=90: (200, "text/html", page or self.PAGE)
        with contextlib.redirect_stdout(io.StringIO()):
            wk.check()
        after = {r["id"]: r for r in csv.DictReader(open(tmp / "data" / "rules.csv", newline=""))}
        out = {c[0]: c[1] for c in json.loads((wk.STATE / "check.json").read_text())}
        return wk, after, out

    def h(self, wk, page=None):
        return wk.hashlib.sha256(wk.norm(wk.page_text("text/html", page or self.PAGE)).encode()).hexdigest()[:16]

    def test_viewer_page_is_unreadable_not_missing(self):
        rows = [{"id": "lf", "source_url": "https://x.gov/WebLink/DocView.aspx?id=1", "quote": "Not on the shell"},
                {"id": "gr", "source_url": "https://x.granicus.com/MetaViewer.php?clip_id=1", "quote": "Not on the shell"},
                {"id": "plain", "source_url": "https://x.gov/rules", "quote": "Not on the page"},
                {"id": "lf-ok", "source_url": "https://y.gov/WebLink/DocView.aspx?id=2", "quote": self.QUOTE}]
        wk, after, out = self.run_check(rows)
        self.assertEqual((out["lf"], out["gr"], out["plain"], out["lf-ok"]), ("unreadable", "unreadable", "missing-quote", "match"))
        self.assertEqual(after["lf"]["auto_status"], "unreadable")
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        md = next(wk.STATE.glob("*.md")).read_text() if list(wk.STATE.glob("*.md")) else ""
        review = md.split("### Review", 1)[1].split("<details>", 1)[0] if "### Review" in md else ""
        self.assertNotIn("`lf`", review); self.assertIn("`plain`", review)

    def test_page_edit_does_not_extend_and_sticks_until_reverified(self):
        spec = importlib.util.spec_from_file_location("weekly_h", REPO / "scripts" / "weekly.py")
        wk0 = importlib.util.module_from_spec(spec); spec.loader.exec_module(wk0)
        h = self.h(wk0)
        base = {"source_url": "https://x.gov/rules", "quote": self.QUOTE, "verified_on": "2026-10-01"}
        rows = [dict(base, id="same", auto_checked_on="2026-11-24", auto_status="match", source_hash=h),
                dict(base, id="edited", auto_checked_on="2026-11-24", auto_status="match", source_hash="0000000000000000"),
                dict(base, id="pending", auto_checked_on="2026-11-24", auto_status="page-edited", source_hash=h),
                dict(base, id="reverified", verified_on="2026-12-01", auto_checked_on="2026-11-24", auto_status="page-edited", source_hash=h),
                dict(base, id="first", auto_checked_on="", auto_status="", source_hash="")]
        wk, after, out = self.run_check(rows)
        self.assertEqual(out, {"same": "match", "edited": "page-edited", "pending": "page-edited-pending", "reverified": "match", "first": "match"})
        self.assertEqual({k: v["auto_status"] for k, v in after.items()},
                         {"same": "match", "edited": "page-edited", "pending": "page-edited", "reverified": "match", "first": "match"})
        # Freshness: only match rows take the check date; page-edited rows keep aging from verified_on.
        lc = {k: wk.last_checked(v) for k, v in after.items()}
        self.assertEqual(lc["edited"], "2026-10-01"); self.assertEqual(lc["pending"], "2026-10-01")
        self.assertEqual(lc["same"], wk.TODAY); self.assertEqual(lc["reverified"], wk.TODAY)
        # A new edit is in the review list; a pending one is only counted.
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        md = next(wk.STATE.glob("*.md")).read_text()
        review = md.split("### Review", 1)[1].split("<details>", 1)[0]
        self.assertIn("`edited`", review); self.assertNotIn("`pending`", review); self.assertIn("page-edited-pending: 1", md)

    def test_engine_never_extends_new_statuses(self):
        src = (REPO / "app" / "route-core.js").read_text()
        self.assertIn('r.auto_status === "match" ? r.auto_checked_on', src)  # only "match" feeds lastChecked
def aerodrome(i, name, x0, y0, x1, y1, **tags):
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return {"type": "way", "id": i, "tags": {"aeroway": "aerodrome", "name": name, **tags}, "geometry": [{"lon": x, "lat": y} for x, y in ring]}


class AirportOutlineTest(unittest.TestCase):
    """2026-12-08 airport-outline plan (Sinny-approved): an OSM outline that replaces an FAA reference point never shrinks
    the uncontrolled-airport advisory (outline + 1 km circle, or just the circle when the outline is inside it), and a new
    outline over a Permitted / Permit-needed spot is left out until signed off (overrides.json "aerodrome_spot")."""
    QUIET = (-121.40, 40.40)  # the fixture's uncontrolled FAA point (QUIET FIELD, Q01)

    def build(self, elements, extra_rows=(), signoff=None, reviewed=None):
        fx = Fixture(extra_rows=extra_rows)
        raw = fx.dir / "data" / "raw"
        (raw / "airports.json.gz").write_bytes(gzip.compress(json.dumps({"elements": elements}).encode(), mtime=0))
        if reviewed is not None:
            (raw / "osm_bay_airports.json").write_text(json.dumps({"elements": reviewed}))
        saved = bm.AERODROME_SPOT
        bm.AERODROME_SPOT = signoff or {}
        try:
            return fx.build()
        finally:
            bm.AERODROME_SPOT = saved

    @staticmethod
    def expand(a):
        """As map-data.js does on load: an entry with pt/r gets the 1 km circle as one more ring."""
        a = json.loads(json.dumps(a))
        if a.get("pt"):
            a["outer"] = (a.get("outer") or []) + [bm.circle(a["pt"][1], a["pt"][0], a["r"])]
        return a

    def quiet_entry(self, fx):
        e = [a for a in fx.map["uncontrolled_airports"] if a.get("code") == "Q01" or a.get("name") in ("Quiet Field", "Quiet OSM")]
        self.assertEqual(len(e), 1, e)
        return e[0]

    def test_small_outline_inside_the_circle_keeps_the_circle(self):
        x, y = self.QUIET
        fx = self.build([aerodrome(11, "Quiet OSM", x - 0.002, y - 0.001, x + 0.002, y + 0.001)])
        e = self.quiet_entry(fx)
        self.assertEqual(e["name"], "Quiet OSM"); self.assertEqual(e["code"], "Q01")
        self.assertNotIn("outer", e)                             # compact: map-data.js builds the circle on load
        self.assertEqual((e["pt"], e["r"]), ([-121.4, 40.4], 1000))
        self.assertEqual(self.expand(e)["outer"], [bm.circle(y, x, 1000)])   # the 1 km stand-in, exactly as before outlines
        self.assertIn("osm-w11", fx.areas)                       # still drawn as airport property
        self.assertEqual(fx.sizes["uncontrolled_outline_plus_point"], 1)

    def test_big_outline_gets_the_circle_added(self):
        x, y = self.QUIET
        fx = self.build([aerodrome(12, "Quiet OSM", x - 0.004, y - 0.03, x + 0.004, y + 0.03)])  # long thin field: pokes out of the circle
        e = self.quiet_entry(fx)
        self.assertEqual(len(e["outer"]), 1); self.assertEqual((e["pt"], e["r"]), ([-121.4, 40.4], 1000))  # outline + pt/r
        x_ = self.expand(e)
        self.assertEqual(len(x_["outer"]), 2); self.assertEqual(x_["outer"][1], bm.circle(y, x, 1000))

    def test_without_an_outline_the_point_entry_is_unchanged(self):
        fx = self.build([])
        e = self.quiet_entry(fx)
        self.assertEqual(e, {"name": "Quiet Field", "code": "Q01", "pt": [-121.4, 40.4], "r": 1000,
                             "src": "FAA airport reference point (1 km stand-in, advisory only)"})

    def test_loader_adds_the_circle_after_an_outline(self):
        """Run map-data.js's own loader in Node: an outline + pt entry ends with the circle ring and a bbox covering both."""
        x, y = self.QUIET
        fx = self.build([aerodrome(12, "Quiet OSM", x - 0.004, y - 0.03, x + 0.004, y + 0.03)])
        js = (fx.dir / "app" / "map-data.js").read_text()
        out = subprocess.run(["node", "-e", "const fs=require('fs'),vm=require('vm'),c={window:{}};vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),c);"
                              "console.log(JSON.stringify(c.window.MAP.uncontrolled_airports))", str(fx.dir / "app" / "map-data.js")],
                             capture_output=True, text=True, check=True).stdout
        a = json.loads(out)[0]
        self.assertEqual(len(a["outer"]), 2); self.assertEqual(len(a["outer"][1]), 25)
        for q in a["outer"][0] + a["outer"][1]:
            self.assertTrue(a["bbox"][0] <= q[0] + 1e-9 and q[0] <= a["bbox"][2] + 1e-9 and a["bbox"][1] <= q[1] + 1e-9 and q[1] <= a["bbox"][3] + 1e-9)
        self.assertIn("uncontrolled_airports", js)

    SPOT = {"id": "model-field-test", "landowner": "Test County Parks", "unit_name": "Model field", "takeoff_landing": "Permitted",
            "overflight": "Not verified", "spot": "yes", "lat": "40.30", "lon": "-121.70", "radius_m": "100", "confidence": "high",
            "source_url": "https://example.gov/field", "verified_on": "2026-12-04"}

    def test_new_outline_over_a_spot_waits_for_sign_off(self):
        rc = aerodrome(21, "RC Flyers Field", -121.705, 40.295, -121.695, 40.305)
        fx = self.build([rc], extra_rows=[self.SPOT])
        self.assertNotIn("osm-w21", fx.areas)                    # left out: the spot keeps its answer
        self.assertIn("spot-model-field-test", fx.areas)
        c = fx.sizes["aerodrome_spot_conflicts"]
        self.assertEqual([(x["aerodrome"], x["spot"], x["spot_status"]) for x in c], [("osm-w21", "model-field-test", "Permitted")])
        self.assertTrue(any("osm-w21" in w and "signed off" in w for w in fx.sizes["warnings"]))

    def test_sign_off_draw_or_exclude(self):
        rc = aerodrome(21, "RC Flyers Field", -121.705, 40.295, -121.695, 40.305)
        fx = self.build([rc], extra_rows=[self.SPOT], signoff={"osm-w21": {"model-field-test": {"decision": "draw", "why": "real airstrip"}}})
        self.assertIn("osm-w21", fx.areas); self.assertEqual(fx.sizes["aerodrome_spot_conflicts"], [])
        fx = self.build([rc], extra_rows=[self.SPOT], signoff={"osm-w21": {"model-field-test": {"decision": "exclude", "why": "model field"}}})
        self.assertNotIn("osm-w21", fx.areas); self.assertEqual(fx.sizes["aerodrome_spot_conflicts"], [])

    def test_reviewed_bay_outlines_are_not_gated(self):
        rc = aerodrome(21, "RC Flyers Field", -121.705, 40.295, -121.695, 40.305)
        fx = self.build([rc], extra_rows=[self.SPOT], reviewed=[rc])
        self.assertIn("osm-w21", fx.areas); self.assertEqual(fx.sizes["aerodrome_spot_conflicts"], [])


class AerodromeSpotReportTest(unittest.TestCase):
    def test_conflicts_need_review_but_do_not_hold(self):
        spec = importlib.util.spec_from_file_location("weekly_as", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        wk.STATE = pathlib.Path(tempfile.mkdtemp())
        (wk.STATE / "fetch.json").write_text("{}"); (wk.STATE / "check.json").write_text("[]")
        (wk.STATE / "sizes.json").write_text(json.dumps({"aerodrome_spot_conflicts": [
            {"aerodrome": "osm-w21", "name": "RC Flyers Field", "spot": "model-field-test", "spot_status": "Permitted", "aeroway_tags": {"aeroway": "aerodrome"}}]}))
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        g = json.loads((wk.STATE / "guard.json").read_text())
        self.assertEqual((g["auto_deploy"], g["review_needed"]), (True, True))
        md = next(wk.STATE.glob("*.md")).read_text()
        self.assertIn("`osm-w21` RC Flyers Field overlaps spot `model-field-test` (Permitted)", md)


class MinRectTest(unittest.TestCase):
    def test_min_rect_contains_every_vertex(self):
        import random
        rnd = random.Random(3)
        for _ in range(300):
            lat, lon = rnd.uniform(32.5, 42), rnd.uniform(-124, -114)
            n, th = rnd.randint(4, 40), rnd.uniform(0, 3.2)
            ring = []
            for k in range(n):
                t = 2 * 3.14159 * k / n
                r = rnd.uniform(200, 1500)
                ring.append([round(lon + r * bm.math.cos(t + th) / (111320 * bm.math.cos(bm.math.radians(lat))), 5), round(lat + 0.3 * r * bm.math.sin(t) / 111320, 5)])
            ring.append(ring[0])
            rect = bm.min_rect(ring)
            self.assertEqual(len(rect), 5); self.assertEqual(rect[0], rect[-1])
            for q in ring:
                self.assertTrue(bm.inside(q, rect), (ring, rect, q))

    def test_over_the_index_cap_advisories_become_rectangles(self):
        fx = Fixture(budgets=dict(bm.REGIONS["budgets"], index_max_kb=1))
        x, y = AirportOutlineTest.QUIET
        (fx.dir / "data" / "raw" / "airports.json.gz").write_bytes(gzip.compress(json.dumps({"elements": [
            aerodrome(12, "Quiet OSM", x - 0.004, y - 0.03, x + 0.004, y + 0.03)]}).encode(), mtime=0))
        with self.assertRaises(SystemExit):   # still over a 1 KB cap: the build refuses, but only after trying rectangles
            fx.build()
        sizes = json.loads((fx.dir / "data" / "weekly" / "sizes.json").read_text())
        self.assertEqual(sizes["advisory_outlines"], "rectangle")
        js = (fx.dir / "app" / "map-data.js").read_text()
        m = json.loads(js[len("window.MAP = "):js.index(";\n")])
        e = m["uncontrolled_airports"][0]
        self.assertEqual(len(e["outer"][0]), 5)
        for q in [[x - 0.004, y - 0.03], [x + 0.004, y + 0.03]]:
            self.assertTrue(bm.inside(q, e["outer"][0]))


class AirportTileFetchTest(unittest.TestCase):
    """weekly.py fetch_airport_tiles: 1-degree cells around FAA airport points, cached in git, oldest first within a
    sub-budget; a failed cell keeps last week's copy; the region file is assembled from every cached cell."""
    def load(self):
        spec = importlib.util.spec_from_file_location("weekly_apt", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        tmp = pathlib.Path(tempfile.mkdtemp())
        wk.RAW, wk.STATE = tmp / "raw", tmp / "weekly"
        wk.RAW.mkdir(); wk.STATE.mkdir()
        pts = [(-121.5, 40.5), (-120.01, 39.5), (-118.5, 34.5)]  # the 2nd is 0.01 deg from a cell side: its neighbour too
        (wk.RAW / "faa.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": list(p)}} for p in pts]}))
        wk.sleep = lambda s: None
        return wk

    def test_cells(self):
        wk = self.load()
        self.assertEqual(wk.airport_cells("faa.geojson"), [(34, -119), (39, -121), (39, -120), (40, -122)])

    def query_cell(self, body):
        q = urllib.parse.parse_qs(body.decode())["data"][0]
        return re.search(r"\((-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?),", q).groups()

    def test_partial_then_complete_and_failed_cell_keeps_copy(self):
        wk = self.load()
        raw = {"airports": "osm_x_airports.json.gz", "faa_airports": "faa.geojson"}
        calls = []
        def fake_get(url, data=None, timeout=90):
            s, w = self.query_cell(data); calls.append((s, w, url.split("/")[2]))
            if (s, w) == ("39", "-120"):
                return 200, "text/html", b"<html>rate limited</html>"   # not JSON on every mirror: this cell fails
            return 200, "application/json", json.dumps({"elements": [{"type": "way", "id": int(float(s)) * 1000 - int(float(w)), "tags": {}}]}).encode()
        wk.get = fake_get
        blob = wk.fetch_airport_tiles("x", raw, today="2026-12-08")
        d = wk.FETCH_DETAIL.pop("osm_x_airports.json.gz")
        self.assertEqual((d["cells"], d["cells_fetched"], d["cells_failed"], d.get("partial")), ("3/4", 3, 1, True))
        self.assertIn("not JSON: b'<html>rate limited</html>'", d["cell_errors"][0])  # first bytes of the body are logged
        self.assertEqual(len(json.loads(blob)["elements"]), 3)
        self.assertEqual(sum(1 for c in calls if c[:2] == ("39", "-120")), 3)          # all three mirrors tried
        # Next day: fetched cells are fresh (not re-queried); the failed one is retried first and now answers.
        calls.clear()
        wk.get = lambda url, data=None, timeout=90: (200, "application/json", json.dumps({"elements": [{"type": "way", "id": 7, "tags": {}}]}).encode())
        blob = wk.fetch_airport_tiles("x", raw, today="2026-12-09")
        d = wk.FETCH_DETAIL.pop("osm_x_airports.json.gz")
        self.assertEqual((d["cells"], d["cells_fetched"], d.get("partial")), ("4/4", 1, None))
        self.assertEqual(len(json.loads(blob)["elements"]), 4)
        # A week later a cell fails: its cached copy stays in the assembled file.
        def boom(url, data=None, timeout=90):
            raise OSError("502")
        wk.get = boom
        before = sorted(p.name for p in (wk.RAW / "osm_airport_tiles" / "x").iterdir())
        blob = wk.fetch_airport_tiles("x", raw, today="2026-12-16")
        d = wk.FETCH_DETAIL.pop("osm_x_airports.json.gz")
        self.assertEqual((d["cells"], d["cells_failed"]), ("4/4", 4)); self.assertEqual(len(json.loads(blob)["elements"]), 4)
        self.assertEqual(sorted(p.name for p in (wk.RAW / "osm_airport_tiles" / "x").iterdir()), before)
        manifest = json.loads((wk.RAW / "osm_airport_tiles" / "x" / "manifest.json").read_text())
        self.assertEqual(manifest["40_-122"], "2026-12-08")      # failed refresh: date not moved

    def test_nothing_cached_is_an_error_and_fetch_reports_partial_without_holding(self):
        wk = self.load()
        raw = {"airports": "osm_x_airports.json.gz", "faa_airports": "faa.geojson"}
        def boom(url, data=None, timeout=90):
            raise OSError("502")
        wk.get = boom
        with self.assertRaises(RuntimeError):
            wk.fetch_airport_tiles("x", raw, today="2026-12-08")
        # Through fetch(): the source is optional, so an error doesn't hold; a partial file is "partial", which doesn't either.
        state = {"n": 0}
        def some(url, data=None, timeout=90):
            state["n"] += 1
            if state["n"] > 1:
                raise OSError("502")
            return 200, "application/json", json.dumps({"elements": [{"type": "way", "id": 1, "tags": {}}]}).encode()
        wk.get = some
        wk.SOURCES = {}
        wk.REGIONS = {"active": "x", "prefetch": [], "regions": {"x": {"raw": {"optional": ["osm_x_airports.json.gz"]}}}}
        wk.region_sources = lambda n=None: {"osm_x_airports.json.gz": lambda: wk.fetch_airport_tiles("x", raw)}
        with contextlib.redirect_stdout(io.StringIO()):
            wk.fetch(["--no-legacy"])
        res = json.loads((wk.STATE / "fetch.json").read_text())["osm_x_airports.json.gz"]
        self.assertEqual((res["status"], res["cells"]), ("partial", "1/4"))
        (wk.STATE / "check.json").write_text("[]")
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        self.assertTrue(json.loads((wk.STATE / "guard.json").read_text())["auto_deploy"])
        self.assertIn("airport cells 1/4", next(wk.STATE.glob("*.md")).read_text())


class MergeResearchNoArgTest(unittest.TestCase):
    """2026-12-08: merge_research.py with no arguments re-appended 52 retired rows (ids no longer in rules.csv, replaced by
    -vN rows or never merged), because it only skips ids already in the sheet. They now carry "drop" entries in
    overrides.json, so a no-argument run leaves rules.csv byte-identical."""
    def test_no_argument_run_changes_nothing(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        (tmp / "scripts").mkdir(); (tmp / "data").mkdir()
        shutil.copy(REPO / "scripts" / "merge_research.py", tmp / "scripts")
        for f in ("rules.csv", "regions.json"):
            shutil.copy(REPO / "data" / f, tmp / "data" / f)
        shutil.copytree(REPO / "data" / "research", tmp / "data" / "research")
        (tmp / "data" / "raw").symlink_to(REPO / "data" / "raw")   # CPAD names, read-only
        before = (tmp / "data" / "rules.csv").read_bytes()
        out = subprocess.run([sys.executable, "-I", str(tmp / "scripts" / "merge_research.py")], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual((tmp / "data" / "rules.csv").read_bytes(), before, (out.stdout + out.stderr)[-3000:])

    def test_every_retired_id_drop_names_a_live_successor(self):
        live = {r["id"] for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        rows = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        n = 0
        for rid, o in rows.items():
            why = (o or {}).get("why", "")
            m = re.search(r"superseded by ([a-z0-9-]+)", why)
            if (o or {}).get("drop") and m and "merge_research.py appends ids not in rules.csv" in why:
                self.assertIn(m.group(1).rstrip("-"), live, rid)
                self.assertNotIn(rid, live, rid)
                n += 1
        self.assertGreaterEqual(n, 52)  # 52 from #65, plus every later retirement (each must still name a live successor)


class WeeklyPacificDateTest(unittest.TestCase):
    """weekly.py machine dates are Pacific (2026-12-08): research verified_on dates are PT, the runner's clock is UTC."""
    def test_day_boundary(self):
        spec = importlib.util.spec_from_file_location("weekly_pt", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        utc = wk.dt.timezone.utc
        self.assertEqual(wk.today_pt(wk.dt.datetime(2026, 12, 8, 5, 48, tzinfo=utc)), "2026-12-07")   # the #59 run: 21:48 PT
        self.assertEqual(wk.today_pt(wk.dt.datetime(2026, 12, 8, 8, 0, tzinfo=utc)), "2026-12-08")    # 00:00 PST
        self.assertEqual(wk.today_pt(wk.dt.datetime(2026, 12, 8, 7, 59, tzinfo=utc)), "2026-12-07")
        self.assertEqual(wk.today_pt(wk.dt.datetime(2026, 7, 1, 6, 59, tzinfo=utc)), "2026-06-30")    # PDT is UTC-7
        self.assertEqual(wk.today_pt(wk.dt.datetime(2026, 7, 1, 7, 0, tzinfo=utc)), "2026-07-01")
        self.assertEqual(wk.TODAY, wk.today_pt())
        # The case that motivated it: a check at 05:48Z, then research read at 07:08Z the same night, dated 2026-12-07 PT.
        # With UTC machine dates the research looked a day EARLIER than the check; with PT dates they are the same day
        # (the page-edited rule still treats a same-day re-verification as possibly before the edit: conservative).
        check_day = wk.today_pt(wk.dt.datetime(2026, 12, 8, 5, 48, tzinfo=utc))
        research_day = wk.today_pt(wk.dt.datetime(2026, 12, 8, 7, 8, tzinfo=utc))
        self.assertLessEqual(check_day, research_day)


class WeeklyGuardDateTest(unittest.TestCase):
    """weekly.yml reads the report's date from guard.json for the commit message, held branch and PR/issue --body-file
    instead of recomputing it with `date`. A run that crossed midnight between the Report step and the later ones
    recomputed a different date (2026-12-15: "open data/weekly/2026-12-15.md: no such file")."""
    def test_report_writes_its_date_to_guard(self):
        spec = importlib.util.spec_from_file_location("weekly_gd", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        wk.ROOT, wk.STATE = tmp, tmp / "weekly"
        (tmp / "data").mkdir(); wk.STATE.mkdir()
        (tmp / "data" / "rules.csv").write_text("id,takeoff_landing,verified_on\n")
        wk.TODAY = "2026-12-14"  # not today: report() must use TODAY, and guard.json must agree with the file it wrote
        with contextlib.redirect_stdout(io.StringIO()):
            wk.report()
        guard = json.loads((wk.STATE / "guard.json").read_text())
        self.assertEqual(guard["date"], "2026-12-14")
        self.assertEqual([p.name for p in wk.STATE.glob("*.md")], [f"{guard['date']}.md"])
        self.assertTrue((wk.STATE / f"{guard['date']}.md").read_text().startswith("# Weekly check, 2026-12-14"))


class PageEditedRetrofitTest(unittest.TestCase):
    """Rule (c) applied to the 2026-12-08 run (#68): its check marked 26 edited pages "match" with the old rule. 22 are now
    page-edited (no freshness extension until re-verified); the 4 that freshness-3 re-verified after that check in real
    time (check 05:48Z, research ~07:08Z, both 2026-12-07 PT) stay match."""
    EXCL = {"sp-seacliff", "sp-angel-island", "blm-cedar-roughs-wilderness", "jmlt-harvey-ranch"}
    EDITED = {"lah-byrne", "sp-mt-tam", "atherton-holbrook", "sp-butano", "sp-castle-rock", "sp-portola-redwoods", "sp-big-basin",
              "sp-mount-diablo", "sp-armstrong-redwoods", "sp-kruse-rhododendron", "sp-trione-annadel", "sp-samuel-p-taylor",
              "sp-china-camp", "sp-candlestick-point", "sp-sugarloaf-ridge", "sp-jack-london", "sp-bothe-napa-valley",
              "sp-robert-louis-stevenson", "ccwd-los-vaqueros", "alameda-bill-osborne-field", "los-gatos-parks", "saratoga-parks"}

    RUN = "2026-12-08"  # the check that saw the edits

    def test_retrofit(self):
        """The snapshot holds only while a row still carries that check: every later weekly check rewrites auto_status
        (e.g. 2026-12-15 found atherton-holbrook's new Ord. 623 source 'missing-quote'). After that, rule (c) itself is
        checked: no extension unless 'match', and an edited row is 'match' again only once re-verified after the edit."""
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.assertEqual(len(self.EDITED), 22)
        spec = importlib.util.spec_from_file_location("weekly_rf", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        for i in self.EDITED:
            r = rows[i]
            if r["auto_checked_on"] == self.RUN:
                self.assertEqual(r["auto_status"], "page-edited", i)
            elif r["auto_status"] == "match":
                self.assertGreater(r["verified_on"], self.RUN, f"{i}: 'match' again without re-verification after the edit")
            if r["auto_status"] != "match":  # no extension: freshness counts from verified_on
                self.assertEqual(wk.last_checked(r), r["verified_on"], i)
        for i in self.EXCL:
            if rows[i]["auto_checked_on"] == self.RUN:
                self.assertEqual(rows[i]["auto_status"], "match", i)


class RetireDuplicatesTest(unittest.TestCase):
    """Wave 5 C (Sinny 2026-12-09): six unmapped rows (no CPAD keys, no spot) are retired with drops so merge_research.py
    can't re-append them; none of them mapped land, so no area changes."""
    def test_retired(self):
        live = {r["id"] for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        for rid in ("sv-baylands", "scc-parks", "marin-osd", "mountain-view-parks", "san-francisco-city-land",
                    "livermore-raymond-road-model-aircraft-facility"):
            self.assertNotIn(rid, live); self.assertTrue(ov[rid]["drop"], rid)
            self.assertIn("merge_research.py appends ids not in rules.csv", ov[rid]["why"], rid)


class FreshnessWave5Test(unittest.TestCase):
    """Freshness wave 5 (2026-12-08; Sinny rulings 2026-12-09, rule 0260261a). Palo Alto, Portola Valley and Santa Rosa:
    code covers drones with a designated-areas or permit exception, so Permit needed. Antioch: 'other flying model', no
    exception, so Prohibited. Redwood City, Napa and Los Altos Hills (town-wide) stay Not verified with the code in flags."""
    def test_rulings(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        main_keys = {"pa-city-parks": "Palo Alto, City of", "pv-parks": "Portola Valley, Town of | Portola Valley, City of",
                     "antioch-parks": "Antioch, City of", "city-santa-rosa-parks": "Santa Rosa, City of"}
        want = {"pa-city-parks": "Permit needed", "pv-parks": "Permit needed", "antioch-parks": "Prohibited",
                "city-santa-rosa-parks": "Permit needed"}
        for old, st in want.items():
            self.assertNotIn(old, rows); self.assertTrue(ov[old]["drop"], old)
            r = rows[old + "-v2"]
            self.assertEqual((r["takeoff_landing"], r["confidence"]), (st, "medium"), old)
            self.assertGreaterEqual(r["verified_on"], "2026-12-08", old)  # a later verbatim re-read may re-date it (wave 8)
            self.assertEqual((r["agency_match"], r["unit_match"], r["scope"]), (main_keys[old], "", ""), old)  # CPAD keys verbatim
            self.assertIn("REPLACES " + old, r["flags"], old)  # later waves prefix their own note
        self.assertEqual(rows["antioch-parks-v2"]["quote"], "No person shall operate any motor-driven airplane, rocket or other flying model in a park.")
        self.assertIn('"Motorized models, including aerial systems (13-24.034)"', rows["city-santa-rosa-parks-v2"]["quote"])
        self.assertIn("13-24.034", rows["city-santa-rosa-parks-v2"]["section_cite"])
        self.assertIn("Policy text not located", rows["pv-parks-v2"]["flags"])
        for rid, needle in (("redwood-city-parks", "powered model airplanes"), ("city-napa-parks", "No person shall fly motorized model airplanes"),
                            ("lah-parks", "Purissima Park Riding Arena")):
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["verified_on"]), ("Not verified", "2026-12-08"), rid)
            self.assertTrue(r["flags"].startswith("Freshness 5 (2026-12-08), Sinny ruling 2026-12-09: Not verified"), rid)
            self.assertIn(needle, r["flags"], rid)
        # Manager copies (Sinny 2026-12-09): none on Corteva Wetlands Preserve (private, a preserve, not a named park);
        # the USBR-owned Antioch Community Park keeps the Prohibited copy, flagged.
        o = json.loads((REPO / "data" / "research" / "overrides.json").read_text())
        self.assertIn("antioch-parks-v2", o["no_manager_copy"]["auto-private-landowner"])
        line = next(l for l in (REPO / "app" / "map-data.js").read_text().splitlines() if l.startswith("window.MAP = "))
        mrules = json.loads(line[len("window.MAP = "):].rstrip().rstrip(";"))["rules"]
        self.assertFalse([k for k in mrules if k.startswith("mgr-antioch-parks-v2-private")])
        self.assertIn("mgr-antioch-parks-v2-united-states-bureau-of-reclamation-nv", mrules)
        detail = json.loads((REPO / "app" / "rules-detail.json").read_text())
        self.assertTrue(detail["mgr-antioch-parks-v2-united-states-bureau-of-reclamation-nv"]["flags"].startswith(
            "Federally owned (USBR), city-managed; city ordinance applies as park manager"))
        self.assertIn("mgr-city-santa-rosa-parks-v2-wright-elementary-school-district", mrules)  # J.X. Wilson Park: "managed ... as a City park"


class OwnerRuleByManagerTest(unittest.TestCase):
    """overrides.json owner_rule_by_manager: on an owner's land that a given agency manages, the build uses another rule as
    the owner's (the manager-copy scope rule). A spec naming a rule that doesn't exist must fail the build. The live swap
    (Fremont land EBRPD manages) is checked in FreshnessWave4Test."""
    def test_unknown_rule_fails_the_build(self):
        own = {"id": "own-test", "landowner": "Test County Parks", "agency_match": "Test County Parks", "unit_name": "Test County parks",
               "takeoff_landing": "Prohibited", "overflight": "Not verified", "source_url": "https://example.gov/own", "verified_on": "2026-12-04",
               "confidence": "high", "section_cite": "Test Code § 1"}
        nv = {"id": "own-test-nv", "landowner": "Test County Parks", "agency_match": "", "unit_name": "Test County parks (district-managed)",
              "takeoff_landing": "Not verified", "overflight": "Not verified", "confidence": "low"}
        saved = bm.OWNER_RULE_BY_MANAGER
        try:
            bm.OWNER_RULE_BY_MANAGER = {"own-test": {"x": {"use": "missing-rule", "why": "test"}}}
            with self.assertRaises(SystemExit):
                Fixture(extra_rows=[own, nv]).build()
        finally:
            bm.OWNER_RULE_BY_MANAGER = saved

    def test_manager_copy_keys_must_name_rules(self):
        for attr in ("NO_MANAGER_COPY", "MANAGER_COPY_FLAGS"):
            saved = getattr(bm, attr)
            try:
                setattr(bm, attr, {"auto-test-owner": {"missing-rule": "test"}})
                with self.assertRaises(SystemExit):
                    Fixture().build()
            finally:
                setattr(bm, attr, saved)


class OverpassMirrorsTest(unittest.TestCase):
    """osm_paloalto.json goes through overpass_one: a 502 or a non-JSON body from one mirror falls through to the next,
    instead of erroring the source (which holds the weekly deploy, as on 2026-12-08)."""
    def test_falls_through_to_next_mirror(self):
        spec = importlib.util.spec_from_file_location("weekly_ovp", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec); spec.loader.exec_module(wk)
        calls = []
        def fake_get(url, data=None, timeout=90):
            calls.append(url.split("/")[2])
            if len(calls) == 1:
                raise RuntimeError("HTTP Error 502: Bad Gateway")
            if len(calls) == 2:
                return 200, "text/html", b"<html>rate limited</html>"
            return 200, "application/json", b'{"osm3s":{"x":1},"elements":[{"type":"way","id":1}]}'
        wk.get, wk.sleep = fake_get, lambda sec: None
        blob = wk.SOURCES["osm_paloalto.json"]()
        self.assertEqual(json.loads(blob)["elements"], [{"type": "way", "id": 1}])
        self.assertEqual(calls, [u.split("/")[2] for u in wk.OVERPASS_MIRRORS])


class FreshnessWave5rTest(unittest.TestCase):
    """Freshness wave 5r (2026-12-09; Sinny rulings 2026-12-09). Olompali: Bay Area District statement on a park page,
    Prohibited (medium). Atherton: Holbrook-Palmer keeps Prohibited, now quoting the adopted Ord. 623; the town-wide row
    stays Not verified. BLM: 43 CFR 8341.1(a) doesn't name drones, so no change. Cloudflare-blocked rows unchanged."""
    def test_rulings(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        self.assertNotIn("sp-olompali", rows); self.assertTrue(ov["sp-olompali"]["drop"])
        o = rows["sp-olompali-v2"]
        self.assertEqual((o["takeoff_landing"], o["confidence"], o["agency_match"], o["unit_match"], o["scope"]),
                         ("Prohibited", "medium", "California Department of Parks and Recreation", "Olompali State Historic Park", ""))
        self.assertIn("order PDF not read; quote is the District's statement on a park page", o["flags"])
        h = rows["atherton-holbrook"]
        self.assertEqual((h["takeoff_landing"], h["unit_match"], h["verified_on"]), ("Prohibited", "Holbrook-Palmer Recreation Park", "2026-12-09"))
        self.assertIn("No person shall operate any Model UAS in Holbrook-Palmer Park.", h["quote"])
        self.assertTrue(h["flags"].startswith("commercial (civil) UAS: Town permit."))
        self.assertNotIn("atherton-holbrook-palmer", rows)
        for rid in ("atherton-parks", "blm-general", "city-benicia-parks", "city-san-rafael-parks", "marin-county-parks",
                    "el-cerrito-parks", "sp-pacheco"):
            self.assertEqual(rows[rid]["takeoff_landing"], "Not verified", rid)
            self.assertIn("Freshness 5r (2026-12-09)", rows[rid]["flags"], rid)
        self.assertIn("Bears Ears", rows["blm-general"]["flags"])
        self.assertEqual(rows["city-benicia-parks"]["verified_on"], "2026-12-09")


class FreshnessWave7Test(unittest.TestCase):
    """Freshness wave 7 (2026-12-09/10; Sinny rulings 2026-12-10): second-pass code search on 126 Not verified rows. Only
    SLO County parks (posted regulations name drones: Prohibited) and Santa Clarita (SCMC 14.06.210(E), designated-areas
    exception: Permit needed, flagged) change; film/rental rules, State Parks allowances and secondary-source quotes stay
    Not verified with a flag."""
    def test_rulings(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        checks = {c["id"]: c for c in map(json.loads, open(REPO / "research" / "freshness_7_checks.jsonl"))}
        self.assertEqual(len(checks), 126)
        for old, st, keys in (("county-san-luis-obispo-parks", "Prohibited", ("San Luis Obispo, County of", "", "county:San Luis Obispo")),
                              ("santa-clarita-open-space", "Permit needed", ("Santa Clarita, City of", "", "county:Los Angeles"))):
            self.assertNotIn(old, rows); self.assertTrue(ov[old]["drop"], old)
            r = rows[old + "-v2"]
            self.assertEqual((r["takeoff_landing"], r["confidence"]), (st, "medium"), old)
            self.assertEqual((r["agency_match"], r["unit_match"], r["scope"]), keys, old)
        self.assertEqual(rows["county-san-luis-obispo-parks-v2"]["quote"], "12. Drone use is not permitted at County Parks.")
        self.assertTrue(rows["santa-clarita-open-space-v2"]["flags"].startswith(
            "City's trail page says 'Drones, RC airplanes and helicopters are not allowed'; no City Manager-designated drone area found."))
        for rid, c in checks.items():
            if rid in ("county-san-luis-obispo-parks", "santa-clarita-open-space", "fremont-parks") or rid not in rows:
                continue  # rid not in rows: superseded later (Palo Alto open space -v2 -> -v3, J3 follow-up)
            self.assertEqual(rows[rid]["takeoff_landing"], "Not verified", rid)
            self.assertIn("Freshness 7 (", rows[rid]["flags"], rid)
            if c["result"] == "unreadable":
                self.assertNotEqual(rows[rid]["verified_on"], c["checked_on"], rid)
        for sp in ("sp-central-valley-district", "sp-morro-bay", "sp-cambria-smp"):
            self.assertTrue(rows[sp]["flags"].startswith("Freshness 7 (2026-12-09): allowance stated; no district order checked."), sp)
        self.assertEqual(rows["fremont-parks"]["agency_match"], "")  # untouched: owner rule on EBRPD-managed Fremont land
        detail = json.loads((REPO / "app" / "rules-detail.json").read_text())
        self.assertTrue(detail["mgr-county-san-luis-obispo-parks-v2-united-states-bureau-of-land-management-nv"]["flags"].startswith(
            "Federally owned (BLM), county-managed; County park regulations apply as park manager"))
        self.assertTrue(detail["mgr-county-san-luis-obispo-parks-v2-monterey-county-of"]["flags"].startswith(
            "Owned by Monterey County, managed by SLO County Parks; SLO park regulations apply as park manager"))


class PaloAltoOpenSpaceTest(unittest.TestCase):
    """J3 follow-up to wave 7 (Sinny 2026-12-10): PAMC 22.04.200(a) covers 'a park and open space lands', so the three Palo
    Alto open-space unit rows go Not verified -> Permit needed on the wave-5 verbatim quote (wave 7 showed no repeal)."""
    def test_v3(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        city = rows["pa-city-parks-v2"]
        for base, unit in (("pa-openspace-arastradero", "Enid Pearson-Arastradero Preserve"), ("pa-openspace-baylands", "Baylands Preserve"),
                           ("pa-openspace-other", "Esther Clark Park")):
            self.assertTrue(ov[base + "-v2"]["drop"]); self.assertNotIn(base + "-v2", rows)
            r = rows[base + "-v3"]
            self.assertEqual((r["takeoff_landing"], r["confidence"], r["agency_match"], r["unit_match"]),
                             ("Permit needed", "medium", "Palo Alto, City of", unit), base)
            self.assertEqual(r["quote"], city["quote"])
            self.assertIn("'No remote-controlled devices.'", r["flags"])
            self.assertIn("showed no repeal of § 22.04.200(a)", r["flags"])


class FreshnessWave8Test(unittest.TestCase):
    """Freshness wave 8 (2026-12-11; Sinny rulings K1-K8): third try on unreadable rows. Roseville (RMC 8.02.200(A)(11),
    'apparatus for aviation (manned or unmanned)', permit) -> Permit needed; the SW Riverside Multi-Species Reserve gets its
    own Permit-needed unit row and mwd-socal-reserves narrows to Lake Mathews (Not verified). Marin County parks' 'aircraft
    of any nature' stays Not verified (Redwood City precedent); Santa Rosa v2 is kept with the conflict flagged."""
    def test_rulings(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        ov = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        self.assertNotIn("city-roseville-parks", rows); self.assertTrue(ov["city-roseville-parks"]["drop"])
        r = rows["city-roseville-parks-v2"]
        self.assertEqual((r["takeoff_landing"], r["confidence"], r["agency_match"], r["unit_match"], r["scope"]),
                         ("Permit needed", "medium", "Roseville, City of", "", "county:Placer"))
        self.assertIn("(manned or unmanned)", r["quote"])
        sw = rows["mwd-socal-reserves-sw-riverside"]
        self.assertEqual((sw["takeoff_landing"], sw["agency_match"], sw["unit_match"]),
                         ("Permit needed", "Riverside County Habitat Conservation Agency", "Southwestern Riverside County Multi-Species Reserve"))
        self.assertIn("drones", sw["quote"])
        lm = rows["mwd-socal-reserves"]
        self.assertEqual((lm["takeoff_landing"], lm["unit_match"]), ("Not verified", "Lake Mathews - Estelle Mountain Reserve"))
        self.assertEqual(rows["marin-county-parks"]["takeoff_landing"], "Not verified")
        self.assertIn("aircraft of any nature", rows["marin-county-parks"]["flags"])
        sr = rows["city-santa-rosa-parks-v2"]
        self.assertEqual(sr["takeoff_landing"], "Permit needed"); self.assertIn("CONFLICT kept, not downgraded", sr["flags"])
        for rid in ("county-riverside-filming", "martinez-parks", "city-san-marcos-parks", "county-orange-parks", "city-long-beach-parks"):
            self.assertEqual(rows[rid]["takeoff_landing"], "Not verified", rid)
            self.assertIn("Freshness 8 (2026-12-11)", rows[rid]["flags"], rid)
        self.assertTrue(rows["hoopa-valley-tribe"]["flags"].startswith("Tribal code not found to address UAS"))


class FreshnessWave9Test(unittest.TestCase):
    """Freshness wave 9 (2026-12-17): four unresearched public agencies get sourced code rows. LA Rec and Parks (LAMC
    63.44(B)(8), 'aircraft or powered models thereof', set-aside areas), Paramount (PMC 9.32.220(K), names drones,
    designated areas) and Southgate RPD (Sacramento County Code 9.36.068, names drones) -> Permit needed; Rolling Hills
    Estates (RHEMC 8.36.040, powered model aircraft citywide, no exception) -> Prohibited. No researched Not-verified rows
    were added for auto agencies (that would switch off managing-agency copies)."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        want = {"city-los-angeles-rap-parks": ("Permit needed", "Los Angeles Department of Recreation and Parks, City of", "powered models"),
                "city-paramount-parks": ("Permit needed", "Paramount, City of", "drones"),
                "southgate-rpd-parks": ("Permit needed", "Southgate Recreation and Park District", "drones"),
                "city-rolling-hills-estates": ("Prohibited", "Rolling Hills Estates, City of", "electric motor or fueled engine")}
        for rid, (st, ag, q) in want.items():
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["agency_match"], r["unit_match"], r["confidence"]), (st, ag, "", "medium"), rid)
            self.assertIn(q, r["quote"], rid)
            self.assertTrue(r["flags"].startswith("REPLACES auto-"), rid)
            self.assertEqual(r["verified_on"], "2026-12-17", rid)
        ag = rows["city-agoura-hills-parks"]
        self.assertEqual((ag["takeoff_landing"], ag["agency_match"], ag["unit_match"]), ("Prohibited", "Agoura Hills, City of", ""))
        self.assertIn("(AHMC 4910)", ag["quote"]); self.assertIn("code text not read", ag["flags"])
        units = {"community-park": "Chino Hills Community Park", "grand-avenue": "Grand Avenue Park", "veterans": "Veterans Park",
                 "english-springs": "English Springs Park", "mccoy": "McCoy Equestrian Center"}
        for slug, unit in units.items():
            r = rows["city-chino-hills-" + slug]
            self.assertEqual((r["takeoff_landing"], r["agency_match"], r["unit_match"]), ("Prohibited", "Chino Hills, City of", unit))
        # K2: no new agency-level allowance until the current code text is read. The only Permitted row stays the
        # SoCal wave 3 unit list, which names none of the five excepted parks.
        permitted = [r for r in rows.values() if r["agency_match"] == "Chino Hills, City of" and r["takeoff_landing"] == "Permitted"]
        self.assertEqual([r["id"] for r in permitted], ["city-chino-hills-parks"])
        listed = {u.strip() for u in permitted[0]["unit_match"].split("|")}
        self.assertFalse(listed & set(units.values()))
        # 9b: current SMMC 4.55.110 read on the publisher; powered 'model plane', designated-area exception.
        sm = rows["city-santa-monica-parks"]
        self.assertEqual((sm["takeoff_landing"], sm["agency_match"], sm["unit_match"]), ("Permit needed", "Santa Monica, City of", ""))
        self.assertIn("powered by internal combustion, electricity", sm["quote"]); self.assertIn("2857CCS", sm["section_cite"])


class FreshnessWave10Test(unittest.TestCase):
    """Freshness wave 10 (2026-12-18): Cosumnes CSD (Ord. 15 § 3.17(A), names drones, Administrator permit), Cordova RPD
    (district park rules, drones, set-aside areas), Sunrise RPD (Sacramento County Code 9.36.068) and Cypress (CMC 17-72(14),
    drones, designated areas) -> Permit needed. Model-airplane-only, glider-only, gas-only, 'model crafts of any kind',
    noise, port-zone, citywide operating rules, a rental policy and a proposed regulation are not built."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        want = {"cosumnes-csd-parks": "Consumnes Community Services District", "cordova-rpd-parks": "Cordova Recreation and Park District",
                "sunrise-rpd-parks": "Sunrise Recreation and Park District", "city-cypress-parks": "Cypress, City of"}
        for rid, ag in want.items():
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["agency_match"], r["unit_match"], r["confidence"], r["verified_on"]),
                             ("Permit needed", ag, "", "medium", "2026-12-18"), rid)
            self.assertIn("drones", r["quote"], rid)
            self.assertTrue(r["flags"].startswith("REPLACES auto-"), rid)
        held = ("Valley-Wide", "Brentwood, City of", "Costa Mesa, City of", "Folsom, City of", "Davis, City of", "Tracy, City of",
                "Manteca, City of", "Stockton, City of", "Encinitas, City of", "Lake Forest, City of", "California State Coastal Conservancy")
        self.assertFalse([r["id"] for r in rows.values() if any(h in r["agency_match"] for h in held)])


class FreshnessWave11Test(unittest.TestCase):
    """Freshness wave 11 (2026-12-18): Conejo RPD (Ordinance Manual 2024-1 § 213(c), drones/UAS, GM permission), Rancho Simi
    RPD (Ord. 3 Rule 62, drones, designated areas) and Visalia (VMC 12.32.165, remote-controlled flying vehicles, City
    Manager places) -> Permit needed. Airplane-only or 'crafts' wording, citywide operating rules, an old ordinance copy,
    a parks-page sign and the Coastal Conservancy's unadopted § 13787 are not built."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        want = {"conejo-rpd-parks": ("Conejo Recreation and Park District", "drones"),
                "rancho-simi-rpd-parks": ("Rancho Simi Recreation and Park District", "drones"),
                "city-visalia-parks": ("Visalia, City of", "flying vehicles")}
        for rid, (ag, q) in want.items():
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["agency_match"], r["unit_match"], r["confidence"]), ("Permit needed", ag, "", "medium"), rid)
            self.assertIn(q, r["quote"], rid)
            self.assertTrue(r["flags"].startswith("REPLACES auto-"), rid)
        held = {"Garden Grove, City of", "Cerritos, City of", "South Pasadena, City of", "Fountain Valley, City of",
                "Yorba Linda, City of", "San Dimas, City of", "La Habra, City of", "Industry, City of"}
        # Brea left this list when wave 12 read the current code (city-brea-parks).
        self.assertFalse([r["id"] for r in rows.values() if {a.strip() for a in r["agency_match"].split("|")} & held])
        self.assertFalse([r["id"] for r in rows.values() if r["agency_match"] == "California State Coastal Conservancy" and "Pedro Point" in r["unit_match"]])


class FreshnessWave12Test(unittest.TestCase):
    """Freshness wave 12 (2026-12-19): San Joaquin River Conservancy (14 CCR 25016.11, in force 4-1-2026), Monterey Park
    (MPMC 12.04.150, remote controlled flying vehicles, city manager permit) and Brea (BCC 12.00.050(A)(10), drones, posted
    areas) -> Permit needed. Model-airplane/craft-only wording, event-only and citywide operating rules, posted-rule
    exhibits, an unconfirmed recodification packet and a ranch plan hosted by a friends group are not built."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        want = {"sjrc-units": ("San Joaquin River Conservancy", "drone"), "city-monterey-park-parks": ("Monterey Park, City of", "remote controlled"),
                "city-brea-parks": ("Brea, City of", "drones")}
        for rid, (ag, q) in want.items():
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["agency_match"], r["unit_match"], r["confidence"]), ("Permit needed", ag, "", "medium"), rid)
            self.assertIn(q, r["quote"], rid)
            self.assertTrue(r["flags"].startswith("REPLACES auto-"), rid)
        held = {"Laguna Niguel, City of", "La Canada Flintridge, City of", "Downey, City of", "Indio, City of", "Norwalk, City of",
                "Cambria Community Services District", "Beverly Hills, City of", "Covina, City of", "Oakley, City of", "Lakewood, City of",
                "Culver City, City of"}
        self.assertFalse([r["id"] for r in rows.values() if {a.strip() for a in r["agency_match"].split("|")} & held])


class IndexHeadroomTest(unittest.TestCase):
    """2026-12-19: index headroom without raising the 860 KB cap. Rule change history moves to rules-detail.json
    (_history, shown only in a tapped answer, loaded with the first tiles), and the federal cautions' repeated detail
    and source text ship once in caution_text, expanded by the map-data.js loader."""
    def test_index_layout(self):
        s = (REPO / "app" / "map-data.js").read_text()
        raw = json.loads(s[len("window.MAP = "):s.index(";\n")])
        self.assertNotIn("history", raw)
        self.assertTrue(raw["caution_text"])
        self.assertEqual(len(raw["caution_text"]), len(set(raw["caution_text"])))
        self.assertFalse([c["id"] for c in raw["cautions"] if "detail" in c or "source_url" in c])
        self.assertIn("c.detail=T[c.dt]", s)
        detail = json.loads((REPO / "app" / "rules-detail.json").read_text())
        self.assertTrue(detail["_history"])
        self.assertIn("D._history", (REPO / "app" / "app.js").read_text())


class FreshnessWave13Test(unittest.TestCase):
    """Freshness wave 13 (2026-12-19): Pleasant Valley RPD (Ord. 8 § 211, UAS banned on District Lands) and the Port of
    Los Angeles (its 'No Drone Zone' page citing LAMC 63.44(B)(8)) -> Prohibited; the Arcata Marsh & Wildlife Sanctuary
    unit (AMC 3851(D)) -> Prohibited; Orange, Alhambra, Watsonville and the Puente Hills HPA's other units -> Permit needed;
    five named Del Mar parks/beaches (DMMC 9.40.050(C)) -> Permit needed. Puente Hills Preserve keeps its Prohibited row."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        want = {"pleasant-valley-rpd-parks": "Prohibited", "port-of-los-angeles-land": "Prohibited", "city-arcata-marsh": "Prohibited",
                "city-orange-parks": "Permit needed", "city-alhambra-parks": "Permit needed", "city-watsonville-parks": "Permit needed",
                "puente-hills-hpa-other": "Permit needed", "city-del-mar-seagrove": "Permit needed", "city-del-mar-city-beach": "Permit needed"}
        for rid, st in want.items():
            self.assertEqual(rows[rid]["takeoff_landing"], st, rid)
            self.assertTrue(rows[rid]["flags"].startswith("REPLACES auto-"), rid)
        self.assertEqual(rows["puente-hills-habitat"]["takeoff_landing"], "Prohibited")
        self.assertEqual(rows["city-arcata-marsh"]["unit_match"], "Arcata Marsh & Wildlife Sanctuary")
        self.assertNotIn("omwd-elfin-forest", rows)
        self.assertIn("Freshness 13 (2026-12-19)", rows["olivenhain-mwd"]["flags"])
        held = {"Tustin, City of", "Placentia, City of", "Buena Park, City of", "Jurupa Community Services District"}
        self.assertFalse([r["id"] for r in rows.values() if {a.strip() for a in r["agency_match"].split("|")} & held])


class FreshnessWave14Test(unittest.TestCase):
    """Freshness wave 14 (2026-12-19): Moorpark (MMC 12.16.180(A), drones, designated and posted areas) -> Permit needed;
    Fresno Metropolitan Flood Control District basins (§ 5.1010(b), remote controlled model aircraft, no exception) ->
    Prohibited (low: joint-use agreements take precedence at some basin parks). Model-airplane-only wording, 'aircraft'
    without 'unmanned', a shelter-reservation copy (Rialto) and an Army installation policy (Presidio) are not built."""
    def test_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.assertEqual((rows["city-moorpark-parks"]["takeoff_landing"], rows["city-moorpark-parks"]["confidence"]), ("Permit needed", "medium"))
        self.assertEqual((rows["fmfcd-basins"]["takeoff_landing"], rows["fmfcd-basins"]["confidence"]), ("Prohibited", "low"))
        self.assertIn("drones", rows["city-moorpark-parks"]["quote"]); self.assertIn("remote controlled model aircraft", rows["fmfcd-basins"]["quote"])
        bf = rows["city-bellflower-parks"]  # Sinny ruling 2026-12-20
        self.assertEqual((bf["takeoff_landing"], bf["confidence"]), ("Prohibited", "medium")); self.assertIn("not airborne-specific", bf["flags"])
        held = {"Apple Valley Recreation and Park District", "Tulare, City of", "Rialto, City of",
                "United States Department of Defense", "Temple City, City of", "Seal Beach, City of", "Goleta, City of"}
        self.assertFalse([r["id"] for r in rows.values() if {a.strip() for a in r["agency_match"].split("|")} & held])


class AboutStatsTest(unittest.TestCase):
    def test_about_page_numbers_come_from_the_build(self):
        fx = Fixture().build()
        html = (fx.dir / "app" / "about.html").read_text()
        got = dict(re.findall(r"<!--stat:([a-z_]+)-->(.*?)<!--/stat-->", html))
        for k in ("researched_pct", "definite_pct", "agencies", "counties", "wilderness", "first_checked", "last_checked"):
            self.assertIn(k, got)
        self.assertEqual(got["counties"], "2")
        self.assertEqual(got["researched_pct"], f"{fx.sizes['acres_with_researched_rule_pct']:g}%")
        self.assertEqual(got["definite_pct"], f"{fx.sizes['acres_with_definite_cited_rule_pct']:g}%")
        self.assertEqual(got["wilderness"], str(fx.sizes["wilderness_areas"]))
        # Mapped areas by verdict: the same counts as sizes.json "areas_by_status" (no hand-typed numbers).
        by = fx.sizes["areas_by_status"]
        self.assertEqual(got["areas_total"], f"{fx.sizes['areas']:,}")
        for k, st in bm.VERDICT_STATS:
            self.assertEqual(got[k], f"{by.get(st, 0):,}", k)

    def test_live_about_page_matches_the_build(self):
        """The committed About page carries the committed build's numbers (rebuilding rewrites both together)."""
        html = (REPO / "app" / "about.html").read_text()
        got = dict(re.findall(r"<!--stat:([a-z_]+)-->(.*?)<!--/stat-->", html))
        sizes = json.loads((REPO / "data" / "weekly" / "sizes.json").read_text())
        self.assertEqual(got["areas_total"], f"{sizes['areas']:,}")
        for k, st in bm.VERDICT_STATS:
            self.assertEqual(got[k], f"{sizes['areas_by_status'].get(st, 0):,}", k)
        self.assertEqual(sum(int(got[k].replace(",", "")) for k, _ in bm.VERDICT_STATS), sizes["areas"])
        self.assertEqual(got["researched_pct"], f"{sizes['acres_with_researched_rule_pct']:g}%")
        self.assertEqual(got["definite_pct"], f"{sizes['acres_with_definite_cited_rule_pct']:g}%")
        self.assertIn("<h2>What changed this week</h2>", html)


class StatewideTest(unittest.TestCase):
    """ca = norcal + socal: config consistency, merged raw inputs, caution clipping, prefetch through the active region's fetch."""
    def test_ca_is_norcal_plus_socal(self):
        R = bm.REGIONS["regions"]
        ca, nc, sc = R["ca"], R["norcal"], R["socal"]
        self.assertEqual(ca["compose"], ["norcal", "socal"])
        self.assertEqual(sorted(ca["counties"]), sorted(nc["counties"] + sc["counties"]))
        self.assertEqual(len(ca["counties"]), 58)
        self.assertFalse(set(nc["counties"]) & set(sc["counties"]))
        self.assertEqual(sorted(sum(ca["search_groups"].values(), [])), sorted(ca["counties"]))
        for kind in ("cpad", "counties", "faa", "nsufr", "faa_airports", "wilderness", "nlcs"):
            self.assertEqual(ca["raw"][kind], [nc["raw"][kind], sc["raw"][kind]], kind)
        self.assertEqual(bm.REGIONS["active"], "ca", "statewide is live (activated after the SoCal data and size checks)")

    def test_merged_raw_drops_duplicates(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        cell = feat({"CEILING": 100}, box(0, 0, 1, 1))
        (tmp / "a.geojson").write_text(json.dumps(fc([cell, feat({"CEILING": 0}, box(1, 0, 2, 1))])))
        (tmp / "b.geojson").write_text(json.dumps(fc([cell, feat({"CEILING": 200}, box(2, 0, 3, 1))])))
        (tmp / "o1.json").write_text(json.dumps({"elements": [{"type": "way", "id": 1}, {"type": "way", "id": 2}]}))
        (tmp / "o2.json").write_text(json.dumps({"elements": [{"type": "way", "id": 2}, {"type": "relation", "id": 2}]}))
        saved = bm.RAW
        bm.RAW = tmp
        try:
            self.assertEqual(len(bm.load_raw(["a.geojson", "b.geojson"])["features"]), 3)
            self.assertEqual(len(bm.load_raw(["o1.json", "o2.json"])["elements"]), 3)
            self.assertEqual(len(bm.load_raw(["a.geojson", "missing.geojson"], need_all=False)["features"]), 2)
            with self.assertRaises(SystemExit):
                bm.load_raw(["a.geojson", "missing.geojson"])
            self.assertTrue(bm.raw_exists(["missing.geojson", "a.geojson"]))
        finally:
            bm.RAW = saved

    def test_clip_ring_keeps_inside_edges_exact(self):
        ring = [[-1.0, -1.0], [5.0, -1.0], [5.0, 1.0], [-1.0, 1.0], [-1.0, -1.0]]   # runs past x = 2
        c = bm.clip_ring(ring, (-2, -2, 2, 2))
        self.assertEqual(max(p[0] for p in c), 2)
        self.assertIn([-1.0, -1.0], c)
        self.assertTrue(bm.inside((0, 0), c) and bm.inside((1.9, 0.5), c) and not bm.inside((3, 0), c))
        self.assertIs(bm.clip_ring(ring, (-9, -9, 9, 9)), ring)   # fully inside: unchanged
        self.assertEqual(bm.clip_ring(ring, (10, 10, 11, 11)), [])

    def test_spot_outside_the_region_gets_no_circle_and_missing_osm_airports_is_a_warning(self):
        far = {"id": "far-spot-test", "landowner": "Somebody", "unit_name": "Far field", "takeoff_landing": "Permitted", "overflight": "Not verified",
               "spot": "yes", "lat": "34.0", "lon": "-118.0", "radius_m": "200", "confidence": "high", "source_url": "https://example.gov/f",
               "verified_on": "2026-12-04"}
        fx = Fixture(extra_rows=[far])
        (fx.dir / "data" / "raw" / "airports.json.gz").unlink()
        fx.build()
        self.assertNotIn("spot-far-spot-test", fx.areas)
        self.assertTrue(any("airports.json.gz" in w and "no OSM airport outlines" in w for w in fx.sizes["warnings"]))

    def test_prefetch_sources_never_hold_the_active_regions_deploy(self):
        spec = importlib.util.spec_from_file_location("weekly_p", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        self.assertEqual(set(wk.region_sources("ca")), set(wk.region_sources("norcal")) | set(wk.region_sources("socal")))
        tmp = pathlib.Path(tempfile.mkdtemp())
        fail = lambda: (_ for _ in ()).throw(RuntimeError("upstream down"))
        wk.RAW, wk.STATE, wk.SOURCES = tmp, tmp, {}
        wk.REGIONS = {"active": "x", "prefetch": ["y"], "regions": {"x": {"raw": {}}, "y": {"raw": {}}}}
        wk.region_sources = lambda n=None: {"x_cpad.geojson": fail} if n == "x" else {"y_cpad.geojson": fail}
        wk.fetch(["--region", "x", "--no-legacy"])
        res = json.loads((tmp / "fetch.json").read_text())
        self.assertEqual(res["x_cpad.geojson"]["status"], "error")             # the live region's failure still holds it
        self.assertEqual(res["y_cpad.geojson"]["status"], "error-optional")    # the prefetched region's never does


NEAR_SPOT = {"id": "near-spot-test", "landowner": "Test County Parks", "agency_match": "Test County Parks", "unit_name": "Test field",
             "takeoff_landing": "Permitted", "overflight": "Not verified", "spot": "yes", "lat": "40.505", "lon": "-121.495",
             "radius_m": "50", "confidence": "high", "source_url": "https://example.gov/field", "verified_on": "2026-12-04"}


class RulesDetailSplitTest(unittest.TestCase):
    """Display text moves to app/rules-detail.json; the index keeps what decides an answer."""
    @classmethod
    def setUpClass(cls):
        cls.fx = Fixture(extra_rows=[NEAR_SPOT]).build()

    def test_index_has_no_display_text_and_detail_has_it(self):
        C, D = self.fx.compact_rules, self.fx.detail
        researched = [k for k, r in C.items() if r.get("auto") != "yes" and not r.get("spot") == "yes" and k != "airport-property"]
        self.assertTrue(researched)
        for k in researched:
            self.assertFalse(set(C[k]) & set(bm.DETAIL_FIELDS), k)
            self.assertFalse(set(C[k]) & set(bm.DROP_FIELDS), k)
            for f in ("takeoff_landing", "source_url", "verified_on", "confidence"):
                if bm_rule(k).get(f):
                    self.assertIn(f, C[k], f"{k}: {f} decides the answer, so it stays in the index")
        some = next(k for k in researched if bm_rule(k).get("quote"))
        self.assertEqual(D[some]["quote"], bm_rule(some)["quote"])

    def test_spot_rows_keep_their_text_and_autos_drop_their_id(self):
        spots = [k for k, r in self.fx.compact_rules.items() if r.get("spot") == "yes"]
        self.assertTrue(spots)
        for k in spots:
            self.assertNotIn(k, self.fx.detail)
        autos = [r for r in self.fx.compact_rules.values() if r.get("auto") == "yes"]
        self.assertTrue(autos and all("id" not in r for r in autos))
        self.assertTrue(all(self.fx.map["rules"][k]["id"] == k for k in self.fx.map["rules"]))


def bm_rule(rid):
    return next(r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline="")) if r["id"] == rid)


class SocalWave1Test(unittest.TestCase):
    """SoCal wave 1/1b review decisions (overrides.json): no rule claims more land than its source covers."""
    def setUp(self):
        self.rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}

    def test_usfs_socal_only_the_forests_its_source_names(self):
        r = self.rows["usfs-socal"]
        units = {u.strip() for u in r["unit_match"].split("|")}
        # Wave 1 named three forests; wave 2 found no UAS forest order for Angeles or Sequoia, so they join (one row, not copies).
        self.assertEqual(units, {"San Bernardino National Forest", "Cleveland National Forest", "Los Padres National Forest",
                                 "Angeles National Forest", "Sequoia National Forest"})
        self.assertIn("closure orders", r["condition"])
        self.assertNotIn("usfs-angeles", self.rows)
        self.assertNotIn("usfs-sequoia-kern", self.rows)

    def test_definite_answers_have_a_real_source_url(self):
        # No source, no row: a relay-shortened document id is not a link, so those rows stay Not verified.
        bad = [rid for rid, r in self.rows.items() if r["takeoff_landing"] in ("Prohibited", "Permit needed", "Permitted")
               and not re.match(r"https?://", r["source_url"] or r["quote_url"] or "")]
        self.assertEqual(bad, [])
        # The three relay-redacted sources were restored with their full official URLs: researched answers stand.
        expect = {"mwd-dvl-skinner": "Prohibited", "mwd-socal": "Not verified", "glendale-parks": "Permit needed"}
        for rid, st in expect.items():
            self.assertEqual(self.rows[rid]["takeoff_landing"], st, rid)
            self.assertNotIn("redacted", self.rows[rid]["flags"], rid)
        self.assertEqual(self.rows["mwd-dvl-skinner"]["confidence"], "medium")
        self.assertIn("2003", self.rows["mwd-dvl-skinner"]["flags"])

    def test_wave2_review(self):
        self.assertNotIn("sd-mission-bay-rc-field", self.rows)  # a club field needs coordinates, not all of Mission Bay Park
        self.assertEqual(self.rows["county-riverside-filming"]["takeoff_landing"], "Not verified")  # filming permits only

    def test_dropped_rows_stay_out(self):
        # Eaton closure has no boundary (would have made all of Angeles NF Prohibited); '*' rows with no units name no land;
        # sd-city-reservoirs repeats sd-city-parks' units with a weaker answer; uc v2 is superseded by v3.
        for rid in ("usfs-angeles-eaton-fire", "sp-channel-coast", "sp-san-luis-obispo-coast-district", "sd-city-reservoirs",
                    "uc-nature-reserves-norcal-v2"):
            self.assertNotIn(rid, self.rows)
        self.assertIn("uc-nature-reserves-norcal-v3", self.rows)

    def test_paramount_is_a_spot_not_the_whole_unit(self):
        r = self.rows["nps-samo-paramount-ranch"]
        self.assertEqual((r["spot"], r["unit_match"], r["takeoff_landing"]), ("yes", "", "Permitted"))
        self.assertIn("electric", r["condition"].lower())
        self.assertLessEqual(int(r["radius_m"]), 300)

    def test_military_context_is_not_a_land_rule(self):
        mil = [rid for rid, r in self.rows.items() if "Department of Defense" in r["agency_match"] or
               any(w in rid for w in ("pendleton", "miramar", "edwards-afb", "china-lake", "vandenberg", "twentynine", "point-mugu-nbvc", "coronado"))]
        self.assertEqual(mil, [])

    def test_socal_agency_rows_are_not_bay_scoped(self):
        # An empty scope means the nine Bay counties, so a SoCal agency-wide row needs an explicit scope.
        ids = [json.loads(l)["id"] for f in ("socal_wave1.jsonl", "socal_wave1b.jsonl", "socal_wave2.jsonl")
               for l in (REPO / "data" / "research" / f).read_text().splitlines() if l.strip()]
        bad = [i for i in ids if i in self.rows and not self.rows[i]["unit_match"] and self.rows[i]["spot"] != "yes"
               and self.rows[i]["scope"] in ("", "bay")]
        self.assertEqual(bad, [])

    def test_only_permitted_rows_carry_a_condition(self):
        self.assertEqual(sorted(rid for rid, r in self.rows.items() if r.get("condition") and r["takeoff_landing"] != "Permitted"), [])


class ShippedBuildTest(unittest.TestCase):
    """The committed app/ build is the active region's, inside the budgets the weekly job enforces."""
    def test_active_build_within_budgets(self):
        regions = json.loads((REPO / "data" / "regions.json").read_text())
        sizes = json.loads((REPO / "data" / "weekly" / "sizes.json").read_text())
        b = regions["budgets"]
        self.assertEqual(sizes["region"], regions["active"])
        self.assertLessEqual(b["index_max_kb"], 860, "index cap: map-data.js loads on every visit")
        self.assertLessEqual(sizes["index_kb"], b["index_max_kb"])
        self.assertLessEqual((REPO / "app" / "map-data.js").stat().st_size, b["index_max_kb"] * 1024)
        self.assertLessEqual(sizes["tile_max_kb"], b["tile_max_kb"])
        self.assertLessEqual(sizes["tiles"], b["tile_count"])
        self.assertEqual(sizes["warnings"], [])

    def test_statewide_agency_rows_skip_the_bay(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        for rid in ("usfws-norcal", "cdfw-wildlife-areas-norcal", "usace-norcal"):
            self.assertEqual(rows[rid]["scope"], "ca-ex-bay", rid)
        self.assertEqual(rows["usbr-general-v2"]["scope"], "ca")
        self.assertEqual(rows["nps-norcal"]["scope"], "ca", "the Bay has only unit-scoped NPS rows, so NPS is statewide (safety review #8)")
        ex = bm.rule_scope({"id": "x", "scope": "ca-ex-bay"})
        self.assertEqual(len(ex), 49)
        self.assertNotIn("Alameda", ex)
        self.assertIn("Riverside", ex)


class SafetyReviewBuildTest(unittest.TestCase):
    """docs/reviews/safety-2026-12-05.md: build-side findings."""
    def test_spot_with_unit_match_never_claims_the_whole_unit(self):  # finding 7
        spot = dict(NEAR_SPOT, id="unit-spot-test", unit_match="Test County Park", confidence="low", lat="40.95", lon="-121.95")
        ban = {"id": "test-county-ban", "landowner": "Test County", "agency_match": "Test County Parks", "scope": "county:Westco",
               "takeoff_landing": "Prohibited", "overflight": "Not verified", "confidence": "high", "source_url": "https://example.gov/ban",
               "verified_on": "2026-12-04", "quote": "No drones."}
        fx = Fixture(extra_rows=[spot, ban]).build()
        self.assertEqual(fx.areas["cpad-4"]["rule"], "test-county-ban")

    def test_spot_owner_is_the_cpad_agency_or_nobody(self):
        self.assertEqual(bm.spot_owner({"landowner": "California State Parks"}), "California Department of Parks and Recreation")
        self.assertEqual(bm.spot_owner({"landowner": "National Park Service"}), "United States National Park Service")
        self.assertEqual(bm.spot_owner({"landowner": "x", "agency_match": "Concord, City of"}), "Concord, City of")
        self.assertEqual(bm.spot_owner({"landowner": "[not stated] (field run by East Bay RC)"}), "")
        fx = Fixture(extra_rows=[NEAR_SPOT]).build()
        self.assertEqual(fx.areas["spot-near-spot-test"]["owner"], "Test County Parks")
        self.assertIn("near-spot-test", fx.map["spots"])

    def test_wilderness_keeps_non_forest_service_parts(self):  # finding 6
        A, B = box(-121.2, 40.8, -121.1, 40.9), box(-121.1, 40.8, -121.0, 40.9)
        data = fc([feat({"WILDERNESSNAME": "Split Peak", "_src": 0}, A),
                   feat({"WILDERNESSNAME": "Split Peak Wilderness", "AGENCY": "FS", "_src": 1}, A),
                   feat({"WILDERNESSNAME": "Split Peak Wilderness", "AGENCY": "BLM", "_src": 1}, B)])
        saved = bm.load_raw
        bm.load_raw = lambda name, need_all=True: data if name == "w" else saved(name, need_all)
        try:
            out = bm.wilderness_features({"raw": {"wilderness": "w"}}, [])
        finally:
            bm.load_raw = saved
        self.assertEqual(len(out), 2, [(o[0], o[1]) for o in out])
        self.assertEqual(sorted(o[1] for o in out), ["", "BLM"])

    def test_safety_review_rows(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.assertEqual(rows["usace-norcal"]["takeoff_landing"], "Prohibited")  # 12: same 'is prohibited' quote as usace-general
        self.assertEqual(rows["usace-norcal"]["quote"].strip()[:60], rows["usace-general"]["quote"].strip()[:60])
        self.assertEqual(rows["sd-city-parks"]["takeoff_landing"], "Not verified")  # 13: gliders only
        self.assertEqual(rows["midpen-district"]["scope"], "county:Santa Clara|San Mateo|Santa Cruz")  # 9
        self.assertNotEqual(rows["osa-coyote-valley"]["spot"], "yes")  # 1/10: agency-wide, not a 2 km circle
        self.assertEqual(rows["nps-samo-paramount-ranch"]["radius_m"], "0")  # 14
        self.assertLessEqual(int(rows["sp-seacliff"]["radius_m"]), 60)  # 15
        sizes = json.loads((REPO / "data" / "weekly" / "sizes.json").read_text())
        for ag in ("United States National Park Service", "Midpeninsula Regional Open Space District"):
            self.assertNotIn(ag, sizes["agency_rows_leave_auto"])


class RuleRowCheckTest(unittest.TestCase):
    """build_map.check_rule_rows: the build fails on rows the app would misread (verifier follow-up to the safety review)."""
    def row(self, **kw):
        return dict({"id": "x", "takeoff_landing": "Permitted", "verified_on": "2026-12-01", "confidence": "high"}, **kw)

    def test_good_rows_pass_and_the_live_sheet_passes(self):
        import datetime
        bm.check_rule_rows([self.row(), self.row(takeoff_landing="Not verified", verified_on="", confidence="")], datetime.date(2026, 12, 5))
        bm.check_rule_rows(list(csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))))

    def test_bad_rows_fail(self):
        import datetime
        today = datetime.date(2026, 12, 5)
        for kw in ({"takeoff_landing": ""}, {"takeoff_landing": "Permited"}, {"verified_on": "2026-12"}, {"verified_on": "10/29/2026"},
                   {"verified_on": "2027-01-01"}, {"verified_on": "2026-02-30"}, {"confidence": ""}, {"confidence": "certain"}):
            with self.assertRaises(SystemExit, msg=kw):
                bm.check_rule_rows([self.row(**kw)], today)


class SocalWave3Test(unittest.TestCase):
    """SoCal wave 3 reviewer rulings (Sinny, 2026-12-06): an uncertain answer never moves toward allowed."""
    def setUp(self):
        self.rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}

    def test_rulings(self):
        self.assertNotIn("usfs-r5", self.rows)  # would loosen Forest Service holdings on auto; two rows stay
        self.assertIn("usfs-norcal", self.rows); self.assertIn("usfs-socal", self.rows)
        self.assertEqual(self.rows["city-poway-parks"]["takeoff_landing"], "Not verified")  # emergency-period ban only
        self.assertNotIn("usfs-day-canyon-preserve", self.rows)  # disputed owner, unlinked source
        self.assertEqual(self.rows["blm-socal-v2"]["takeoff_landing"], "Not verified"); self.assertNotIn("blm-socal", self.rows)
        self.assertEqual(self.rows["sp-san-timoteo-canyon"]["takeoff_landing"], "Prohibited")
        self.assertIn("950-26-002", self.rows["sp-san-timoteo-canyon"]["section_cite"])
        for rid in ("blm-el-mirage", "blm-imperial-sand-dunes"):  # model-aircraft mention / sub-area ban: not definite
            self.assertEqual(self.rows[rid]["takeoff_landing"], "Not verified", rid)
        for rid in ("rancho-simi-rpd", "city-chino-hills-parks"):  # conditional permissions: named units + condition
            self.assertTrue(self.rows[rid]["unit_match"] and self.rows[rid]["condition"], rid)

    def test_manager_ban_beats_owner_permit(self):
        fx_rules = {"own": {"id": "own", "takeoff_landing": "Permit needed", "overflight": "Not verified"},
                    "ban": {"id": "ban", "takeoff_landing": "Prohibited", "overflight": "Prohibited", "flags": "", "source_url": "https://x.gov"}}
        derived = {}
        did = bm.managed_rule(fx_rules, derived, fx_rules["ban"], "Manager", "Owner", owner_rule="own")
        self.assertTrue(did.endswith("-pn"))
        self.assertEqual((derived[did]["takeoff_landing"], derived[did]["owner_status"]), ("Prohibited", "Permit needed"))
        self.assertIn("Owner's own rule: permit needed", derived[did]["jurisdiction_type"])


class SocalWave4Test(unittest.TestCase):
    """SoCal wave 4 reviewer rulings (Sinny, 2026-12-06)."""
    def setUp(self):
        self.rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}

    def test_rulings(self):
        r = self.rows
        # Chino Hills v2 (agency-wide Permitted, aggregator source) would loosen v1: v1 stays, limited to named units.
        self.assertNotIn("city-chino-hills-parks-v2", r)
        self.assertNotIn("Chino Hills Open Space", r["city-chino-hills-parks"]["unit_match"])
        self.assertNotIn("English Springs Park", r["city-chino-hills-parks"]["unit_match"])
        # RPV v2 supersedes v1 with the code text, same answer.
        self.assertNotIn("city-rancho-palos-verdes-parks", r)
        self.assertEqual(r["city-rancho-palos-verdes-parks-v2"]["takeoff_landing"], "Prohibited")
        # Minny's corrections: Ripley is under the Tehachapi/Great Basin order, and Heber Dunes is Ocotillo Wells District (no order found).
        self.assertIn("900-17-001", r["sp-ripley-desert-woodland-sp"]["section_cite"])
        self.assertEqual(r["sp-heber-dunes-svra"]["takeoff_landing"], "Not verified")
        # A row resting on the scrubbed State Clearinghouse number, with no linked rule, is never definite.
        self.assertEqual(r["lcwa"]["takeoff_landing"], "Not verified")
        # Partial-unit rules are limited to their units; an unconfirmed host stays low confidence (shown as Not verified).
        self.assertEqual(r["city-laguna-beach-parks"]["unit_match"], "Heisler Park | Main Beach Park | Treasure Island Beach")
        self.assertEqual(r["city-laguna-beach-parks"]["confidence"], "low")
        self.assertEqual(r["olivenhain-mwd"]["unit_match"], "Elfin Forest Recreational Reserve")
        # Scopes use the county's exact name (an unmatched scope silently maps nothing).
        counties = set(json.loads((REPO / "data" / "regions.json").read_text())["regions"]["ca"]["counties"])
        for row in r.values():
            sc = row.get("scope") or ""
            if sc.startswith("county:"):
                self.assertLessEqual(set(sc[7:].split("|")), counties, row["id"])
        # A designated-area or film-form source is never a definite yes.
        self.assertEqual(r["city-malibu-parks"]["takeoff_landing"], "Not verified")


class FreshnessWave3Test(unittest.TestCase):
    """Freshness wave 3 (2026-12-07 PT, integrated 2026-12-08): 18 unchanged rows re-dated; city-la-verne-parks replaced by
    -v2 (quote re-copied clean, CPAD keys verbatim); 3 rows blocked twice keep their answer with a re-check flag; the
    researcher checked the retired sp-santa-cruz-district-v2 quote, so the live -v3 row is not re-dated."""
    def test_integration(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        checks = [json.loads(l) for l in open(REPO / "research" / "freshness_3_checks.jsonl")]
        self.assertEqual(len(checks), 23)
        for c in checks:
            if c["result"] == "unchanged" and c["id"] in rows:
                self.assertGreaterEqual(rows[c["id"]]["verified_on"], c["checked_on"], c["id"])  # a later wave may re-verify it
            if c["result"] == "blocked":
                self.assertTrue(rows[c["id"]]["flags"].startswith("Blocked twice"), c["id"])
                self.assertIn("re-check spring 2027", rows[c["id"]]["flags"])
        self.assertNotIn("city-la-verne-parks", rows)
        v2 = rows["city-la-verne-parks-v2"]
        self.assertEqual((v2["agency_match"], v2["unit_match"], v2["scope"], v2["takeoff_landing"]), ("La Verne, City of", "", "county:Los Angeles", "Permit needed"))
        self.assertIn("city-designated", v2["quote"]); self.assertNotIn("citydesignated", v2["quote"])
        self.assertNotIn("sp-santa-cruz-district-v2", rows)
        # -v3's own quote wasn't re-checked in wave 3; wave 3b did, and replaced it with -v4 (FreshnessWave3bTest).
        self.assertNotIn("sp-santa-cruz-district-v3", rows)


class FreshnessWave3bTest(unittest.TestCase):
    """Freshness wave 3b (2026-12-08): sp-santa-cruz-district-v3's quote changed wording (the page now names the park);
    same ban, so -v4 replaces it with the CPAD keys byte-identical (the research row's '||' unit separators are restored to
    v3's exact string by overrides.json)."""
    def test_integration(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.assertNotIn("sp-santa-cruz-district-v3", rows)
        v4 = rows["sp-santa-cruz-district-v4"]
        old = {r["id"]: r for r in csv.DictReader(io.StringIO(subprocess.run(
            ["git", "-C", str(REPO), "show", "fc0ee2a:data/rules.csv"], capture_output=True, text=True).stdout))}.get("sp-santa-cruz-district-v3")
        if old:  # history available (not a shallow checkout)
            for k in ("agency_match", "unit_match", "scope", "takeoff_landing"):
                self.assertEqual(v4[k], old[k], k)
        self.assertNotIn("||", v4["unit_match"])
        self.assertEqual(len([u for u in v4["unit_match"].split(" | ") if u]), 14)
        self.assertEqual((v4["takeoff_landing"], v4["verified_on"]), ("Prohibited", "2026-12-08"))
        self.assertIn("Henry Cowell Redwoods State Park is closed to the use of Model Aircraft", v4["quote"])


class FreshnessWave3cTest(unittest.TestCase):
    """Freshness wave 3c (2026-12-08): the 13 other Santa Cruz District unit pages. 8 state the ban, 5 are silent. Sinny:
    all 14 stay Prohibited under -v4 (silence never reads as allowed); v4's flags carry the evidence split, naming the 5
    silent units by their exact CPAD names."""
    SILENT = ["Lighthouse Field State Beach", "Twin Lakes State Beach", "The Forest of Nisene Marks State Park",
              "Rancho San Andrés Castro Adobe", "Santa Cruz Mission State Historic Park"]

    def test_integration(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        v4 = rows["sp-santa-cruz-district-v4"]
        self.assertEqual(v4["takeoff_landing"], "Prohibited")
        self.assertTrue(v4["flags"].startswith("Unit pages checked 2026-12-08: 8 state the ban directly; 5 are silent ("))
        units = [u.strip() for u in v4["unit_match"].split("|") if u.strip()]
        self.assertEqual(len(units), 14)
        checks = [json.loads(l) for l in open(REPO / "research" / "freshness_3c_checks.jsonl") if l.strip()]
        self.assertEqual(sorted(c["unit"] for c in checks if c["result"] == "silent"), sorted(self.SILENT))
        for u in self.SILENT:
            self.assertIn(u, units); self.assertIn(u, v4["flags"])
        o = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]["sp-santa-cruz-district-v4"]["set"]
        self.assertTrue(v4["flags"].startswith(o["flags_prefix"]))   # same result from the JSONL path


class FreshnessWave4Test(unittest.TestCase):
    """Freshness waves 4/4b (2026-12-08; Sinny rulings 2026-12-09). Fremont: FMC 12.20.060(y) ban, Prohibited (high),
    verified in full by 4c (only exception: emergency landing); on Fremont land EBRPD manages the owner's rule stays v1
    (owner_rule_by_manager), so those 12 areas are unchanged. Shoreline: the city page names drones verbatim (rule 9fb47a20),
    Prohibited (medium) on mountain-view-shoreline-v2 with the exact CPAD unit name; mv-shoreline (unmapped) retired.
    FAA safety guidance is never a land rule: Contra Costa and Livermore stay Not verified with a flag."""
    def test_integration(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        for gone in ("mountain-view-shoreline", "mv-shoreline"):
            self.assertNotIn(gone, rows)
        f = rows["fremont-parks-v2"]
        self.assertEqual((f["takeoff_landing"], f["confidence"], f["agency_match"], f["unit_match"], f["scope"]),
                         ("Prohibited", "high", "Fremont, City of", "", ""))
        self.assertTrue(f["quote"].startswith("(y) Launch, land, or operate a drone within any park or recreation area. This subsection "
                                              "shall not apply to an emergency landing"))
        self.assertTrue(f["flags"].startswith("Verified in full 2026-12-08 (freshness 4c); only exception is emergency landing"))
        # fremont-parks (v1, Not verified) is kept only as the owner's rule on Fremont land EBRPD manages: it claims no land itself.
        self.assertEqual((rows["fremont-parks"]["takeoff_landing"], rows["fremont-parks"]["agency_match"]), ("Not verified", ""))
        o = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["owner_rule_by_manager"]
        self.assertEqual(o["fremont-parks-v2"]["East Bay Regional Park District"]["use"], "fremont-parks")
        line = next(l for l in (REPO / "app" / "map-data.js").read_text().splitlines() if l.startswith("window.MAP = "))
        mrules = json.loads(line[len("window.MAP = "):].rstrip().rstrip(";"))["rules"]
        self.assertIn("mgr-ebrpd-tilden-fremont-city-of-nv", mrules)  # the 12 EBRPD-managed Fremont areas, unchanged from main
        self.assertFalse([k for k, r in mrules.items() if r.get("derived_from") == "fremont-parks-v2"])
        m = rows["mountain-view-shoreline-v2"]
        self.assertEqual((m["takeoff_landing"], m["confidence"], m["agency_match"], m["unit_match"]),
                         ("Prohibited", "medium", "Mountain View, City of", "Shoreline at Mountain View Park"))
        self.assertTrue(m["quote"].startswith("Prohibited: Drones"))
        self.assertTrue(m["flags"].startswith("Council action pending, recheck after 8 Dec."))
        self.assertIn("38.9(d)", m["section_cite"])
        for i in ("contra-costa-county", "livermore-city-parks"):  # a later wave may re-date them (wave 7: contra-costa "none")
            self.assertEqual((rows[i]["takeoff_landing"], rows[i]["quote"]), ("Not verified", ""))
            self.assertGreaterEqual(rows[i]["verified_on"], "2026-12-08")
            self.assertIn("2026-12-08: the agency's drone page states FAA recreational guidelines only", rows[i]["flags"])  # later waves prefix their own note
        for i in ("pao-airport", "usace-general", "solano-county-parks"):
            self.assertEqual(rows[i]["verified_on"], "2026-12-08")
        # The unreadable and "gone" rows of wave 4 keep their answers.
        c4 = [json.loads(l) for l in open(REPO / "research" / "freshness_4_checks.jsonl") if l.strip()]
        for c in c4:
            if c["result"] in ("unreadable", "gone") and c["id"] in rows:
                self.assertNotEqual(rows[c["id"]]["takeoff_landing"], "Permitted", c["id"])


class FreshnessWave1Test(unittest.TestCase):
    """Freshness re-check wave 1 (2026-12-07): unchanged rows re-dated, changed rows replaced by -v2."""
    def test_integration(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        checks = [json.loads(l) for l in open(REPO / "research" / "freshness_1_checks.jsonl")]
        self.assertEqual(len(checks), 51)
        for c in checks:
            if c["result"] == "unchanged":
                self.assertGreaterEqual(rows[c["id"]]["verified_on"], c["checked_on"], c["id"])  # a later wave may re-verify it
            else:
                self.assertNotIn(c["id"], rows, c["id"])
                self.assertIn(c["replacement_id"], rows, c["id"])
        cc = rows["scc-parks-coyote-creek-model-airfield-v2"]  # corrected point, inside Coyote Creek Parkway (CPAD)
        self.assertEqual((cc["lat"], cc["lon"], cc["spot"]), ("37.1731", "-121.6817", "yes"))
        self.assertEqual(rows["scc-parks-rancho-san-antonio-model-airfield-v2"]["confidence"], "low")  # approximate, spills off the park
        self.assertEqual(rows["sp-tomales-bay-v2"]["takeoff_landing"], "Prohibited")

    def test_sfpuc_keeps_its_own_answer(self):
        """Sinny 2026-12-07: SF Park Code (sf-ggp-v2) governs Rec & Park land, not SFPUC watershed, even though CPAD names the
        whole City and County as manager. A manager copy applies only where the cited rule's own scope covers the land."""
        why = bm.NO_MANAGER_COPY["sfpuc-watershed-lands"]["sf-ggp-v2"]
        self.assertIn("Rec & Park", why)
        self.assertIsNone(bm.manager_rule_for("sfpuc-watershed-lands", "sf-ggp-v2"))
        self.assertEqual(bm.manager_rule_for("sfpuc-watershed-lands", "other-rule"), "other-rule")
        self.assertEqual(bm.manager_rule_for("some-owner", "sf-ggp-v2"), "sf-ggp-v2")
        line = next(l for l in (REPO / "app" / "map-data.js").read_text().splitlines() if l.startswith("window.MAP = "))
        rules = json.loads(line[len("window.MAP = "):].rstrip().rstrip(";"))["rules"]
        self.assertFalse([k for k, r in rules.items() if r.get("derived_from") == "sf-ggp-v2" and "public-utilities" in k])
class FreshnessWave2Test(unittest.TestCase):
    """Freshness re-check wave 2 (Sinny rulings, 2026-12-07)."""
    def test_rulings(self):
        rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        checks = {c["id"]: c for c in map(json.loads, open(REPO / "research" / "freshness_2_checks.jsonl"))}
        self.assertEqual(len(checks), 61)
        # Missing evidence is not rescission: the three Bay Area District units stay Prohibited, flagged, not re-dated.
        for rid in ("sp-bothe-napa-valley", "sp-jack-london", "sp-candlestick-point"):
            r = rows[rid]
            self.assertEqual((r["takeoff_landing"], r["confidence"]), ("Prohibited", "medium"), rid)
            self.assertIn("re-check spring 2027", r["flags"]); self.assertLess(r["verified_on"], "2026-11-01")
            self.assertNotIn(rid + "-v2", rows)
        self.assertEqual(rows["oakland-city-property-v2"]["takeoff_landing"], "Not verified")  # Film Office page only
        # Palo Alto: a preserve page that states the ban keeps it; film-policy-only bans are Not verified.
        self.assertEqual(rows["pa-openspace-foothills-v2"]["takeoff_landing"], "Prohibited")
        # (Their film-policy-only reads stayed Not verified; the J3 follow-up, 2026-12-10, superseded them with -v3 rows on the
        # city code, PAMC 22.04.200(a), not on the film policy.)
        for rid in ("pa-openspace-arastradero", "pa-openspace-baylands", "pa-openspace-other"):
            self.assertNotIn(rid + "-v2", rows)
            self.assertEqual(rows[rid + "-v3"]["section_cite"][:39], "Palo Alto Municipal Code § 22.04.200(a)", rid)
        # Blocked rows are left as they were, for wave 3.
        for rid in ("morgan-hill-parks", "los-gatos-parks", "lah-byrne"):
            self.assertEqual(checks[rid]["result"], "blocked"); self.assertLess(rows[rid]["verified_on"], "2026-11-01", rid)
        # The duplicate Coyote Creek club row is retired; the county-sourced v2 row is the single record.
        self.assertNotIn("sccmas-coyote-creek", rows); self.assertIn("scc-parks-coyote-creek-model-airfield-v2", rows)
        ov_rows = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]
        for rid, c in checks.items():
            if c["result"] == "unchanged" and rid != "sccmas-coyote-creek":
                self.assertGreaterEqual(rows[rid]["verified_on"], c["checked_on"], rid)  # a later wave may re-verify it
            if c["result"] in ("changed", "gone") and rid not in ("sp-bothe-napa-valley", "sp-jack-london", "sp-candlestick-point"):
                self.assertNotIn(rid, rows)
                rep = c["replacement_id"]
                while rep not in rows:  # a later wave may supersede the replacement too: follow the drop's "superseded by"
                    m = re.search(r"superseded by ([a-z0-9-]+)", (ov_rows.get(rep) or {}).get("why", ""))
                    self.assertTrue(m, f"{rid}: replacement {rep} is gone with no successor")
                    rep = m.group(1)
                old_map = (rows[rep]["agency_match"], rows[rep]["scope"])
                self.assertFalse(old_map[0].startswith(("City of", "Town of")), rep)  # CPAD names kept
        self.assertEqual(bm.CITY_RULE["Menlo Park"], "mp-city-parks-v2")


class SocalSitesTest(unittest.TestCase):
    """SoCal designated flying sites, waves 1-2 (Sinny, 2026-12-07)."""
    def setUp(self):
        self.rows = {r["id"]: r for r in csv.DictReader(open(REPO / "data" / "rules.csv", newline=""))}
        self.over = json.loads((REPO / "data" / "research" / "overrides.json").read_text())["rows"]

    def test_held_and_unmapped_fields_ship_no_row(self):
        # Corps land: only a Permit needed spot, and only with a current lease plus an adopted Corps document naming the field.
        # None qualified, so these stay held. Fields without agency-sourced coordinates get no row (never a unit-wide yes).
        for rid in ("la-city-apollo-xi-field", "la-city-apollo-xi-field-v2", "county-san-bernardino-parks-prado-airpark-field",
                    "county-san-bernardino-parks-prado-airpark-field-v2", "county-la-santa-fe-dam-field", "county-la-whittier-narrows-field",
                    "sd-mission-bay-rc-field-v2", "long-beach-el-dorado-east-field"):
            self.assertNotIn(rid, self.rows, rid)
            self.assertTrue(self.over[rid]["drop"] and self.over[rid]["why"], rid)
        for row in self.rows.values():  # a spot on Corps land would need its own Corps authorization: none ships
            if row["spot"] == "yes":
                self.assertNotEqual(row["agency_match"], "United States Army Corps of Engineers", row["id"])

    def test_bob_swenson_is_a_county_permit_spot(self):
        r = self.rows["county-orange-parks-bob-swenson-field"]
        self.assertEqual((r["spot"], r["takeoff_landing"], r["agency_match"]), ("yes", "Permit needed", "Orange, County of"))
        self.assertTrue(r["lat"] and r["lon"] and 0 < int(r["radius_m"]) <= 120)
        self.assertEqual(bm.spot_owner(r), "Orange, County of")
        meta = next(l for l in (REPO / "app" / "map-data.js").read_text().splitlines() if l.startswith("window.MAP = "))
        self.assertIn("county-orange-parks-bob-swenson-field", json.loads(meta[len("window.MAP = "):].rstrip().rstrip(";"))["spots"])

    def test_city_rows(self):
        r = self.rows
        self.assertEqual(r["city-ontario-parks"]["takeoff_landing"], "Not verified")  # no ban isn't permission; 5-mile airport rule
        self.assertIn("7-1.1004(a)", r["city-ontario-parks"]["flags"]); self.assertEqual(r["city-ontario-parks"]["condition"], "")
        self.assertNotIn("city-walnut-parks", r)
        self.assertIn("(D)(12)", r["city-walnut-parks-v2"]["section_cite"])
        for rid in ("city-walnut-parks-v2", "city-rancho-cucamonga-parks", "city-san-bernardino-parks", "city-oxnard-parks"):
            self.assertEqual(r[rid]["takeoff_landing"], "Prohibited", rid)
        for rid in ("city-fontana-parks", "city-moreno-valley-parks", "city-corona-parks", "city-temecula-parks", "city-pomona-parks", "city-ventura-parks"):
            self.assertEqual(r[rid]["takeoff_landing"], "Not verified", rid)
            self.assertTrue(r[rid]["agency_match"].endswith(", City of") and not r[rid]["unit_match"], rid)


class OverflightMostRestrictiveTest(unittest.TestCase):
    """Overflight is most-restrictive-wins (Sinny, 2026-12-06): when the owner's rule wins on takeoff but has no fly-over
    answer, the managing agency's order-based Prohibited / Permit needed overflight rule applies to flying over."""
    OWN = {"id": "own", "landowner": "Owner City", "takeoff_landing": "Prohibited", "overflight": "Not verified", "flags": "own flags",
           "source_url": "https://owner.gov/code", "verified_on": "2026-12-06", "confidence": "medium", "section_cite": "OMC §1"}
    MGR = {"id": "mgr", "landowner": "Manager Dept", "takeoff_landing": "Permit needed", "overflight": "Permit needed",
           "overflight_note": "Permit covers flying over.", "source_url": "https://mgr.gov/reg", "verified_on": "2026-12-06",
           "confidence": "high", "section_cite": "14 CCR 550(aa)"}

    def run_case(self, own=None, mgr=None):
        rules = {"own": dict(self.OWN, **(own or {})), "mgr": dict(self.MGR, **(mgr or {}))}
        derived = {}
        return bm.over_rule(rules, derived, "own", rules["mgr"], "Manager Dept"), derived

    def test_manager_overflight_fills_the_owners_gap(self):
        did, derived = self.run_case()
        self.assertEqual(did, "own-ovr-manager-dept")
        d = derived[did]
        self.assertEqual((d["takeoff_landing"], d["overflight"]), ("Prohibited", "Permit needed"))  # takeoff stays the owner's
        self.assertEqual((d["derived_from"], d["over_from"], d["over_by"]), ("own", "mgr", "Manager Dept"))
        self.assertNotIn("managed_by", d)  # the app's "managing agency prohibits" wording is for takeoff copies only
        self.assertIn("14 CCR 550(aa)", d["overflight_note"])
        self.assertTrue(d["flags"].startswith("Flying over:"))

    def test_never_weaker_never_weak_sources(self):
        for own, mgr in (({"overflight": "Prohibited"}, None),        # owner already has a fly-over answer
                         ({"overflight": "Not restricted"}, None),    # owner's own answer is kept, never overwritten
                         (None, {"overflight": "Not restricted"}),    # a manager "yes" is never passed on
                         (None, {"overflight": "Not verified"}),
                         (None, {"section_cite": "Film permit page; Park Code not loaded"}),  # not order-based
                         (None, {"confidence": "low"})):
            did, derived = self.run_case(own, mgr)
            self.assertEqual((did, derived), ("own", {}), (own, mgr))

    def test_goleta_slough_shipped(self):
        """Goleta Slough Ecological Reserve: City of Santa Barbara owns it (Prohibited takeoff, no fly-over rule) and CDFW
        manages it (14 CCR 550(aa): Permit needed for flying over). The shipped map says both."""
        line = next(l for l in (REPO / "app" / "map-data.js").read_text().splitlines() if l.startswith("window.MAP = "))
        meta = json.loads(line[len("window.MAP = "):].rstrip().rstrip(";"))
        sizes = json.loads((REPO / "data" / "weekly" / "sizes.json").read_text())
        self.assertGreater(sizes["overflight_from_manager"], 0)
        found = {}
        for f in (REPO / "app" / "tiles").glob("*.json"):
            for a in bm.decode_tile(json.loads(f.read_text()))["areas"]:
                if a["id"] in ("cpad-20", "cpad-831"):
                    found[a["id"]] = a
        self.assertEqual(set(found), {"cpad-20", "cpad-831"})
        for a in found.values():
            self.assertEqual(a["name"], "Goleta Slough Ecological Reserve")
            r = meta["rules"][a["rule"]]  # the index stores a copy's own fields; its base rule holds the rest
            base = meta["rules"][r["derived_from"]]
            self.assertEqual(r["derived_from"], "city-santa-barbara-parks")
            self.assertEqual(base["takeoff_landing"], "Prohibited")
            self.assertEqual((r["overflight"], r["over_from"]), ("Permit needed", "cdfw-wildlife-areas-norcal"))


class VesselWatersTest(unittest.TestCase):
    def test_territorial_waters_record_is_a_caution_not_a_blanket_no(self):
        fx = Fixture()
        raw = fx.dir / "data" / "raw" / "nsufr.geojson"
        d = json.loads(raw.read_text())
        d["features"].append(feat({"FAA_ID": "20190517-DOD-N/A-US Territorial Waters Boundaries-42", "Floor": "Surface", "Ceiling": "400' AGL",
                                   "Airspace": "Airspace over waters from US shore to line (12NM)"}, box(-121.95, 40.0, -121.9, 40.05)))
        raw.write_text(json.dumps(d))
        fx.build()
        by = {c["id"]: c for c in fx.map["cautions"]}
        w = by["20190517-DOD-N/A-US Territorial Waters Boundaries-42"]
        self.assertEqual(w["severity"], "caution")
        self.assertIn("military vessel", w["detail"])
        self.assertEqual(by["X-DOD-TEST-SITE"]["severity"], "no", "other national security areas stay a federal No")


class GamesOffSeasonTest(unittest.TestCase):
    """2026-12-08: the first weekly run after the last home game (Nov 28) was held because the schedule had no games
    ("kept-old"), which would hold every run until August. An empty schedule is now "off-season" (no hold) only when the
    kept games.json has no future games and it's Dec-Jul; in season, or with future games kept, it still holds."""
    PAGE = ('<script type="application/ld+json">{"@graph":[%s]}</script>')
    EV = '{"@type":"SportsEvent","name":"Stanford vs. X","startDate":"2027-09-04T02:00:00Z","location":{"name":"Stanford Stadium, Stanford, CA"}}'

    def run_games(self, page, kept, now):
        spec = importlib.util.spec_from_file_location("weekly_games", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        wk.GAMES = pathlib.Path(tempfile.mkdtemp()) / "games.json"
        if kept is not None:
            wk.GAMES.write_text(json.dumps(kept))
        before = wk.GAMES.read_text() if kept is not None else None
        wk.get = lambda url, **kw: (200, "text/html", page.encode())
        res = wk.fetch_games(now=wk.dt.datetime.fromisoformat(now))
        return wk, res, before

    PAST = [{"name": "Stanford vs. SMU", "kickoff": "2026-11-28T20:30:00+00:00", "tbd": False}]

    def test_off_season_does_not_hold(self):
        wk, res, before = self.run_games(self.PAGE % "", self.PAST, "2026-12-08T05:00:00+00:00")
        self.assertEqual(res["status"], "off-season")
        self.assertEqual(wk.GAMES.read_text(), before)  # kept file untouched

    def test_empty_schedule_in_season_still_holds(self):
        _, res, _ = self.run_games(self.PAGE % "", self.PAST, "2027-08-05T05:00:00+00:00")
        self.assertEqual(res["status"], "kept-old")

    def test_empty_schedule_with_future_games_kept_still_holds(self):
        future = self.PAST + [{"name": "Stanford vs. Y", "kickoff": "2027-01-10T20:00:00+00:00", "tbd": True}]
        _, res, _ = self.run_games(self.PAGE % "", future, "2026-12-08T05:00:00+00:00")
        self.assertEqual(res["status"], "kept-old"); self.assertEqual(res["future_kept"], 1)

    def test_fetch_error_still_holds_and_games_still_update(self):
        spec = importlib.util.spec_from_file_location("weekly_games2", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        wk.GAMES = pathlib.Path(tempfile.mkdtemp()) / "games.json"
        def boom(url, **kw):
            raise OSError("502")
        wk.get = boom
        self.assertEqual(wk.fetch_games(now=wk.dt.datetime(2026, 12, 8, tzinfo=wk.dt.timezone.utc))["status"], "error")
        wk2, res, _ = self.run_games(self.PAGE % self.EV, self.PAST, "2027-03-01T00:00:00+00:00")
        self.assertEqual(res["status"], "updated"); self.assertEqual(len(json.loads(wk2.GAMES.read_text())), 1)

    def test_report_guard(self):
        spec = importlib.util.spec_from_file_location("weekly_games3", REPO / "scripts" / "weekly.py")
        wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wk)
        wk.STATE = pathlib.Path(tempfile.mkdtemp())
        for st, held in (("off-season", False), ("kept-old", True), ("error", True)):
            (wk.STATE / "fetch.json").write_text(json.dumps({"games.json": {"status": st}}))
            with contextlib.redirect_stdout(io.StringIO()):
                wk.report()
            g = json.loads((wk.STATE / "guard.json").read_text())
            self.assertEqual(g["auto_deploy"], not held, st)


class FreshnessTest(unittest.TestCase):
    """weekly.py freshness(): when each definite answer lapses to Not verified, matching app/route-core.js."""
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("weekly_f", REPO / "scripts" / "weekly.py")
        cls.wk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.wk)

    def test_expiry_matches_the_app(self):
        js = (REPO / "app" / "route-core.js").read_text()
        self.assertIn(f"const EXPIRE_DAYS = {self.wk.EXPIRE_DAYS};", js)

    def test_last_checked_uses_automated_check_only_on_match(self):
        lc = self.wk.last_checked
        self.assertEqual(lc({"verified_on": "2026-10-01", "auto_checked_on": "2026-11-20", "auto_status": "match"}), "2026-11-20")
        self.assertEqual(lc({"verified_on": "2026-10-01", "auto_checked_on": "2026-11-20", "auto_status": "changed"}), "2026-10-01")
        self.assertEqual(lc({}), "")

    def test_only_definite_answers_listed_with_lapse_date(self):
        rows = [{"id": "a", "takeoff_landing": "Prohibited", "confidence": "high", "verified_on": "2026-10-29"},
                {"id": "b", "takeoff_landing": "Not verified", "confidence": "high", "verified_on": "2026-01-01"},
                {"id": "c", "takeoff_landing": "Permitted", "confidence": "low", "verified_on": "2026-01-01"},
                {"id": "d", "takeoff_landing": "Permit needed", "confidence": "medium", "verified_on": "2026-05-01"},
                {"id": "e", "takeoff_landing": "Not verified", "overflight": "Not restricted", "confidence": "high", "verified_on": "2026-12-04"}]
        f = self.wk.freshness(rows, today=bm_date("2026-12-04"))
        self.assertEqual([x["id"] for x in f], ["d", "a", "e"])  # lapsed first, then soonest
        self.assertEqual((f[0]["lapses_on"], f[0]["days_left"]), ("2026-10-28", -37))
        self.assertEqual(f[1]["lapses_on"], "2027-04-27")


def bm_date(s):
    import datetime
    return datetime.date.fromisoformat(s)


class GeometryTest(unittest.TestCase):
    def test_union_rejects_unmatched_outlines(self):
        a, b = box(0, 0, 1, 1), box(1.00001, 0, 2, 1)
        self.assertIsNone(bm.union_outline([a, b]))

    def test_ring_index_matches_plain_test(self):
        ring = WEST
        ix = bm.RingIndex([ring])
        for pt in [(-121.5, 40.5), (-121.99, 40.99), (-120.5, 40.5), (-121.5, 41.2)]:
            self.assertEqual(pt in ix, bm.inside(pt, ring), pt)

    def test_size_tolerance_bounded(self):
        self.assertEqual(bm.size_tol([box(0, 0, 0.01, 0.01)]), 0.00004)
        self.assertLessEqual(bm.size_tol([box(0, 0, 3, 3)]), 0.00015)  # ~15 m, under the 40 m near-boundary warning


class SearchMergeTest(unittest.TestCase):
    """One park split across fee owners is one search result; same-named parks that don't touch stay separate."""
    def e(self, rid, lon, lat, typ="City land", county="Westco", size=1.0, d=0.01):
        return ["Creek Park", lat, lon, rid, county, typ, size, (lon - d, lat - d, lon + d, lat + d)]

    def test_touching_pieces_merge_at_largest_with_other_rules(self):
        out = bm.merge_split_units([self.e("a", -121.0, 38.0, size=1), self.e("b", -120.985, 38.0, "State land", size=5),
                                    self.e("c", -120.97, 38.0, size=2)])  # a-b-c chained, each touching the next
        self.assertEqual(out, [["Creek Park", 38.0, -120.985, "b", "Westco", "Several owners", ["a", "c"]]])

    def test_far_apart_or_other_county_stay_separate(self):
        out = bm.merge_split_units([self.e("a", -121.0, 38.0), self.e("b", -120.5, 38.0), self.e("c", -121.0, 38.0, county="Eastco")])
        self.assertEqual(len(out), 3)
        self.assertTrue(all(len(x) == 6 for x in out), "unmerged entries carry no other-rule list")

    def test_place_type_from_owner_level(self):
        self.assertEqual(bm.place_type({"kind": "park", "level": "State"}), "State land")
        self.assertEqual(bm.place_type({"kind": "wilderness"}), "Wilderness")
        self.assertEqual(bm.place_type({"kind": "park"}), "Park")

    def test_fixture_search_entries_have_county_and_type(self):
        fx = Fixture()
        fx.build()
        s = json.loads((fx.dir / "app" / "search.json").read_text())
        self.assertTrue(s and all(len(x) in (6, 7) and x[4] and x[5] for x in s), s[:3])


if __name__ == "__main__":
    unittest.main(verbosity=1)

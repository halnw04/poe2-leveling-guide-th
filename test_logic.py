# -*- coding: utf-8 -*-
"""ทดสอบตรรกะอ่าน log + เลื่อนไกด์ (รัน: python -m unittest test_logic.py)"""
import os
import tempfile
import unittest

from leveling_overlay import (LogTailer, RouteTracker, fetch_newer_guide, load_guide, parse_line,
                              reward_totals, section_keys)

GUIDE = load_guide(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide_th.json"))
ROUTE = GUIDE["route"]


def gen(area, lvl=1):
    return '2026/12/05 20:00:00 1 abc [DEBUG Client 1] Generating level %d area "%s" with seed 42\n' % (lvl, area)


class ParseTest(unittest.TestCase):
    def test_area(self):
        self.assertEqual(parse_line(gen("G1_4", 4)), ("area", "g1_4", 4))

    def test_level(self):
        line = "2026/12/05 20:00:00 1 abc [INFO Client 1] : Somchai (Warrior) is now level 12"
        self.assertEqual(parse_line(line), ("level", "Somchai", 12))

    def test_scene_ignored(self):
        self.assertIsNone(parse_line("[INFO Client 1] [SCENE] Set Source [The Grelwood]"))


class TrackerTest(unittest.TestCase):
    def name(self, t):
        return t.section()["name"]

    def test_full_route_walk(self):
        """เดินตามลำดับไกด์ทุกโซน ต้องเลื่อนตามครบทุกขั้น"""
        t = RouteTracker(ROUTE)
        for i, sec in enumerate(ROUTE):
            t.enter(sec["zone"][0])
            self.assertEqual(t.index, i, "ค้างที่ %s แทน %s" % (self.name(t), sec["name"]))

    def test_town_visit_to_sell_does_not_skip(self):
        t = RouteTracker(ROUTE)
        t.enter("g1_1"); t.enter("g1_town"); t.enter("g1_2"); t.enter("g1_4")
        self.assertEqual(self.name(t), "The Grelwood")
        t.enter("g1_town")  # แวะขายของ
        self.assertEqual(self.name(t), "The Grelwood")
        t.enter("g1_4")
        self.assertEqual(self.name(t), "The Grelwood")
        t.enter("g1_5")
        self.assertEqual(self.name(t), "The Red Vale")

    def test_waypoint_side_trip(self):
        t = RouteTracker(ROUTE)
        for z in ("g1_1", "g1_town", "g1_2", "g1_4"):
            t.enter(z)
        idx = t.index
        t.enter("g1_6")  # ไปเก็บ waypoint ใน Grim Tangle
        self.assertEqual(t.index, idx)
        self.assertTrue(t.side_trip)
        t.enter("g1_4")
        self.assertEqual(t.index, idx)
        self.assertFalse(t.side_trip)

    def test_start_mid_campaign(self):
        t = RouteTracker(ROUTE)
        t.enter("g3_7")
        self.assertEqual(self.name(t), "The Azak Bog")

    def test_interludes_any_order(self):
        t = RouteTracker(ROUTE)
        t.enter("g4_11_2")
        t.enter("p3_town")
        self.assertEqual(t.section()["act"], "Interlude 3")
        t.enter("p3_1")
        t.enter("p1_town")
        self.assertEqual(t.section()["act"], "Interlude 1")

    def test_unknown_area_ignored(self):
        t = RouteTracker(ROUTE)
        t.enter("g1_2")
        idx = t.index
        t.enter("hideoutfelled")
        self.assertEqual(t.index, idx)


class TailerTest(unittest.TestCase):
    def test_tail_and_partial_lines(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "Client.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write(gen("G1_1") + gen("G1_town"))
            tl = LogTailer(p)
            self.assertEqual([e[1] for e in tl.last_events()], ["g1_1", "g1_town"])
            self.assertEqual(tl.poll(), [])
            with open(p, "a", encoding="utf-8") as f:
                line = gen("G1_2", 2)
                f.write(line[:30])
            self.assertEqual(tl.poll(), [])
            with open(p, "a", encoding="utf-8") as f:
                f.write(line[30:])
            self.assertEqual(tl.poll(), [("area", "g1_2", 2)])


class UpdateTest(unittest.TestCase):
    def test_section_keys_unique(self):
        keys = section_keys(ROUTE)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys[0], "g1_1#1")

    def test_fetch_newer_only(self):
        import pathlib
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "g.json")
            with open(p, "w", encoding="utf-8") as f:
                f.write('{"revision": 5, "route": [1]}')
            url = pathlib.Path(p).as_uri()
            self.assertIsNotNone(fetch_newer_guide(4, url=url))
            self.assertIsNone(fetch_newer_guide(5, url=url))
            self.assertIsNone(fetch_newer_guide(1, url=url + "missing"))


class DataTest(unittest.TestCase):
    def test_totals(self):
        got, total = reward_totals(ROUTE, set())
        self.assertEqual(got["sp"], 0)
        self.assertEqual(total["spirit"], 100)
        self.assertEqual(total["res"], 30)
        self.assertGreaterEqual(total["sp"], 20)

    def test_step_kinds(self):
        for sec in ROUTE:
            for kind, text in sec["steps"]:
                self.assertIn(kind, "mpot")
                self.assertTrue(text)


if __name__ == "__main__":
    unittest.main()

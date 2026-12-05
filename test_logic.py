# -*- coding: utf-8 -*-
"""ทดสอบตรรกะอ่าน log + เลื่อนไกด์ (รัน: python -m unittest test_logic.py)"""
import os
import tempfile
import unittest

from leveling_overlay import (LogTailer, RouteTracker, fetch_newer_guide, load_guide, parse_line,
                              reward_totals, section_keys, match_reward, auto_main_steps,
                              step_key)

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

    def test_reward_lines(self):
        ev = parse_line("2026/12/05 20:00:00 1 abc [INFO Client 1] : Som has received +40 to [Spirit|Spirit].")
        self.assertEqual(ev[:2], ("reward", "spirit"))
        ev = parse_line("2026/12/05 20:00:00 1 abc [INFO Client 1] : You have received 2 Weapon Set Passive Skill Points.")
        self.assertEqual(ev[:2], ("reward", "sp"))
        self.assertIsNone(parse_line("2026/12/05 20:00:00 1 abc [INFO Client 1] Renly: has received nothing"))

    def test_thai_client_real_lines(self):
        """บรรทัดจริงจาก Client.txt เกมภาษาไทย"""
        pre = "2026/07/15 21:39:22 96899125 3ef231e0 [INFO Client 27548] : "
        self.assertEqual(parse_line(pre + "ฮาโดนแฮค (Gemling Legionnaire) ขึ้นเลเวล 89 แล้ว\r"),
                         ("level", "ฮาโดนแฮค", 89))
        # ไม่ใช่รางวัลแคมเปญ: ห้ามติ๊กอะไร
        self.assertIsNone(parse_line(pre + "คุณได้รับแต้มพาสซีฟแอตลาสวิหาร 6 แต้ม"))
        self.assertIsNone(parse_line(pre + "ไอเทม 2 ชิ้นได้รับการตรวจสอบ"))
        self.assertIsNone(parse_line(pre + "ฮาโดนแฮค ถูกสังหาร"))
        self.assertIsNone(parse_line(pre + "Blueye_B เข้าสู่ด่าน"))
        # รูปแบบที่คาดว่าแคมเปญจะใช้ (ตามแบบข้อความแอตลาส)
        self.assertEqual(parse_line(pre + "คุณได้รับแต้มพาสซีฟ 2 แต้ม")[:2], ("reward", "sp"))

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


class AutoTickTest(unittest.TestCase):
    def idx(self, zone, n=1):
        return section_keys(ROUTE).index("%s#%d" % (zone, n))

    def test_beira_res(self):
        i = self.idx("g1_2")
        key = match_reward(ROUTE, i, "g1_2", "res", set())
        self.assertIn("Beira", ROUTE[i]["steps"][int(key.split(":")[1])][1])

    def test_lute_in_town(self):
        """ได้แต้มสกิลตอนส่งพิณในเมือง ต้องติ๊กขั้นพิณ ไม่ใช่ขั้นอื่น"""
        done = set()
        crow = match_reward(ROUTE, self.idx("g1_11"), "g1_11", "sp", done)
        self.assertTrue(crow.startswith("g1_11#1"))
        done.add(crow)
        lute = match_reward(ROUTE, self.idx("g1_town", 5), "g1_town", "sp", done)
        self.assertTrue(lute.startswith("g1_13_1#1"), lute)

    def test_no_cross_act(self):
        self.assertIsNone(match_reward(ROUTE, self.idx("g2_1"), "g2_1", "spirit", set()))

    def test_auto_main(self):
        keys = auto_main_steps(ROUTE, 0, 2)
        self.assertIn(step_key(ROUTE, 0, 0), keys)
        self.assertTrue(all(k.startswith(("g1_1#", "g1_town#")) for k in keys))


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

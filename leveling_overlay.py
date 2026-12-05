# -*- coding: utf-8 -*-
"""
PoE2 Leveling Guide TH - overlay ช่วยวิ่ง Act ภาษาไทยสำหรับ Path of Exile 2

ทำงานยังไง:
  - อ่านไฟล์ log ของเกม (Client.txt) อย่างเดียว เพื่อดูว่าเราเข้าโซนไหน
  - ไม่อ่านหน่วยความจำเกม ไม่กดปุ่มแทน ไม่ยุ่งกับตัวเกม (ปลอดภัยตามกฎ GGG
    แบบเดียวกับ overlay ช่วยเลเวลตัวอื่นๆ)

ใช้ Python มาตรฐานล้วน (tkinter) ไม่ต้องลงอะไรเพิ่ม
"""
import json
import os
import re
import sys

APP_NAME = "PoE2 Leveling Guide TH"
APP_VERSION = "1.2.1"

# ---------------------------------------------------------------------------
# ที่อยู่ไฟล์
# ---------------------------------------------------------------------------

def app_dir():
    """โฟลเดอร์ของโปรแกรม (รองรับทั้งรันเป็น .py และ .exe ที่แพ็กด้วย PyInstaller)"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    """ไฟล์ข้อมูลที่ติดมากับโปรแกรม: ถ้ามีไฟล์วางข้างๆ exe ให้ใช้อันนั้นก่อน (แก้ไกด์เองได้)"""
    local = os.path.join(app_dir(), name)
    if os.path.exists(local):
        return local
    base = getattr(sys, "_MEIPASS", app_dir())
    return os.path.join(base, name)


CONFIG_PATH = os.path.join(app_dir(), "config.json")


def candidate_log_paths():
    """เดาตำแหน่ง Client.txt ที่พบบ่อยบน Windows"""
    tails = [
        r"Program Files (x86)\Steam\steamapps\common\Path of Exile 2\logs\Client.txt",
        r"Program Files\Steam\steamapps\common\Path of Exile 2\logs\Client.txt",
        r"SteamLibrary\steamapps\common\Path of Exile 2\logs\Client.txt",
        r"Steam\steamapps\common\Path of Exile 2\logs\Client.txt",
        r"Games\SteamLibrary\steamapps\common\Path of Exile 2\logs\Client.txt",
        r"Program Files (x86)\Grinding Gear Games\Path of Exile 2\logs\Client.txt",
        r"Program Files\Grinding Gear Games\Path of Exile 2\logs\Client.txt",
        r"Grinding Gear Games\Path of Exile 2\logs\Client.txt",
        r"Games\Path of Exile 2\logs\Client.txt",
        r"Path of Exile 2\logs\Client.txt",
    ]
    paths = []
    for drive in "CDEFGH":
        for t in tails:
            paths.append(drive + ":\\" + t)
    # อ่านรายชื่อคลัง Steam จาก libraryfolders.vdf (กรณีลงเกมไว้ไดรฟ์อื่น)
    for vdf in (r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf",
                r"C:\Program Files\Steam\steamapps\libraryfolders.vdf"):
        try:
            with open(vdf, encoding="utf-8", errors="replace") as f:
                for m in re.finditer(r'"path"\s+"([^"]+)"', f.read()):
                    lib = m.group(1).replace("\\\\", "\\")
                    paths.append(os.path.join(lib, "steamapps", "common",
                                              "Path of Exile 2", "logs", "Client.txt"))
        except OSError:
            pass
    return paths


def find_client_log():
    for p in candidate_log_paths():
        if os.path.isfile(p):
            return p
    return ""


# ---------------------------------------------------------------------------
# อ่าน log
# ---------------------------------------------------------------------------

# ตัวอย่างบรรทัดใน Client.txt:
#   2026/12/05 20:00:00 123 abc [DEBUG Client 1] Generating level 4 area "G1_4" with seed 12345
#   2026/12/05 20:00:01 123 abc [INFO Client 1] [SCENE] Set Source [The Grelwood]
# ใช้รหัสโซน (G1_4) เป็นหลัก เพราะไม่ขึ้นกับภาษาเกม (เล่นภาษาไทยก็ใช้ได้)
RE_GENERATING = re.compile(r'Generating level (\d+) area "([^"]+)"')
# อังกฤษ: ": Somchai (Warrior) is now level 12"
# ไทย (ยืนยันจาก Client.txt จริง): ": ชื่อ (Gemling Legionnaire) ขึ้นเลเวล 92 แล้ว"
RE_LEVEL_UP = re.compile(r"\] : ([^\s:()]+) \(([^)]+)\) (?:is now level|ขึ้นเลเวล) (\d+)")


# ข้อความรับรางวัลถาวรในเกม เช่น
#   ": Somchai has received +10% to [Resistances|Cold Resistance]."
#   ": You have received 2 Weapon Set Passive Skill Points."
# เกมภาษาไทย (จาก Client.txt จริง): ": คุณได้รับแต้มพาสซีฟแอตลาสวิหาร 6 แต้ม" (ของแผนที่ ไม่ใช่แคมเปญ)
# จึงจับเฉพาะ "คุณได้รับ ..." / "ชื่อ ได้รับ ..." และตัดข้อความที่ไม่ใช่รางวัลแคมเปญออก
RE_REWARD = re.compile(r"\] : ((?:You have received|\S+ has received|คุณได้รับ|\S+ ได้รับ(?!การ)).*)$")
REWARD_IGNORE = ("แอตลาส", "Atlas", "ได้รับการตรวจสอบ", "identified")
RE_MARKUP_KEY = re.compile(r"\[([A-Za-z ]+)\|")


def reward_category(text):
    """จัดกลุ่มรางวัล: sp / spirit / res / life / mana / other"""
    keys = " ".join(RE_MARKUP_KEY.findall(text)).lower()
    low = text.lower()
    if "passive skill point" in low or "แต้ม" in text or "พาสซีฟ" in text:
        return "sp"
    if "spirit" in keys or "spirit" in low:
        return "spirit"
    if "resist" in keys or "resist" in low or "ต้านทาน" in text:
        return "res"
    if "life" in keys or "maximum life" in low or "ชีวิต" in text:
        return "life"
    if "mana" in keys or "maximum mana" in low or "มานา" in text:
        return "mana"
    return "other"


def step_category(text):
    """จัดกลุ่มรางวัลของขั้นในไกด์ (ให้ตรงกับ reward_category)"""
    if "Skill Points" in text:
        return "sp"
    if "Spirit +" in text:
        return "spirit"
    if re.search(r"ต้าน\S* \+\d+%|ต้านธาตุ", text):
        return "res"
    if "Life +" in text:
        return "life"
    if "Mana +" in text:
        return "mana"
    return "other"


def parse_line(line):
    """คืนค่า ('area', area_id, level) / ('level', ชื่อ, เลเวล) / ('reward', กลุ่ม, ข้อความ) / None"""
    m = RE_GENERATING.search(line)
    if m:
        return ("area", m.group(2).lower(), int(m.group(1)))
    m = RE_LEVEL_UP.search(line)
    if m:
        return ("level", m.group(1), int(m.group(3)))
    m = RE_REWARD.search(line.rstrip("\r"))
    if m and not any(w in m.group(1) for w in REWARD_IGNORE):
        return ("reward", reward_category(m.group(1)), m.group(1).strip())
    return None


class LogTailer:
    """ตามอ่านบรรทัดใหม่ของ Client.txt (เหมือน tail -f) แบบไม่ล็อกไฟล์ของเกม"""

    def __init__(self, path):
        self.path = path
        self.pos = None
        self._buf = b""

    def last_events(self, max_bytes=2_000_000):
        """อ่านท้ายไฟล์ตอนเปิดโปรแกรม เพื่อรู้โซนล่าสุดที่อยู่ แล้วตั้งตำแหน่งไว้ท้ายไฟล์"""
        events = []
        with open(self.path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            data = f.read()
            self.pos = f.tell()
        for raw in data.splitlines():
            ev = parse_line(raw.decode("utf-8", errors="replace"))
            if ev:
                events.append(ev)
        return events

    def poll(self):
        """คืนรายการ event จากบรรทัดใหม่ตั้งแต่ครั้งก่อน"""
        events = []
        size = os.path.getsize(self.path)
        if self.pos is None or size < self.pos:  # ไฟล์ถูกล้าง/สร้างใหม่
            self.pos = 0 if self.pos is not None else size
            self._buf = b""
        if size == self.pos:
            return events
        with open(self.path, "rb") as f:
            f.seek(self.pos)
            data = f.read(size - self.pos)
            self.pos = f.tell()
        data = self._buf + data
        lines = data.split(b"\n")
        self._buf = lines.pop()  # บรรทัดที่ยังเขียนไม่จบ เก็บไว้รอบหน้า
        for raw in lines:
            ev = parse_line(raw.decode("utf-8", errors="replace"))
            if ev:
                events.append(ev)
        return events


# ---------------------------------------------------------------------------
# ตรรกะเลื่อนไกด์ตามโซน
# ---------------------------------------------------------------------------

def is_town(area_id):
    return area_id.endswith("_town")


class RouteTracker:
    """จำว่าตอนนี้อยู่ส่วนไหนของไกด์ และเลื่อนเองเมื่อเข้าโซนใหม่

    กติกา:
      - เข้าโซนเดิม: อยู่ที่เดิม
      - เข้าเมือง: ถ้าขั้นถัดไปคือเมืองนี้ เลื่อนไป / ถ้าเป็นเมืองของ Act อื่น กระโดดไป
        นอกนั้นถือว่าแวะเมือง (ขายของ) ไม่เลื่อน
      - เข้าโซนธรรมดา: หาข้างหน้าในระยะ WINDOW ขั้น ถ้าไม่เจอหาย้อนหลังในระยะเดียวกัน
        ถ้ายังไม่เจอแต่เป็นโซนของ Act อื่น กระโดดไป (เช่นเปิดโปรแกรมกลางเกม หรือทำ Interlude สลับลำดับ)
        นอกนั้นถือว่าแวะ (เช่นไปเก็บ Waypoint) ไม่เลื่อน
    """
    WINDOW = 4

    def __init__(self, route, index=0):
        self.route = route
        self.index = max(0, min(index, len(route) - 1))
        self.current_area = None  # รหัสโซนที่อยู่จริงตอนนี้
        self.side_trip = False

    def section(self, i=None):
        return self.route[self.index if i is None else i]

    def _matches(self, i, area_id):
        return area_id in self.route[i]["zone"]

    def _find(self, area_id, start, stop, step):
        i = start
        while 0 <= i < len(self.route) and i != stop:
            if self._matches(i, area_id):
                return i
            i += step
        return None

    def _nearest_other_act(self, area_id):
        cur_act = self.section()["act"]
        best = None
        for i in range(len(self.route)):
            if self._matches(i, area_id) and self.route[i]["act"] != cur_act:
                if best is None or abs(i - self.index) < abs(best - self.index):
                    best = i
                    if i > self.index:
                        break
        return best

    def enter(self, area_id):
        """เรียกเมื่อเข้าโซนใหม่ คืน True ถ้าตำแหน่งไกด์เปลี่ยน"""
        area_id = area_id.lower()
        self.current_area = area_id
        old = self.index
        target = None
        if self._matches(self.index, area_id):
            target = self.index
        elif is_town(area_id):
            nxt = self.index + 1
            if nxt < len(self.route) and self._matches(nxt, area_id):
                target = nxt
            else:
                target = self._nearest_other_act(area_id)
        else:
            target = self._find(area_id, self.index + 1, self.index + 1 + self.WINDOW, 1)
            if target is None:
                target = self._find(area_id, self.index - 1, self.index - 1 - self.WINDOW, -1)
            if target is None:
                target = self._nearest_other_act(area_id)
        if target is None:
            self.side_trip = True
            return False
        self.side_trip = False
        self.index = target
        return self.index != old

    def next_main_section(self):
        """ขั้นถัดไปที่มีเควสหลัก (ข้ามโซนเสริม) ไว้โชว์ 'ต่อไป'"""
        for i in range(self.index + 1, len(self.route)):
            sec = self.route[i]
            if any(kind in "mp" for kind, _ in sec["steps"]):
                return sec
        return None

    def go(self, delta):
        self.index = max(0, min(len(self.route) - 1, self.index + delta))
        self.side_trip = False


RE_SP = re.compile(r"\+(\d+) Skill Points")
RE_SPIRIT = re.compile(r"Spirit \+(\d+)")
RE_RES = re.compile(r"ต้าน(?:น้ำแข็ง|สายฟ้า|ไฟ) \+(\d+)%")


def reward_totals(route, done):
    """รวมรางวัลถาวร (แต้มสกิล / Spirit / ต้านธาตุ) ที่ติ๊กแล้ว เทียบกับทั้งหมด"""
    got = {"sp": 0, "spirit": 0, "res": 0}
    total = {"sp": 0, "spirit": 0, "res": 0}
    for i, sec in enumerate(route):
        for k, (kind, text) in enumerate(sec["steps"]):
            if kind != "p":
                continue
            for key, rx in (("sp", RE_SP), ("spirit", RE_SPIRIT), ("res", RE_RES)):
                m = rx.search(text)
                if m:
                    total[key] += int(m.group(1))
                    if step_key(route, i, k) in done:
                        got[key] += int(m.group(1))
    return got, total


DIR_ANGLE = {"N": 90, "NNE": 67.5, "NE": 45, "ENE": 22.5, "E": 0, "ESE": -22.5, "SE": -45, "SSE": -67.5,
             "S": -90, "SSW": -112.5, "SW": -135, "WSW": -157.5, "W": 180, "WNW": 157.5, "NW": 135,
             "NNW": 112.5}
DIR_TH = {"N": "เหนือ ↑", "NE": "ตะวันออกเฉียงเหนือ ↗", "E": "ตะวันออก →", "SE": "ตะวันออกเฉียงใต้ ↘",
          "S": "ใต้ ↓", "SW": "ตะวันตกเฉียงใต้ ↙", "W": "ตะวันตก ←", "NW": "ตะวันตกเฉียงเหนือ ↖",
          "WNW": "ตะวันตกค่อนเหนือ ↖"}


def auto_main_steps(route, start, stop):
    """ขั้นเควสหลักของช่วงที่เดินผ่านมาแล้ว (ใช้ติ๊กอัตโนมัติเมื่อไปโซนถัดไป)"""
    out = []
    for i in range(max(0, start), min(stop, len(route))):
        for k, (kind, _t) in enumerate(route[i]["steps"]):
            if kind == "m":
                out.append(step_key(route, i, k))
    return out


def match_reward(route, index, area_id, category, done, back=14, ahead=2):
    """หาขั้น 'รางวัลถาวร' ที่น่าจะตรงกับรางวัลที่เพิ่งได้ (ยังไม่ติ๊ก กลุ่มเดียวกัน)
    เลือกโซนที่อยู่ตอนนี้ก่อน ถ้าไม่มีเลือกอันที่ใกล้ที่สุดย้อนหลัง (เช่น ส่งพิณให้ Una ในเมือง)"""
    cands = []
    act = route[index]["act"]
    for i in range(max(0, index - back), min(len(route), index + ahead + 1)):
        if route[i]["act"] != act and i != index:
            continue
        for k, (kind, text) in enumerate(route[i]["steps"]):
            if kind != "p" or step_category(text) != category:
                continue
            key = step_key(route, i, k)
            if key in done:
                continue
            here = area_id in route[i]["zone"]
            cands.append((0 if here else 1, abs(i - index) if i <= index else 100 + i, key))
    if not cands:
        return None
    return sorted(cands)[0][2]


def section_keys(route):
    """รหัสคงที่ของแต่ละช่วง (รหัสโซน#ครั้งที่) ไว้จำความคืบหน้า ไม่พังเมื่อไกด์ถูกอัปเดต"""
    seen, keys = {}, []
    for sec in route:
        z = sec["zone"][0]
        seen[z] = seen.get(z, 0) + 1
        keys.append("%s#%d" % (z, seen[z]))
    return keys


def step_key(route, i, k, _cache={}):
    keys = _cache.get(id(route))
    if keys is None or len(keys) != len(route):
        keys = _cache[id(route)] = section_keys(route)
    return "%s:%d" % (keys[i], k)


def load_guide(path=None):
    """โหลดไกด์ ถ้ามีทั้งไฟล์ข้างโปรแกรม (อัปเดตแล้ว) และไฟล์ที่ติดมากับ .exe ใช้ revision ที่ใหม่กว่า"""
    if path:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    best = None
    for cand in (os.path.join(app_dir(), "guide_th.json"),
                 os.path.join(getattr(sys, "_MEIPASS", app_dir()), "guide_th.json")):
        try:
            with open(cand, encoding="utf-8") as f:
                g = json.load(f)
        except (OSError, ValueError):
            continue
        if best is None or int(g.get("revision", 0)) > int(best.get("revision", 0)):
            best = g
    if best is None:
        raise OSError("ไม่พบ guide_th.json")
    return best


# อัปเดตไกด์อัตโนมัติ: โหลด guide_th.json ล่าสุดจาก GitHub (ไฟล์ข้อความอย่างเดียว ไม่ใช่โปรแกรม)
GUIDE_URL = "https://raw.githubusercontent.com/halnw04/poe2-leveling-guide-th/main/guide_th.json"


NEWS_URL = GUIDE_URL.replace("guide_th.json", "news_th.json")


def load_news():
    """ข่าว/สรุปแพตช์: ใช้ไฟล์ที่ revision ใหม่สุด (ข้างโปรแกรม หรือที่ติดมากับ .exe)"""
    best = {"revision": 0, "items": []}
    for cand in (os.path.join(app_dir(), "news_th.json"),
                 os.path.join(getattr(sys, "_MEIPASS", app_dir()), "news_th.json")):
        try:
            with open(cand, encoding="utf-8") as f:
                n = json.load(f)
        except (OSError, ValueError):
            continue
        if int(n.get("revision", 0)) > int(best.get("revision", 0)):
            best = n
    return best


def fetch_newer_guide(current_revision, url=GUIDE_URL, timeout=8, key="route"):
    """คืนไฟล์ใหม่ถ้าบน GitHub มี revision สูงกว่า ไม่งั้นคืน None (เน็ตหลุดก็คืน None)"""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "poe2-leveling-guide-th"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        if int(data.get("revision", 0)) > int(current_revision) and data.get(key):
            return data
    except Exception:
        pass
    return None


def load_area_names():
    try:
        with open(resource_path("areas.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------
# หน้าต่าง overlay
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "log_path": "",
    "index": 0,
    "done": [],
    "x": 40,
    "y": 120,
    "width": 400,
    "alpha": 0.9,
    "font_size": 11,
    "collapsed": False,
    "show_optional": True,
    "show_tips": True,
    "auto_update": True,
    "auto_tick": True,
    "auto_profile": True,
    "user_dirs": {},
    "profile": "ตัวหลัก",
    "profiles": {},
}

COL = {
    "bg": "#15171d",
    "head": "#232733",
    "fg": "#e8e6e3",
    "dim": "#8a8f9c",
    "gold": "#f2c14e",
    "tip": "#7cc4ff",
    "ok": "#7bd389",
    "warn": "#ff8a65",
    "btn": "#2e3342",
}
MARK = {"m": "•", "p": "★", "o": "◦", "t": "💡"}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def pick_font_family(tkfont, root):
    families = set(tkfont.families(root))
    for name in ("Leelawadee UI", "Leelawadee", "Tahoma", "Noto Sans Thai", "Loma", "Segoe UI"):
        if name in families:
            return name
    return "TkDefaultFont"


class OverlayApp:
    POLL_MS = 500

    def __init__(self, guide, cfg, demo_log=None):
        import tkinter as tk
        import tkinter.font as tkfont
        self.tk = tk
        self.guide = guide
        self.route = guide["route"]
        self.cfg = cfg
        prof = cfg.get("profiles", {}).get(cfg.get("profile", "ตัวหลัก"))
        if prof:
            cfg["index"], cfg["done"] = prof.get("index", 0), prof.get("done", [])
            cfg["pos"] = prof.get("pos")
        self.done = set(d for d in cfg.get("done", []) if "#" in d)  # ข้ามรูปแบบเก่า
        self.tracker = RouteTracker(self.route, self._index_of(cfg.get("pos"), cfg.get("index", 0)))
        self.area_names = load_area_names()
        self.area_level = None
        self.player_level = None
        self.tailer = None
        self.status = ""
        self.rewards_win = None
        self.news_win = None
        self.news = load_news()

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        try:
            self.root.attributes("-alpha", float(cfg["alpha"]))
        except tk.TclError:
            pass
        self.root.configure(bg=COL["bg"], highlightthickness=1, highlightbackground="#3a4050")
        self.family = pick_font_family(tkfont, self.root)
        self._build()
        self.root.geometry("+%d+%d" % (cfg["x"], cfg["y"]))

        path = demo_log or cfg.get("log_path") or find_client_log()
        self.set_log(path, initial=True)
        self.render()
        self.root.after(self.POLL_MS, self.poll)
        if cfg.get("auto_update", True):
            self.check_guide_update()

    # ---------- สร้าง UI ----------
    def font(self, delta=0, bold=False):
        return (self.family, int(self.cfg["font_size"]) + delta, "bold" if bold else "normal")

    def _btn(self, parent, text, cmd, tip=None):
        b = self.tk.Label(parent, text=text, bg=COL["btn"], fg=COL["fg"], font=self.font(-1, True),
                          padx=6, pady=1, cursor="hand2")
        b.bind("<Button-1>", lambda e: cmd())
        b.bind("<Enter>", lambda e: b.configure(bg="#41485c"))
        b.bind("<Leave>", lambda e: b.configure(bg=COL["btn"]))
        return b

    def _build(self):
        tk = self.tk
        w = int(self.cfg["width"])
        self.head = tk.Frame(self.root, bg=COL["head"])
        self.head.pack(fill="x")
        self.title_lbl = tk.Label(self.head, text="", bg=COL["head"], fg=COL["gold"], anchor="w",
                                  font=self.font(0, True), justify="left", wraplength=w - 190)
        self.title_lbl.pack(side="left", padx=(8, 4), pady=4, fill="x", expand=True)
        for text, cmd in (("✕", self.quit), ("—", self.toggle_collapse), ("⚙", self.open_settings),
                          ("★", self.open_rewards), ("📰", self.open_news), ("▶", lambda: self.step(1)), ("◀", lambda: self.step(-1))):
            self._btn(self.head, text, cmd).pack(side="right", padx=1, pady=4)
        for widget in (self.head, self.title_lbl):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
            widget.bind("<ButtonRelease-1>", self._drag_end)

        self.body = tk.Frame(self.root, bg=COL["bg"])
        self.sub_lbl = tk.Label(self.body, text="", bg=COL["bg"], fg=COL["dim"], anchor="w",
                                font=self.font(-1), justify="left", wraplength=w - 16)
        self.sub_lbl.pack(fill="x", padx=8, pady=(4, 2))
        # เข็มทิศเส้นประ: ชี้ทิศของเป้าหมายในโซน (โชว์เฉพาะโซนที่รู้ทิศแน่นอน)
        self.compass_row = tk.Frame(self.body, bg=COL["bg"])
        self.compass = tk.Canvas(self.compass_row, width=84, height=84, bg=COL["bg"], highlightthickness=0)
        self.compass.pack(side="left", padx=(6, 4))
        self.compass_txt = tk.Frame(self.compass_row, bg=COL["bg"])
        self.compass_txt.pack(side="left", fill="x", expand=True)
        self.steps_frame = tk.Frame(self.body, bg=COL["bg"])
        self.steps_frame.pack(fill="x", padx=6)
        self.next_lbl = tk.Label(self.body, text="", bg=COL["bg"], fg=COL["tip"], anchor="w",
                                 font=self.font(-1, True), justify="left", wraplength=w - 16)
        tk.Label(self.body, text="คลิกซ้าย = ติ๊ก · คลิกขวา = ตั้งทิศเข็มทิศเอง 🧭 · ติ๊กอัตโนมัติเมื่อผ่านโซน/ได้รางวัล",
                 bg=COL["bg"], fg="#5b606b", font=self.font(-3), anchor="w", justify="left",
                 wraplength=w - 16).pack(fill="x", padx=8, pady=(2, 0))
        self.next_lbl.pack(fill="x", padx=8, pady=(6, 0))
        self.totals_lbl = tk.Label(self.body, text="", bg=COL["head"], fg=COL["gold"], anchor="w",
                                   font=self.font(-2, True), padx=6, pady=2)
        self.totals_lbl.pack(fill="x", padx=6, pady=(6, 0))
        self.status_lbl = tk.Label(self.body, text="", bg=COL["bg"], fg=COL["dim"], anchor="w",
                                   font=self.font(-3), justify="left", wraplength=w - 16)
        self.status_lbl.pack(fill="x", padx=8, pady=(2, 6))
        if not self.cfg.get("collapsed"):
            self.body.pack(fill="x")

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry("+%d+%d" % (e.x_root - self._dx, e.y_root - self._dy))

    def _drag_end(self, e):
        self.cfg["x"], self.cfg["y"] = self.root.winfo_x(), self.root.winfo_y()
        self.save()

    # ---------- แสดงผล ----------
    def render(self):
        tk = self.tk
        sec = self.tracker.section()
        n = self.tracker.index + 1
        self.title_lbl.configure(text="%s · %s" % (sec["act"], sec["th"]))
        lvl_txt = "เลเวลแนะนำ %s" % sec["lvl"] if sec["lvl"] != "เมือง" else "เมือง"
        sub = "%s  |  %s  |  ขั้น %d/%d" % (sec["name"], lvl_txt, n, len(self.route))
        if self.tracker.side_trip and self.tracker.current_area:
            here = self.area_names.get(self.tracker.current_area, self.tracker.current_area)
            sub += "\nตอนนี้แวะอยู่: %s (ไกด์ยังไม่เลื่อน)" % here
        self.sub_lbl.configure(text=sub)
        dirs = list(sec.get("dirs") or [])
        udirs = self.cfg.setdefault("user_dirs", {})
        for k, (kind, text) in enumerate(sec["steps"]):
            d = udirs.get(step_key(self.route, self.tracker.index, k))
            if d:
                dirs.append([d, text[:38] + ("…" if len(text) > 38 else "")])
        self.draw_compass(dirs)

        for child in self.steps_frame.winfo_children():
            child.destroy()
        wrap = int(self.cfg["width"]) - 46
        for k, (kind, text) in enumerate(sec["steps"]):
            if kind == "o" and not self.cfg.get("show_optional", True):
                continue
            if kind == "t" and not self.cfg.get("show_tips", True):
                continue
            key = step_key(self.route, self.tracker.index, k)
            done = key in self.done
            color = {"m": COL["fg"], "p": COL["gold"], "o": COL["dim"], "t": COL["tip"]}[kind]
            if done:
                color = "#5b606b"
            label = text
            if kind == "o":
                label = "(เสริม) " + text
            elif kind == "p":
                label = "รางวัลถาวร: " + text
            row = tk.Frame(self.steps_frame, bg=COL["bg"])
            row.pack(fill="x", pady=1)
            box = "✔" if done else ("" if kind == "t" else "☐")
            mark = tk.Label(row, text=box or MARK["t"], width=2, bg=COL["bg"],
                            fg=COL["ok"] if done else color, font=self.font(0, True), anchor="n")
            mark.pack(side="left", anchor="n")
            f = self.font(0, kind == "p")
            if done:
                f = f + ("overstrike",)
            lbl = tk.Label(row, text=label, bg=COL["bg"], fg=color, font=f, anchor="w",
                           justify="left", wraplength=wrap)
            lbl.pack(side="left", fill="x", expand=True)
            if key in self.cfg.get("user_dirs", {}):
                lbl.configure(text=label + "  🧭")
            for w in (row, mark, lbl):
                # คลิกขวา = ตั้งทิศเข็มทิศของเป้าหมายนี้เอง
                w.bind("<Button-3>", lambda e, key=key: self.pick_dir(e, key))
            if kind != "t":
                for w in (row, mark, lbl):
                    w.configure(cursor="hand2")
                    w.bind("<Button-1>", lambda e, key=key: self.toggle_step(key))

        nxt = self.tracker.next_main_section()
        self.next_lbl.configure(text=("➜ ต่อไป: %s (%s)" % (nxt["th"], nxt["name"])) if nxt else "🎉 จบแคมเปญแล้ว!")

        got, total = reward_totals(self.route, self.done)
        self.totals_lbl.configure(text="📖 แต้มสกิล %d/%d   👻 Spirit %d/%d   🛡 ต้านธาตุ +%d/%d%%" % (
            got["sp"], total["sp"], got["spirit"], total["spirit"], got["res"], total["res"]))

        info = ["ตัวละคร: %s" % self.cfg.get("profile", "ตัวหลัก")]
        if self.area_level:
            info.append("เลเวลมอนโซนนี้ %d" % self.area_level)
        if self.player_level:
            info.append("เลเวลตัวละคร %d" % self.player_level)
        info.append(self.status)
        self.status_lbl.configure(text="  ·  ".join(i for i in info if i))
        self.root.update_idletasks()

    def _index_of(self, pos, fallback=0):
        keys = section_keys(self.route)
        if pos in keys:
            return keys.index(pos)
        return max(0, min(int(fallback or 0), len(self.route) - 1))

    # ---------- อัปเดตไกด์ ----------
    def check_guide_update(self):
        import threading

        def work():
            new = fetch_newer_guide(self.guide.get("revision", 0))
            if new:
                self.root.after(0, lambda: self.apply_guide(new))
            news = fetch_newer_guide(self.news.get("revision", 0), url=NEWS_URL, key="items")
            if news:
                self.root.after(0, lambda: self.apply_news(news))
        threading.Thread(target=work, daemon=True).start()

    def apply_news(self, news):
        try:
            with open(os.path.join(app_dir(), "news_th.json"), "w", encoding="utf-8") as f:
                json.dump(news, f, ensure_ascii=False, indent=1)
        except OSError:
            pass
        self.news = news
        self.status = "📰 มีข่าว/สรุปแพตช์ใหม่ กดปุ่ม 📰 เพื่ออ่าน"
        self.render()

    def open_news(self):
        tk = self.tk
        if self.news_win is not None:
            self.news_win.destroy()
            self.news_win = None
            return
        win = tk.Toplevel(self.root)
        win.title("สรุปแพตช์ / ข่าว PoE2")
        win.attributes("-topmost", True)
        win.configure(bg=COL["bg"])
        win.geometry("+%d+%d" % (self.root.winfo_x() + int(self.cfg["width"]) + 8, self.root.winfo_y()))
        win.protocol("WM_DELETE_WINDOW", self.open_news)
        self.news_win = win
        canvas = tk.Canvas(win, bg=COL["bg"], highlightthickness=0, width=460, height=560)
        sb = tk.Scrollbar(win, command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=COL["bg"])
        canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        tag_col = {"ยืนยันแล้ว": COL["ok"], "ยังไม่ยืนยัน": COL["warn"]}
        tk.Label(inner, text="📰 สรุปแพตช์และข่าว (อัปเดต %s)" % self.news.get("updated", "?"), bg=COL["bg"],
                 fg=COL["gold"], font=self.font(1, True), anchor="w").pack(fill="x", padx=8, pady=(8, 2))
        for item in self.news.get("items", []):
            head = tk.Frame(inner, bg=COL["head"])
            head.pack(fill="x", padx=6, pady=(10, 2))
            tk.Label(head, text=item.get("title", ""), bg=COL["head"], fg=COL["fg"], font=self.font(0, True),
                     anchor="w", justify="left", wraplength=360).pack(side="left", padx=6, pady=3)
            if item.get("tag"):
                tk.Label(head, text=item["tag"], bg=COL["head"], fg=tag_col.get(item["tag"], COL["tip"]),
                         font=self.font(-2, True)).pack(side="right", padx=6)
            for pt in item.get("points", []):
                tk.Label(inner, text="• " + pt, bg=COL["bg"], fg=COL["fg"], font=self.font(-1), anchor="w",
                         justify="left", wraplength=430).pack(fill="x", padx=14, pady=1)
            if item.get("source"):
                tk.Label(inner, text="ที่มา: " + item["source"], bg=COL["bg"], fg=COL["dim"], font=self.font(-3),
                         anchor="w", justify="left", wraplength=430).pack(fill="x", padx=14)

    def apply_guide(self, new):
        pos = section_keys(self.route)[self.tracker.index]
        try:
            with open(os.path.join(app_dir(), "guide_th.json"), "w", encoding="utf-8") as f:
                json.dump(new, f, ensure_ascii=False, indent=1)
        except OSError:
            pass
        self.guide, self.route = new, new["route"]
        self.tracker.route = self.route
        self.tracker.index = self._index_of(pos, self.tracker.index)
        self.status = "✓ อัปเดตไกด์เป็นเวอร์ชันเกม %s แล้ว" % new.get("game_version", "?")
        self.save()
        self.render()
        if self.rewards_win is not None:
            self.fill_rewards()

    def pick_dir(self, event, key):
        """หน้าต่างเล็กให้เลือกทิศของเป้าหมาย (จำไว้ในเครื่อง ใช้ได้ทุกตัวละคร)"""
        tk = self.tk
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=COL["head"], padx=4, pady=4)
        win.geometry("+%d+%d" % (event.x_root - 60, event.y_root - 20))
        tk.Label(win, text="ตั้งทิศเป้าหมายนี้ (ดูจากแผนที่ Tab)", bg=COL["head"], fg=COL["gold"],
                 font=self.font(-2, True)).grid(row=0, column=0, columnspan=3, pady=(0, 4))

        def choose(d):
            dirs = self.cfg.setdefault("user_dirs", {})
            if d:
                dirs[key] = d
            else:
                dirs.pop(key, None)
            win.destroy()
            self.save()
            self.render()
        grid = (("NW", "↖"), ("N", "↑"), ("NE", "↗"), ("W", "←"), (None, "✕"), ("E", "→"),
                ("SW", "↙"), ("S", "↓"), ("SE", "↘"))
        for n, (d, arrow) in enumerate(grid):
            b = self._btn(win, arrow, lambda d=d: choose(d))
            b.configure(width=3, font=self.font(2, True))
            b.grid(row=1 + n // 3, column=n % 3, padx=1, pady=1)
        self._btn(win, "ยกเลิก", win.destroy).grid(row=4, column=0, columnspan=3, pady=(4, 0), sticky="ew")
        win.bind("<FocusOut>", lambda e: win.destroy())
        win.focus_force()

    def draw_compass(self, dirs):
        import math
        c = self.compass
        c.delete("all")
        if not dirs:
            self.compass_row.pack_forget()
            return
        self.compass_row.pack(fill="x", padx=4, pady=(2, 4), before=self.steps_frame)
        cx = cy = 42
        r = 34
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#3a4050", width=2)
        for t, x, y in (("N", cx, cy - r - 1), ("S", cx, cy + r + 1), ("E", cx + r + 2, cy), ("W", cx - r - 2, cy)):
            c.create_text(x, y, text=t, fill=COL["dim"], font=(self.family, 7, "bold"))
        palette = [COL["gold"], COL["tip"], COL["ok"], "#e39bff", COL["warn"]]
        lines = []
        for n, (d, label) in enumerate(dirs[:5]):
            color = palette[n % 5]
            ang = math.radians(DIR_ANGLE.get(d, 90))
            ex, ey = cx + (r - 6) * math.cos(ang), cy - (r - 6) * math.sin(ang)
            c.create_line(cx, cy, ex, ey, fill=color, width=3, dash=(4, 3), arrow="last", arrowshape=(9, 10, 4))
            lines.append((color, "ทิศ%s: %s" % (DIR_TH.get(d, d), label)))
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=COL["fg"], outline="")
        for child in self.compass_txt.winfo_children():
            child.destroy()
        wrap = int(self.cfg["width"]) - 110
        self.tk.Label(self.compass_txt, text="ทิศโดยประมาณ (เทียบแผนที่ Tab ในเกม)", bg=COL["bg"], fg=COL["dim"],
                      font=self.font(-3), anchor="w").pack(fill="x")
        for color, text in lines:
            self.tk.Label(self.compass_txt, text="➜ " + text, bg=COL["bg"], fg=color, font=self.font(-1, True),
                          anchor="w", justify="left", wraplength=wrap).pack(fill="x")

    def toggle_step(self, key):
        if key in self.done:
            self.done.discard(key)
        else:
            self.done.add(key)
        self.save()
        self.render()
        if self.rewards_win is not None:
            self.fill_rewards()

    def step(self, delta):
        self.tracker.go(delta)
        self.save()
        self.render()

    def toggle_collapse(self):
        self.cfg["collapsed"] = not self.cfg.get("collapsed")
        if self.cfg["collapsed"]:
            self.body.pack_forget()
        else:
            self.body.pack(fill="x")
        self.save()

    # ---------- log ----------
    def set_log(self, path, initial=False):
        self.tailer = None
        if not path or not os.path.isfile(path):
            self.status = "⚠ หาไฟล์ Client.txt ไม่เจอ กด ⚙ เพื่อเลือกไฟล์ (เลื่อนไกด์เองด้วย ◀ ▶ ได้)"
            return
        self.cfg["log_path"] = path
        self.tailer = LogTailer(path)
        try:
            events = self.tailer.last_events()
        except OSError as e:
            self.status = "⚠ เปิด log ไม่ได้: %s" % e
            self.tailer = None
            return
        last_area = None
        last_char = None
        for ev in events:
            if ev[0] == "area":
                last_area = ev
            elif ev[0] == "level":
                self.player_level = ev[2]
                last_char = ev[1]
        if last_char:
            self.auto_profile(last_char)
        # ตอนเปิดโปรแกรมครั้งแรก (ยังไม่เคยมีความคืบหน้า) ให้กระโดดไปโซนล่าสุดในเกม
        if last_area:
            self.area_level = last_area[2]
            self.tracker.enter(last_area[1])
        self.status = "✓ กำลังอ่าน log อัตโนมัติ"
        self.save()

    def poll(self):
        changed = False
        if self.tailer is not None:
            try:
                for ev in self.tailer.poll():
                    if ev[0] == "area":
                        self.area_level = ev[2]
                        old = self.tracker.index
                        self.tracker.enter(ev[1])
                        new = self.tracker.index
                        # เดินหน้าตามปกติ: ติ๊กเควสหลักของช่วงก่อนหน้าให้อัตโนมัติ
                        if self.cfg.get("auto_tick", True) and 0 < new - old <= RouteTracker.WINDOW + 1:
                            for key in auto_main_steps(self.route, old, new):
                                self.done.add(key)
                        changed = True
                    elif ev[0] == "reward":
                        if self.cfg.get("auto_tick", True):
                            key = match_reward(self.route, self.tracker.index,
                                               self.tracker.current_area or "", ev[1], self.done)
                            if key:
                                self.done.add(key)
                                self.status = "✔ ได้รางวัลถาวรแล้ว ติ๊กให้อัตโนมัติ: " + ev[2][:60]
                                if self.rewards_win is not None:
                                    self.fill_rewards()
                        changed = True
                    elif ev[0] == "level":
                        self.player_level = ev[2]
                        self.auto_profile(ev[1])
                        changed = True
                if self.status.startswith("⚠"):
                    self.status = "✓ กำลังอ่าน log อัตโนมัติ"
                    changed = True
            except OSError:
                if not self.status.startswith("⚠"):
                    self.status = "⚠ อ่าน log ไม่ได้ชั่วคราว (เกมกำลังเขียนไฟล์?)"
                    changed = True
        if changed:
            self.save()
            self.render()
        self.root.after(self.POLL_MS, self.poll)

    # ---------- หน้าต่างรางวัลถาวร ----------
    def open_rewards(self):
        tk = self.tk
        if self.rewards_win is not None:
            self.rewards_win.destroy()
            self.rewards_win = None
            return
        win = tk.Toplevel(self.root)
        win.title("รางวัลถาวรทั้งหมด")
        win.attributes("-topmost", True)
        win.configure(bg=COL["bg"])
        win.geometry("+%d+%d" % (self.root.winfo_x() + int(self.cfg["width"]) + 8, self.root.winfo_y()))
        win.protocol("WM_DELETE_WINDOW", self.open_rewards)
        self.rewards_win = win
        canvas = tk.Canvas(win, bg=COL["bg"], highlightthickness=0, width=440, height=560)
        sb = tk.Scrollbar(win, command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.rewards_inner = tk.Frame(canvas, bg=COL["bg"])
        canvas.create_window((0, 0), window=self.rewards_inner, anchor="nw")
        self.rewards_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        self.fill_rewards()

    def fill_rewards(self):
        tk = self.tk
        if self.rewards_win is None:
            return
        for c in self.rewards_inner.winfo_children():
            c.destroy()
        total = got = 0
        last_act = None
        for i, sec in enumerate(self.route):
            for k, (kind, text) in enumerate(sec["steps"]):
                if kind != "p":
                    continue
                if sec["act"] != last_act:
                    last_act = sec["act"]
                    tk.Label(self.rewards_inner, text=last_act, bg=COL["bg"], fg=COL["gold"],
                             font=self.font(1, True), anchor="w").pack(fill="x", padx=8, pady=(8, 2))
                key = step_key(self.route, i, k)
                done = key in self.done
                total += 1
                got += done
                lbl = tk.Label(self.rewards_inner, text=("✔ " if done else "☐ ") + "%s — %s" % (sec["name"], text),
                               bg=COL["bg"], fg=COL["ok"] if done else COL["fg"], font=self.font(-1),
                               anchor="w", justify="left", wraplength=410, cursor="hand2")
                lbl.pack(fill="x", padx=12, pady=1)
                lbl.bind("<Button-1>", lambda e, key=key: self.toggle_step(key))
        tk.Label(self.rewards_inner, text="เก็บแล้ว %d / %d (คลิกเพื่อติ๊ก)" % (got, total), bg=COL["bg"],
                 fg=COL["tip"], font=self.font(0, True)).pack(fill="x", padx=8, pady=8)

    # ---------- ตั้งค่า ----------
    def open_settings(self):
        tk = self.tk
        from tkinter import filedialog
        win = tk.Toplevel(self.root)
        win.title("ตั้งค่า")
        win.attributes("-topmost", True)
        win.configure(bg=COL["bg"], padx=12, pady=10)

        def row(text):
            tk.Label(win, text=text, bg=COL["bg"], fg=COL["fg"], font=self.font(-1, True),
                     anchor="w").pack(fill="x", pady=(8, 2))

        row("ตัวละคร (แยกความคืบหน้าแต่ละตัว)")
        pbar = tk.Frame(win, bg=COL["bg"])
        pbar.pack(fill="x")
        names = sorted(set(self.cfg.get("profiles", {})) | {self.cfg.get("profile", "ตัวหลัก")})
        prof_var = tk.StringVar(value=self.cfg.get("profile", "ตัวหลัก"))
        om = tk.OptionMenu(pbar, prof_var, *names, command=lambda v: self.switch_profile(v))
        om.configure(bg=COL["btn"], fg=COL["fg"], highlightthickness=0, font=self.font(-1))
        om.pack(side="left")
        new_var = tk.StringVar()
        tk.Entry(pbar, textvariable=new_var, width=14, font=self.font(-1)).pack(side="left", padx=4)

        def add_profile():
            if new_var.get().strip():
                self.switch_profile(new_var.get())
                win.destroy()
                self.open_settings()
        self._btn(pbar, "+ เพิ่มตัวละคร", add_profile).pack(side="left")

        row("ไฟล์ log ของเกม (Client.txt)")
        path_var = tk.StringVar(value=self.cfg.get("log_path", ""))
        tk.Entry(win, textvariable=path_var, width=60, font=self.font(-2)).pack(fill="x")

        def browse():
            p = filedialog.askopenfilename(parent=win, title="เลือก Client.txt",
                                           filetypes=[("Client.txt", "Client.txt"), ("Text", "*.txt")])
            if p:
                path_var.set(p)

        def auto():
            p = find_client_log()
            path_var.set(p or "")
            if not p:
                hint.configure(text="หาเองไม่เจอ: กด 'เลือกไฟล์' แล้วไปที่โฟลเดอร์เกม > logs > Client.txt")

        bar = tk.Frame(win, bg=COL["bg"])
        bar.pack(fill="x", pady=4)
        self._btn(bar, "เลือกไฟล์…", browse).pack(side="left", padx=2)
        self._btn(bar, "หาอัตโนมัติ", auto).pack(side="left", padx=2)
        hint = tk.Label(win, text="Steam: ...\\steamapps\\common\\Path of Exile 2\\logs\\Client.txt",
                        bg=COL["bg"], fg=COL["dim"], font=self.font(-3), anchor="w", justify="left")
        hint.pack(fill="x")

        row("ความทึบของหน้าต่าง")
        alpha = tk.Scale(win, from_=0.4, to=1.0, resolution=0.05, orient="horizontal", bg=COL["bg"],
                         fg=COL["fg"], highlightthickness=0,
                         command=lambda v: self.root.attributes("-alpha", float(v)))
        alpha.set(self.cfg["alpha"])
        alpha.pack(fill="x")

        row("ขนาดตัวอักษร")
        size = tk.Scale(win, from_=9, to=18, orient="horizontal", bg=COL["bg"], fg=COL["fg"],
                        highlightthickness=0)
        size.set(self.cfg["font_size"])
        size.pack(fill="x")

        opt_var = tk.BooleanVar(value=self.cfg.get("show_optional", True))
        tip_var = tk.BooleanVar(value=self.cfg.get("show_tips", True))
        for text, var in (("แสดงเควสเสริม (ไม่บังคับ)", opt_var), ("แสดงคำแนะนำ 💡", tip_var)):
            tk.Checkbutton(win, text=text, variable=var, bg=COL["bg"], fg=COL["fg"], selectcolor=COL["btn"],
                           activebackground=COL["bg"], activeforeground=COL["fg"], font=self.font(-1),
                           anchor="w").pack(fill="x")

        row("ข้ามไป Act")
        acts = []
        for i, s in enumerate(self.route):
            if not acts or acts[-1][0] != s["act"]:
                acts.append((s["act"], i))
        actbar = tk.Frame(win, bg=COL["bg"])
        actbar.pack(fill="x")

        def jump(i):
            self.tracker.index = i
            self.save()
            self.render()
        for name, i in acts:
            self._btn(actbar, name.replace("Interlude", "Int."), lambda i=i: jump(i)).pack(side="left", padx=1)

        def reset():
            self.done.clear()
            self.tracker.index = 0
            self.save()
            self.render()
            if self.rewards_win is not None:
                self.fill_rewards()

        def apply():
            self.cfg["alpha"] = float(alpha.get())
            self.cfg["show_optional"] = bool(opt_var.get())
            self.cfg["show_tips"] = bool(tip_var.get())
            if int(size.get()) != int(self.cfg["font_size"]):
                self.cfg["font_size"] = int(size.get())
                self.save()
                hint.configure(text="ขนาดตัวอักษรจะเปลี่ยนเมื่อเปิดโปรแกรมใหม่")
            p = path_var.get().strip().strip('"')
            if p != self.cfg.get("log_path"):
                self.set_log(p)
            self.save()
            self.render()
            win.destroy()

        foot = tk.Frame(win, bg=COL["bg"])
        foot.pack(fill="x", pady=(12, 0))
        self._btn(foot, "บันทึก", apply).pack(side="right", padx=2)
        self._btn(foot, "เริ่มตัวละครใหม่ (ล้างความคืบหน้า)", reset).pack(side="left", padx=2)
        tk.Label(win, text="%s v%s · ไกด์อิงเกมเวอร์ชัน %s" % (APP_NAME, APP_VERSION,
                 self.guide.get("game_version", "?")), bg=COL["bg"], fg=COL["dim"],
                 font=self.font(-3)).pack(fill="x", pady=(10, 0))

    # ---------- อื่นๆ ----------
    def save(self):
        self.cfg["pos"] = section_keys(self.route)[self.tracker.index]
        self.cfg["index"] = self.tracker.index
        self.cfg["done"] = sorted(self.done)
        self.cfg.setdefault("profiles", {})[self.cfg.get("profile", "ตัวหลัก")] = {
            "index": self.tracker.index, "pos": self.cfg["pos"], "done": sorted(self.done)}
        save_config(self.cfg)

    def auto_profile(self, name):
        """สลับโปรไฟล์ตามชื่อตัวละครที่เล่นอยู่ (จับจากข้อความเลเวลอัปใน log)"""
        if not self.cfg.get("auto_profile", True) or not name or name == self.cfg.get("profile"):
            return
        profiles = self.cfg.setdefault("profiles", {})
        cur = self.cfg.get("profile", "ตัวหลัก")
        if cur == "ตัวหลัก" and name not in profiles:
            # ความคืบหน้าที่ทำไว้ก่อนรู้ชื่อ ย้ายไปเป็นของตัวละครนี้
            profiles.pop(cur, None)
            self.cfg["profile"] = name
            self.save()
        else:
            self.switch_profile(name)
        self.status = "👤 สลับเป็นตัวละคร %s อัตโนมัติ" % name

    def switch_profile(self, name):
        """แยกความคืบหน้าของแต่ละตัวละคร"""
        name = name.strip()
        if not name:
            return
        self.save()
        self.cfg["profile"] = name
        data = self.cfg.setdefault("profiles", {}).get(name, {"index": 0, "done": []})
        self.tracker.index = self._index_of(data.get("pos"), data.get("index", 0))
        self.done = set(data.get("done", []))
        self.save()
        self.render()
        if self.rewards_win is not None:
            self.fill_rewards()

    def quit(self):
        self.save()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    try:
        guide = load_guide()
    except (OSError, ValueError) as e:
        print("โหลดไฟล์ไกด์ไม่ได้ (guide_th.json):", e)
        input("กด Enter เพื่อปิด")
        return 1
    demo = None
    if len(sys.argv) > 2 and sys.argv[1] == "--log":
        demo = sys.argv[2]
    OverlayApp(guide, load_config(), demo_log=demo).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())

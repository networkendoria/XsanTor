#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
XsanTor — Minecraft 1.21.5 (Java) icin FPS / PvP texture pack ureticisi.

Kullanim:
    python3 build_pack.py

Cikti:
    XsanTor/            -> resource pack klasoru (dogrudan resourcepacks icine kopyalanabilir)
    XsanTor.zip         -> ayni klasorun zip hali
    preview_*.png       -> gelistirme onizlemeleri (pakete dahil degil)

Harici kutuphane gerekmez. Sadece Python 3 standart kutuphanesi kullanilir.
"""
import json
import math
import os
import struct
import zipfile
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(ROOT, "XsanTor")
TEX = os.path.join(PACK, "assets", "minecraft", "textures")
TARGET_FORMAT = 55  # Minecraft Java 1.21.5

FILES = []  # (relative_path, bytes) -> zip icin


# ----------------------------------------------------------------------------
# Temel goruntu / PNG yardimcilari
# ----------------------------------------------------------------------------
def C(h, a=255):
    """#rrggbb + alpha -> (r, g, b, a)"""
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


class Img:
    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w = w
        self.h = h
        self.p = [[fill for _ in range(w)] for _ in range(h)]

    def put(self, x, y, c):
        x = int(x)
        y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.p[y][x]
        return (0, 0, 0, 0)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.put(x, y, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1, y, c)

    def png(self):
        rows = []
        for row in self.p:
            rows.append(b"\x00" + b"".join(bytes(px) for px in row))
        raw = b"".join(rows)

        def chunk(tag, data):
            return (
                struct.pack(">I", len(data))
                + tag
                + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            )

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b"")
        )


def save(path, img):
    rel = os.path.relpath(path, PACK).replace(os.sep, "/")
    data = img.png()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    FILES.append((rel, data))


def tex(*parts):
    return os.path.join(TEX, *parts)


def save_text(rel_from_pack, text):
    path = os.path.join(PACK, rel_from_pack)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.encode("utf-8")
    with open(path, "wb") as f:
        f.write(data)
    FILES.append((rel_from_pack.replace(os.sep, "/"), data))


def hash01(x, y, seed=0):
    n = (x * 73856093) ^ (y * 19349663) ^ (seed * 83492791)
    n = (n ^ (n >> 13)) * 1274126177
    n &= 0xFFFFFFFF
    n ^= n >> 16
    return n / 0xFFFFFFFF


def shade(c, k):
    """Rengi k carpani ile koyulastir/aydinlat (k>1 aydinlatir)."""
    r, g, b, a = c
    return (
        max(0, min(255, int(r * k))),
        max(0, min(255, int(g * k))),
        max(0, min(255, int(b * k))),
        a,
    )


# ----------------------------------------------------------------------------
# Esya malzemeleri
# ----------------------------------------------------------------------------
MATS = {
    "wooden": dict(light=C("bb9866"), base=C("9c7a4a"), dark=C("6e5330"), outline=C("33240f")),
    "stone": dict(light=C("b3b3b3"), base=C("8c8c8c"), dark=C("626262"), outline=C("2f2f2f")),
    "iron": dict(light=C("f4f6f8"), base=C("cfd5db"), dark=C("949ca4"), outline=C("3f464d")),
    "golden": dict(light=C("fff29a"), base=C("f4cf3a"), dark=C("c1931c"), outline=C("5e4308")),
    "diamond": dict(light=C("b6f8f3"), base=C("4fd8d4"), dark=C("2a9a99"), outline=C("0d3f40")),
    "netherite": dict(light=C("726a72"), base=C("4b444b"), dark=C("2d282d"), outline=C("100d10")),
}
HND = C("87663f")
HND_L = C("a98657")
HND_D = C("5a4226")
STRING = C("dfe6ea")
STRING_D = C("8b959c")


def compose(cells, outline, w=16, h=16):
    """Hucre sozlugu -> 1px koyu dis cizgili sprite."""
    img = Img(w, h)
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in cells and 0 <= nx < w and 0 <= ny < h:
                img.put(nx, ny, outline)
    for (x, y), c in cells.items():
        img.put(x, y, c)
    return img


def item_sword(p):
    cells = {}
    # Kisaltilmis bicak: (5,10) eklem noktasindan (11,4)'e kadar 6 adim
    blade = [(6, 9), (7, 8), (8, 7), (9, 6), (10, 5), (11, 4)]
    for i, (x, y) in enumerate(blade):
        cells[(x, y)] = p["light"]
        cells[(x + 1, y)] = p["base"] if i < len(blade) - 1 else p["light"]
    # alt-sag kenarda hafif golge
    for (x, y) in [(8, 8), (9, 7), (10, 6)]:
        cells[(x + 1, y)] = p["dark"]
    # balcak (kabza ile bicagi ayiran ters egik cubuk)
    cells.update({
        (3, 8): p["dark"],
        (4, 9): p["base"],
        (5, 10): p["light"],
        (6, 11): p["base"],
        (7, 12): p["dark"],
        (6, 10): p["base"],
    })
    # kabza
    cells.update({
        (5, 11): HND, (4, 11): HND_L,
        (4, 12): HND, (3, 12): HND_L,
    })
    # kabza puani
    cells[(3, 13)] = p["dark"]
    cells[(2, 13)] = p["dark"]
    return compose(cells, p["outline"])


def item_pickaxe(p):
    cells = {}
    handle = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8)]
    for i, (x, y) in enumerate(handle):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(8, 7)] = HND
    # kavisli bas: ters egik yonde hilal
    head = [(6, 4), (7, 5), (8, 6), (9, 7), (10, 8), (11, 9)]
    for i, (x, y) in enumerate(head):
        if i in (0, 1):
            col = p["dark"]
        elif i in (len(head) - 2, len(head) - 1):
            col = p["base"]
        else:
            col = p["light"]
        cells[(x, y)] = col
        cells[(x + 1, y)] = p["base"] if i not in (0, len(head) - 1) else p["dark"]
    return compose(cells, p["outline"])


def item_axe(p):
    cells = {}
    handle = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8)]
    for i, (x, y) in enumerate(handle):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(8, 7)] = HND
    cells[(9, 6)] = HND_L
    # balta agzi (kucuk kama)
    head = {
        (7, 3): p["light"], (8, 3): p["base"],
        (5, 4): p["light"], (6, 4): p["base"], (7, 4): p["base"], (8, 4): p["dark"],
        (4, 5): p["light"], (5, 5): p["base"], (6, 5): p["base"], (7, 5): p["dark"], (8, 5): p["dark"],
        (5, 6): p["base"], (6, 6): p["base"], (7, 6): p["dark"], (8, 6): p["base"],
        (6, 7): p["dark"], (7, 7): p["base"], (8, 7): p["base"],
    }
    for k, v in head.items():
        cells[k] = v
    return compose(cells, p["outline"])


def item_shovel(p):
    cells = {}
    handle = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8)]
    for i, (x, y) in enumerate(handle):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(8, 7)] = HND
    # kurek ucu (kisa, yuvarlak)
    head = {
        (9, 4): p["light"], (10, 4): p["light"], (11, 4): p["base"],
        (8, 5): p["light"], (9, 5): p["light"], (10, 5): p["base"], (11, 5): p["base"], (12, 5): p["base"],
        (8, 6): p["light"], (9, 6): p["base"], (10, 6): p["base"], (11, 6): p["base"], (12, 6): p["dark"],
        (9, 7): p["base"], (10, 7): p["base"], (11, 7): p["dark"], (12, 7): p["dark"],
        (10, 8): p["base"], (11, 8): p["dark"],
    }
    for k, v in head.items():
        cells[k] = v
    return compose(cells, p["outline"])


def item_hoe(p):
    cells = {}
    handle = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8)]
    for i, (x, y) in enumerate(handle):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(8, 7)] = HND
    # capa agzi: kisa L bicagi
    head = {
        (8, 5): p["light"], (9, 5): p["base"], (10, 5): p["base"], (11, 5): p["dark"],
        (11, 6): p["base"], (11, 7): p["dark"],
        (9, 6): p["base"], (10, 6): p["base"],
        (8, 4): p["light"], (9, 4): p["light"], (10, 4): p["base"],
    }
    for k, v in head.items():
        cells[k] = v
    return compose(cells, p["outline"])


def item_bow():
    p = dict(light=HND_L, base=HND, dark=HND_D, outline=C("2c1e10"))
    cells = {}
    for y in range(3, 14):
        x = 7 + int(round(4 * math.sin(math.pi * (y - 3) / 10.0)))
        cells[(x, y)] = p["light"] if y % 2 == 0 else p["base"]
        if 4 <= y <= 12:
            cells[(x + 1, y)] = p["dark"] if y % 2 == 0 else p["base"]
    # kiris
    for y in range(3, 14):
        cells[(6, y)] = STRING if y % 3 else STRING_D
    # yay uclari
    cells[(7, 3)] = p["dark"]
    cells[(7, 13)] = p["dark"]
    return compose(cells, p["outline"])


def item_crossbow():
    p = dict(light=HND_L, base=HND, dark=HND_D, outline=C("2c1e10"))
    cells = {}
    stock = [(3, 12), (4, 11), (5, 10), (6, 9), (7, 8), (8, 7)]
    for i, (x, y) in enumerate(stock):
        cells[(x, y)] = p["light"] if i % 2 == 0 else p["base"]
    # yay kollari (govdeye dik cubuk)
    for i, (x, y) in enumerate([(5, 5), (6, 6), (7, 7), (8, 8), (9, 9), (10, 10)]):
        col = HND_L if i in (1, 2, 3, 4) else HND_D
        cells[(x, y)] = col
    # kiris
    cells[(8, 5)] = STRING
    cells[(9, 6)] = STRING
    cells[(10, 7)] = STRING_D
    return compose(cells, p["outline"])


def item_fishing_rod():
    cells = {}
    rod = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8), (9, 7), (10, 6)]
    for i, (x, y) in enumerate(rod):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(10, 5)] = HND_L
    cells[(11, 5)] = HND
    # misina (kisa)
    for y in range(6, 12):
        cells[(11, y)] = STRING if y % 2 else STRING_D
    # igne
    cells[(12, 11)] = STRING
    cells[(12, 12)] = STRING_D
    return compose(cells, C("2c1e10"))


def item_trident():
    p = dict(light=C("b8f4f0"), base=C("54cfd4"), dark=C("2a8d96"), outline=C("0d3038"))
    cells = {}
    shaft = [(4, 13), (5, 12), (6, 11), (7, 10), (8, 9)]
    for i, (x, y) in enumerate(shaft):
        cells[(x, y)] = C("2f6f75") if i % 2 else C("3f8a91")
    # catal govdesi (ters egik cubuk)
    for i, (x, y) in enumerate([(6, 6), (7, 7), (8, 8), (9, 9), (10, 10)]):
        cells[(x, y)] = p["base"] if i % 2 == 0 else p["dark"]
    cells[(8, 8)] = p["light"]
    # uc disler (egik yonde)
    for (sx, sy, ln) in [(6, 6, 3), (8, 8, 4), (10, 10, 3)]:
        for i in range(1, ln + 1):
            x, y = sx + i, sy - i
            cells[(x, y)] = p["light"] if i < ln else p["base"]
    return compose(cells, p["outline"])


def item_mace():
    p = dict(light=C("9aa0a8"), base=C("5d636b"), dark=C("34383e"), outline=C("0d0f12"))
    cells = {}
    handle = [(3, 13), (4, 12), (5, 11), (6, 10), (7, 9), (8, 8)]
    for i, (x, y) in enumerate(handle):
        cells[(x, y)] = HND_L if i % 3 == 1 else HND
    cells[(8, 7)] = HND
    # agir kafa (kucultulmus, 5x5 yuvarlatilmis blok)
    head = [
        ".LLBB.",
        "LLBBBD",
        "LBBBDD",
        "BBBBDD",
        "BBDDDD",
        ".DDDD.",
    ]
    key = {"L": p["light"], "B": p["base"], "D": p["dark"]}
    for j, row in enumerate(head):
        for i, ch in enumerate(row):
            if ch in key:
                cells[(8 + i, 3 + j)] = key[ch]
    cells[(7, 5)] = p["dark"]
    cells[(7, 6)] = p["base"]
    # kucuk dikenler (topuz gorunumu)
    for (x, y), c in (((10, 2), p["light"]), ((11, 2), p["base"]),
                      ((9, 9), p["base"]), ((10, 9), p["dark"]),
                      ((7, 4), p["light"]), ((14, 6), p["dark"]),
                      ((14, 7), p["dark"])):
        cells[(x, y)] = c
    return compose(cells, p["outline"])


# ----------------------------------------------------------------------------
# Bloklar (sade / duz renkler)
# ----------------------------------------------------------------------------
def flat_block(base, seed, light=1.07, dark=0.93, density=18, base_y=0, base_h=16):
    img = Img(16, 16)
    for y in range(16):
        for x in range(16):
            if not (base_y <= y < base_y + base_h):
                continue
            r = hash01(x, y, seed)
            if r * 100 < density * 0.55:
                col = shade(base, light)
            elif r * 100 < density:
                col = shade(base, dark)
            else:
                col = base
            img.put(x, y, col)
    return img


def build_blocks():
    def blk(name, img):
        save(tex("block", name + ".png"), img)

    blk("stone", flat_block(C("8a8d92"), 1))
    blk("dirt", flat_block(C("8a6544"), 2, density=22))
    blk("sand", flat_block(C("e4d7a7"), 3, density=14))
    blk("gravel", flat_block(C("93908c"), 4, density=28))
    blk("deepslate", flat_block(C("4b4d52"), 5, density=18))
    blk("bedrock", flat_block(C("56565c"), 6, density=34))
    blk("netherrack", flat_block(C("6e3535"), 7, density=26))
    blk("end_stone", flat_block(C("dbd8a3"), 8, density=16))
    blk("obsidian", flat_block(C("241f38"), 9, density=20, light=1.25, dark=0.8))
    blk("iron_block", flat_block(C("d8dbe0"), 10, density=10))

    # cobblestone: duz tas deseni
    img = Img(16, 16)
    base = C("7c7f85")
    for y in range(16):
        for x in range(16):
            cell_x = x // 4
            off = 2 if ((y // 4) % 2) else 0
            mortar = (y % 4 == 0) or ((x + off) % 4 == 0)
            r = hash01(x, y, 11)
            if mortar:
                img.put(x, y, shade(base, 0.68))
            elif r < 0.18:
                img.put(x, y, shade(base, 1.10))
            elif r < 0.36:
                img.put(x, y, shade(base, 0.90))
            else:
                v = 0.95 + 0.07 * hash01(cell_x, y // 4, 12)
                img.put(x, y, shade(base, v))
    blk("cobblestone", img)

    # grass_block_top: ferah yesil
    blk("grass_block_top", flat_block(C("6cc24a"), 13, density=20, light=1.09, dark=0.93))

    # grass_block_side: ust yesil, alt toprak (dalgarali sinir)
    img = flat_block(C("8a6544"), 14, density=22)
    g = C("6cc24a")
    for x in range(16):
        h = 3 + (1 if (x * 7 + 3) % 5 < 2 else 0)
        for y in range(0, 4 + (1 if (x * 3) % 4 == 0 else 0)):
            if y <= h:
                r = hash01(x, y, 15)
                img.put(x, y, shade(g, 1.08 if r < 0.2 else (0.94 if r > 0.8 else 1.0)))
            elif y == h + 1 and (x % 3 == 0):
                img.put(x, y, shade(g, 0.9))
    blk("grass_block_side", img)

    # oak_planks
    img = flat_block(C("bc9058"), 16, density=16, light=1.05, dark=0.94)
    seam = shade(C("bc9058"), 0.68)
    for x in range(16):
        img.put(x, 0, seam)
        img.put(x, 8, seam)
    for y in range(1, 8):
        img.put(8, y, seam)
    for y in range(9, 16):
        img.put(0, y, seam)
    blk("oak_planks", img)

    # oak_log
    img = flat_block(C("7b5a3b"), 17, density=24, light=1.10, dark=0.88)
    blk("oak_log", img)
    # oak_log_top: basit halkalar
    img = Img(16, 16)
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5), abs(y - 7.5))
            k = 1.0 - 0.09 * (int(d) % 3) + (0.04 if hash01(x, y, 18) < 0.3 else 0)
            col = shade(C("b08a5a"), k)
            if d > 6.5:
                col = shade(C("6b4c30"), 0.95)
            img.put(x, y, col)
    blk("oak_log_top", img)

    # glass: tamamen seffaf, sadece ince parlak cerceve
    img = Img(16, 16)
    edge = C("dff4f7", 200)
    for i in range(16):
        img.put(i, 0, edge)
        img.put(i, 15, edge)
        img.put(0, i, edge)
        img.put(15, i, edge)
    # kucuk parlama cizgisi
    for i in range(3, 6):
        img.put(i, 11 - i, C("ffffff", 130))
    blk("glass", img)


# ----------------------------------------------------------------------------
# Kaplamalar (overlay) ve efektler
# ----------------------------------------------------------------------------
def build_overlays():
    def overlay(name, w=256, h=256, c=(0, 0, 0, 0)):
        save(tex("misc", name + ".png"), Img(w, h, c))

    # Ekrani karartan / kirleten kaplamalari kaldir
    overlay("vignette")
    overlay("pumpkinblur")
    overlay("nausea")
    overlay("powder_snow_outline")
    overlay("spyglass_scope", 16, 16)
    overlay("forcefield", 16, 16)

    # Su alti tonu: cok hafif mavi
    img = Img(16, 16)
    for y in range(16):
        for x in range(16):
            r = hash01(x, y, 21)
            img.put(x, y, C("2a648c", 34 if r > 0.35 else 48))
    save(tex("misc", "underwater.png"), img)

    # Buyu parlamasi: ince, sabit ve dusuk alfa (goz yormayan)
    for name in ("enchanted_glint_item", "enchanted_glint_armor"):
        save(tex("misc", name + ".png"), Img(64, 64, (255, 255, 255, 24)))

    # Dusuk ates: 16x512 animasyon, sadece alt 3 satirda alev
    for fi, name in enumerate(("fire_0", "fire_1")):
        img = Img(16, 512)
        for f in range(32):
            oy = f * 16
            phase = f + fi * 7
            for x in range(16):
                e = int(2 * math.sin((x + phase * 1.7) * 0.9) + phase * 0.35)
                top = 15 - (3 if (x + phase) % 5 in (1, 2) else 2)
                top += 0 if (x + phase) % 3 else -1
                top = max(12, min(15, top + (e % 2)))
                for y in range(top, 16):
                    if y == top:
                        col = C("ff7a1a", 220)
                    elif y == top + 1:
                        col = C("ff9d2e", 235)
                    else:
                        col = C("ffd75e" if (x + phase) % 4 else "ffb23a", 240)
                    img.put(x, oy + y, col)
        save(tex("block", name + ".png"), img)


def build_particles():
    def tiny(name, col, cells):
        img = Img(16, 16)
        for (x, y) in cells:
            img.put(x, y, col)
        save(tex("particle", name), img)

    # Duman: neredeyse gorunmez kucuk noktalar
    for i in range(8):
        tiny("generic_%d.png" % i, (200, 205, 210, 60), [(8 + (i % 2), 8), (9 + (i % 2), 8), (8, 9)])
    for i in range(12):
        tiny("big_smoke_%d.png" % i, (190, 195, 200, 42), [(8, 8), (9, 8), (8, 9), (9, 9)])
    # Patlama: kucuk, sicak renkli 3x3
    for i in range(16):
        tiny("explosion_%d.png" % i, (255, 190, 90, 80 if i < 8 else 40),
             [(8, 8), (9, 8), (8, 9), (9, 9)])
    # Su sicramasi: 2 piksel
    for i in range(4):
        tiny("splash_%d.png" % i, (150, 210, 255, 90), [(8, 8), (9, 8)])
    # Kilic savurma izi: silik
    for i in range(8):
        tiny("sweep_%d.png" % i, (255, 255, 255, 55), [(8, 8), (9, 8), (10, 8)])
    # Kritik vurus: minik parlak nokta (geri bildirim kalsin)
    tiny("critical_hit.png", (235, 255, 255, 210), [(8, 8), (9, 8), (8, 9), (9, 9), (7, 7), (10, 10)])
    tiny("damage.png", (255, 90, 100, 150), [(8, 8), (9, 8)])
    tiny("flame.png", (255, 160, 60, 140), [(8, 8), (8, 9)])


# ----------------------------------------------------------------------------
# GUI / HUD (1.21.5 sprite yapisi)
# ----------------------------------------------------------------------------
def build_hud():
    hud = lambda n: tex("gui", "sprites", "hud", n)

    # Nisan isareti: ince, acik ve koyu cerceveli arti
    img = Img(15, 15)
    line = C("e6fffb", 235)
    edge = C("000000", 110)
    # cizgi + golge
    for i in range(4, 11):
        img.put(i, 7, edge)
        img.put(7, i, edge)
        img.put(i, 8, edge)
        img.put(8, i, edge)
    for i in range(4, 11):
        img.put(i, 7, line)
        img.put(7, i, line)
    save(hud("crosshair.png"), img)

    # Saldiri gostergesini kaldir (temiz ekran)
    for n in (
        "crosshair_attack_indicator_background.png",
        "crosshair_attack_indicator_full.png",
        "crosshair_attack_indicator_progress.png",
        "hotbar_attack_indicator_background.png",
        "hotbar_attack_indicator_progress.png",
    ):
        save(hud(n), Img(16, 16))

    # Hotbar: govde yok, sadece ince alt cizgi + hafif slot ayiraclari
    img = Img(182, 22)
    for y, a in ((18, 20), (19, 42), (20, 66), (21, 92)):
        for x in range(2, 180):
            img.put(x, y, (12, 18, 26, a))
    for x in range(4, 179):
        img.put(x, 21, C("7fe9e2", 150))
    for k in range(10):
        sx = 1 + k * 20
        for y in range(18, 21):
            img.put(sx, y, (12, 18, 26, 110))
    save(hud("hotbar.png"), img)

    # Secili slot: ince turkuaz cerceve
    img = Img(24, 23)
    outer = (0, 0, 0, 160)
    teal = C("7ff3ec", 235)
    teal_d = C("3fb9b3", 235)
    for y in range(1, 22):
        for x in range(1, 23):
            on = x in (1, 22) or y in (1, 21)
            corner = (x in (1, 22)) and (y in (1, 21))
            if corner:
                continue
            if on:
                img.put(x, y, teal if (y <= 2 or x <= 2) else teal_d)
    # dis koyu cerceve
    for (x, y) in [(2, 0), (21, 0), (2, 22), (21, 22)]:
        img.put(x, y, outer)
    for y in range(2, 21):
        img.put(0, y, outer)
        img.put(23, y, outer)
    for x in range(2, 22):
        img.put(x, 0, outer)
        img.put(x, 22, outer)
    save(hud("hotbar_selection.png"), img)

    # Ikincil el / yan slot: sadece silik alt cizgi
    for n in ("hotbar_offhand_left.png", "hotbar_offhand_right.png"):
        img = Img(29, 24)
        for x in range(3, 26):
            img.put(x, 21, (12, 18, 26, 110))
            img.put(x, 22, (127, 233, 226, 90))
        for y in range(19, 21):
            img.put(3, y, (12, 18, 26, 90))
            img.put(25, y, (12, 18, 26, 90))
        save(hud(n), img)

    # Tecrube bari: ince cizgi
    img = Img(182, 5)
    for x in range(1, 181):
        img.put(x, 2, (10, 16, 22, 90))
    save(hud("experience_bar_background.png"), img)
    img = Img(182, 5)
    for x in range(1, 181):
        img.put(x, 2, C("63e0d8", 225))
        img.put(x, 1, C("9bf5ef", 120))
    save(hud("experience_bar_progress.png"), img)

    # Kalp, zirh, aclik ikonlari: duz ve sade
    heart_rows = [
        ".##...##.",
        "#XX#.#XX#",
        "#XXXXXXX#",
        "#XXXXXXX#",
        ".#XXXXX#.",
        "..#XXX#..",
        "...#X#...",
        "....#....",
        ".........",
    ]
    armor_rows = [
        ".##...##.",
        "#XX###XX#",
        "#XXXXXXX#",
        "#XXXXXXX#",
        ".#XXXXX#.",
        ".#XXXXX#.",
        "..#XXX#..",
        "..#XXX#..",
        "...#.#...",
    ]
    food_rows = [
        "..####...",
        ".#XXXX#..",
        "#XXXXXX#.",
        "#XXXXXX#.",
        ".#XXXX#..",
        "..#XX##..",
        "...#X##..",
        "...##X#..",
        "....##...",
    ]

    def icon(rows, fill, edge, mode="full", light=None):
        """mode: full | half | empty"""
        img = Img(9, 9)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "#":
                    img.put(x, y, edge)
                elif ch == "X":
                    if mode == "empty":
                        continue
                    if mode == "half" and x >= 5:
                        continue
                    img.put(x, y, fill)
        if mode == "full" and light is not None:
            for (x, y) in [(2, 2), (2, 3), (3, 2)]:
                if rows[y][x] == "X":
                    img.put(x, y, light)
        if mode == "half" and light is not None:
            for (x, y) in [(2, 2)]:
                if rows[y][x] == "X":
                    img.put(x, y, light)
        return img

    hearts = {
        "": (C("ff5b6e"), C("5a1620")),
        "poisoned_": (C("8fd65a"), C("234a12")),
        "withered_": (C("5a5a64"), C("16161c")),
        "frozen_": (C("8bdcff"), C("1c3f5a")),
        "absorbing_": (C("f4cf4a"), C("5a4210")),
        "hardcore_": (C("ff4a5e"), C("2a0a0e")),
    }
    light = C("ffc2c8", 235)
    hd = lambda n: tex("gui", "sprites", "hud", "heart", n)
    for pre, (fill, edge) in hearts.items():
        for state in ("full", "half"):
            save(hd(pre + state + ".png"), icon(heart_rows, fill, edge, state, light))
        for state in ("full", "half"):
            save(hd(pre + state + "_blinking.png"), icon(heart_rows, shade(fill, 1.25), edge, state, light))
    save(hd("container.png"), icon(heart_rows, C("ff5b6e"), (10, 10, 14, 150), "empty"))
    save(hd("container_blinking.png"), icon(heart_rows, C("ff5b6e"), (10, 10, 14, 150), "empty"))
    save(hd("container_hardcore.png"), icon(heart_rows, C("ff4a5e"), (10, 10, 14, 150), "empty"))
    save(hd("container_hardcore_blinking.png"), icon(heart_rows, C("ff4a5e"), (10, 10, 14, 150), "empty"))
    save(hd("vehicle_container.png"), icon(heart_rows, C("ff5b6e"), (10, 10, 14, 150), "empty"))
    save(hd("vehicle_full.png"), icon(heart_rows, C("ff5b6e"), C("5a1620"), "full", light))
    save(hd("vehicle_half.png"), icon(heart_rows, C("ff5b6e"), C("5a1620"), "half", light))

    # zirh
    au = lambda n: tex("gui", "sprites", "hud", n)
    fill, edge = C("e6ecf2"), C("4a5560")
    save(au("armor_full.png"), icon(armor_rows, fill, edge, "full"))
    save(au("armor_half.png"), icon(armor_rows, fill, edge, "half"))
    save(au("armor_empty.png"), icon(armor_rows, fill, (10, 10, 14, 120), "empty"))

    # yemek
    fill, edge = C("e08a4c"), C("4d2a12")
    for n in ("food_full.png", "food_full_hunger.png"):
        save(au(n), icon(food_rows, fill, edge, "full"))
    for n in ("food_half.png", "food_half_hunger.png"):
        save(au(n), icon(food_rows, fill, edge, "half"))
    for n in ("food_empty.png", "food_empty_hunger.png"):
        save(au(n), icon(food_rows, fill, (10, 10, 14, 120), "empty"))


# ----------------------------------------------------------------------------
# Paket ikonu + pack.mcmeta
# ----------------------------------------------------------------------------
def build_pack_icon():
    img = Img(64, 64, C("0d1620"))
    # koyu zemin uzerine ince turkuaz X
    for y in range(64):
        for x in range(64):
            if y < 32:
                img.put(x, y, shade(C("0d1620"), 1.0 + 0.12 * hash01(x, y, 31)))
    th = 5
    for i in range(12, 52):
        for t in range(-th, th + 1):
            img.put(i + t, i, C("63e3da"))
            img.put(i + t, 63 - i, C("3fb9b3"))
    # parlak cekirdek
    for i in range(16, 48):
        for t in range(-1, 2):
            img.put(i + t, i, C("d9fffb"))
            img.put(i + t, 63 - i, C("9ff2ec"))
    # cerceve
    for i in range(64):
        for w in (0, 1):
            img.put(i, w, C("7ff3ec"))
            img.put(i, 63 - w, C("2f8d8a"))
            img.put(w, i, C("7ff3ec"))
            img.put(63 - w, i, C("2f8d8a"))
    data = img.png()
    with open(os.path.join(PACK, "pack.png"), "wb") as f:
        f.write(data)
    FILES.append(("pack.png", data))


def build_meta_and_readme():
    meta = {
        "pack": {
            "pack_format": TARGET_FORMAT,
            "supported_formats": [TARGET_FORMAT, TARGET_FORMAT],
            "description": "§bXsanTor §8| §fFPS PvP Pack §7- 1.21.5",
        }
    }
    save_text("pack.mcmeta", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    readme = """# XsanTor

Minecraft Java **1.21.5** icin FPS ve PvP odakli sade texture pack.

## Ozellikler

- **Kisa esyalar:** Kilic, balta, kazma, kurek, capa (tum malzemeler) ve yay, arbalet, olta, mizrak, topuz gripleri daha kucuk cizildi. Darbe alani degismez, sadece ekranda daha az yer kaplar.
- **Temiz ekran:** Vinyet, kabak bulanikligi, mide bulantisi, kar bulanikligi, dürbün cercevesi ve saldiri gostergesi kaldirildi.
- **Azaltilmis efektler:** Dusuk ates, minik parcaciklar (duman, patlama, su sicramasi, kilic izi), sabit ve cok hafif buyu parlamasi, hafif su alti tonu.
- **Sade HUD:** Seffaf ince hotbar, turkuaz secim cercevesi, sade kalp/zirh/aclik ikonlari, ince XP cubugu.
- **Sade bloklar:** Tas, cobblestone, toprak, cimen, kum, cakil, derin tas, oak, glass ve diger temel bloklar duz ve ferah renklerde.
- **FPS:** Buyuk kaplama dosyalari (256x256) seffaf/kucuk dosyalarla degistirildi, parcaciklar kucultuldu, ates animasyonu azaltildi.

## Kurulum

1. `XsanTor.zip` dosyasini indir (veya `XsanTor/` klasorunu kopyala).
2. Minecraft'i ac: **Secenekler -> Kaynak Paketleri -> Paket Klasorunu Ac**.
3. Zip'i (veya `XsanTor` klasorunu) bu klasore at.
4. Paketi sec ve etkinlestir.

## Gelistirme

Tum dosyalar `build_pack.py` tarafindan uretilir. Harici kutuphane gerekmez:

```bash
python3 build_pack.py
```

Bu komut `XsanTor/` klasorunu, `XsanTor.zip` dosyasini ve `preview_*.png` onizleme gorsellerini yeniden uretir.

## Yapi

- `assets/minecraft/textures/item/` - kisa esya gripleri
- `assets/minecraft/textures/block/` - sade bloklar ve dusuk ates
- `assets/minecraft/textures/gui/sprites/hud/` - hotbar, nisan isareti, kalpler, XP bari
- `assets/minecraft/textures/misc/` - kaldirilan/hafifletilen kaplamalar ve parlama
- `assets/minecraft/textures/particle/` - kucultulmus parcaciklar
"""
    save_text("README.md", readme)


# ----------------------------------------------------------------------------
# Onizleme sayfalari (sadece gelistirme icin, pakete girmez)
# ----------------------------------------------------------------------------
def make_preview():
    def scaled(img, s):
        out = Img(img.w * s, img.h * s)
        for y in range(img.h):
            for x in range(img.w):
                c = img.get(x, y)
                for dy in range(s):
                    for dx in range(s):
                        out.put(x * s + dx, y * s + dy, c)
        return out

    def sheet(name, imgs, cols, s, pad=8, bg=(38, 42, 48, 255), checker=True):
        rows = (len(imgs) + cols - 1) // cols
        cell = 16 * s
        W = cols * (cell + pad) + pad
        H = rows * (cell + pad) + pad
        canvas = Img(W, H, bg)
        if checker:
            for y in range(H):
                for x in range(W):
                    if ((x // 8) + (y // 8)) % 2 == 0:
                        canvas.put(x, y, (46, 50, 57, 255))
        for i, im in enumerate(imgs):
            big = scaled(im, s)
            ox = pad + (i % cols) * (cell + pad)
            oy = pad + (i // cols) * (cell + pad)
            for y in range(big.h):
                for x in range(big.w):
                    c = big.get(x, y)
                    if c[3] > 0:
                        canvas.put(ox + x, oy + y, c)
        with open(os.path.join(ROOT, name), "wb") as f:
            f.write(canvas.png())

    def rd(*parts):
        return read_png(tex(*parts))

    items = []
    for m in MATS:
        p = MATS[m]
        items += [item_sword(p), item_pickaxe(p), item_axe(p), item_shovel(p), item_hoe(p)]
    items += [item_bow(), item_crossbow(), item_fishing_rod(), item_trident(), item_mace()]
    sheet("preview_items.png", items, 5, 5)

    gui = []
    hudnames = ("crosshair.png", "hotbar.png", "hotbar_selection.png", "hotbar_offhand_left.png",
                "experience_bar_background.png", "experience_bar_progress.png",
                "armor_full.png", "armor_half.png", "armor_empty.png",
                "food_full.png", "food_half.png", "food_empty.png")
    for n in hudnames:
        gui.append(rd("gui", "sprites", "hud", n))
    for pre in ("", "poisoned_", "withered_", "frozen_", "absorbing_", "hardcore_"):
        gui.append(rd("gui", "sprites", "hud", "heart", pre + "full.png"))
        gui.append(rd("gui", "sprites", "hud", "heart", pre + "half.png"))
    gui.append(rd("gui", "sprites", "hud", "heart", "container.png"))
    sheet("preview_icons.png", gui, 8, 6)

    W = 8 + 182 * 2 + 16 + 24 * 4 + 16 + 15 * 4 + 8
    canvas = Img(W, 22 * 2 + 30, (38, 42, 48, 255))
    offs = [("hotbar.png", 8, 8, 2), ("hotbar_selection.png", 8 + 182 * 2 + 16, 8, 4),
            ("crosshair.png", 8 + 182 * 2 + 16 + 24 * 4 + 16, 8, 4)]
    for n, ox, oy, s in offs:
        im = rd("gui", "sprites", "hud", n)
        for y in range(im.h):
            for x in range(im.w):
                c = im.get(x, y)
                if c[3] > 0:
                    for dy in range(s):
                        for dx in range(s):
                            canvas.put(ox + x * s + dx, oy + y * s + dy, c)
    im = rd("gui", "sprites", "hud", "experience_bar_progress.png")
    for y in range(im.h):
        for x in range(im.w):
            c = im.get(x, y)
            if c[3] > 0:
                for dy in range(2):
                    for dx in range(2):
                        canvas.put(8 + x * 2 + dx, 22 * 2 + 10 + y * 2 + dy, c)
    with open(os.path.join(ROOT, "preview_hud.png"), "wb") as f:
        f.write(canvas.png())

    blocks = [rd("block", n + ".png") for n in (
        "stone", "cobblestone", "dirt", "grass_block_top", "grass_block_side", "sand", "gravel",
        "deepslate", "oak_planks", "oak_log", "oak_log_top", "bedrock", "netherrack",
        "end_stone", "obsidian", "iron_block", "glass", "fire_0")]
    sheet("preview_blocks.png", blocks, 6, 4)
    sheet("preview_fire.png", [rd("block", "fire_0.png")], 1, 2, checker=False, bg=(30, 34, 40, 255))


def read_png(path):
    """Basit PNG okuyucu (sadece kendi urettigimiz RGBA, filtre 0 dosyalar)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    w = h = 0
    idat = b""
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h = struct.unpack(">II", chunk[:8])
        elif tag == b"IDAT":
            idat += chunk
    raw = zlib.decompress(idat)
    img = Img(w, h)
    stride = 1 + w * 4
    for y in range(h):
        row = raw[y * stride + 1:(y + 1) * stride]
        for x in range(w):
            px = row[x * 4:x * 4 + 4]
            img.put(x, y, (px[0], px[1], px[2], px[3]))
    return img


# ----------------------------------------------------------------------------
# Ana akis
# ----------------------------------------------------------------------------
def build():
    # eski uretilmis dosyalari temizle
    if os.path.isdir(PACK):
        for base, dirs, files in os.walk(PACK, topdown=False):
            for f in files:
                os.remove(os.path.join(base, f))
            for d in dirs:
                os.rmdir(os.path.join(base, d))
    os.makedirs(PACK, exist_ok=True)
    FILES.clear()

    build_meta_and_readme()
    build_pack_icon()
    build_blocks()
    build_overlays()
    build_particles()
    build_hud()

    # esyalar
    for m, p in MATS.items():
        save(tex("item", m + "_sword.png"), item_sword(p))
        save(tex("item", m + "_pickaxe.png"), item_pickaxe(p))
        save(tex("item", m + "_axe.png"), item_axe(p))
        save(tex("item", "%s_shovel.png" % m), item_shovel(p))
        save(tex("item", "%s_hoe.png" % m), item_hoe(p))
    save(tex("item", "bow.png"), item_bow())
    save(tex("item", "crossbow.png"), item_crossbow())
    save(tex("item", "fishing_rod.png"), item_fishing_rod())
    save(tex("item", "trident.png"), item_trident())
    save(tex("item", "mace.png"), item_mace())

    # zip (deterministik)
    zpath = os.path.join(ROOT, "XsanTor.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel, data in sorted(FILES):
            zi = zipfile.ZipInfo("XsanTor/" + rel, date_time=(2025, 3, 25, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)

    make_preview()
    print("Uretilen dosya sayisi:", len(FILES))
    print("Zip:", zpath, os.path.getsize(zpath), "bayt")
    print("Klasor:", PACK)


if __name__ == "__main__":
    build()

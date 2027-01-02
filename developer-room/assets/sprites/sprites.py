"""Hand-crafted 16-bit pixel-art sprites for The Developer's Room."""

from __future__ import annotations

# ---------------------------------------------------------------------------
# CALICO / GINGER SLEEPING CAT (sits on quilted bed blanket)
# Palette keys:
#   O = dark espresso outline (#2b1a18)
#   G = ginger main (#de8543)
#   g = ginger shade (#b55d2c)
#   H = ginger highlight (#f2ae6b)
#   C = warm cream (#f7e4c8)
#   c = cream shade (#dcc09d)
#   P = pink ear/nose (#db868b)
#   E = closed eye / dark detail (#3d231f)
#   W = bright eye glint (#fff7ea)
# ---------------------------------------------------------------------------

CAT_PALETTE = {
    "O": "#2b1a18",
    "G": "#de8543",
    "g": "#b55d2c",
    "H": "#f2ae6b",
    "C": "#f7e4c8",
    "c": "#dcc09d",
    "P": "#db868b",
    "E": "#3d231f",
    "W": "#fff7ea",
}

# Sleeping cat body (static lower base + face, 22x12)
CAT_SLEEP_BASE = (
    "......................",
    "......................",
    ".....OO..OO...........",
    "....OHOOOHOOOOOOO.....",
    "...OHPOHGPGGHHGGGO....",
    "...OGGGGGGGgGGGHHGO...",
    "..OGCEGCEGCGGGgGGgO...",
    "..OGCCCPCCGGGGgGGgO...",
    "...OCCCCcGGgGGGGgOO...",
    "...OcccggGGGGggccO....",
    "....OOOOOOggggOOO.....",
    "......................",
)

# Breathing upper torso patch (overlays gently shifting y -1px on inhale)
CAT_BREATHE_PATCH = (
    "........OOOOOOO.......",
    ".......OGGHHGGGO......",
    "......OGGGgGGHHGO.....",
    "......OGGggGGGGgO.....",
)

# Ear twitch alternate frame (left ear flicks up slightly)
CAT_EAR_TWITCH = (
    "....OO...OO...........",
    "...OHPO.OHO...........",
)

# Tail resting curled around front/right (frame A)
CAT_TAIL_REST = (
    "...............OO.....",
    "..............OCGO....",
    ".............OGgCO....",
    "............OOOOO.....",
)

# Tail gently swished up (frame B)
CAT_TAIL_UP = (
    ".................OO...",
    "................OGCO..",
    "...............OGgO...",
    "..............OOOO....",
)

# Awake stretching cat pose (replaces sleeping cat briefly every cycle!)
CAT_STRETCH = (
    "......................",
    ".............OO.......",
    "............OGgO......",
    "...........OGGO.......",
    "....OO..OOOGHGO.......",
    "...OHPOOHPGHHGGO......",
    "...OGEOGEOGGGgGGO.....",
    "..OGCCCPCCGGgggGO.....",
    "...OCCCCcOGGO.OGO.....",
    ".OOOcOOO.OGO..OGO.....",
    "OCCCO....OO...OO......",
    ".OOO..................",
)

# Tiny floating pixel Z (for sleeping animation)
Z_SMALL = (
    "###",
    "..#",
    ".#.",
    "###",
)
Z_BIG = (
    "####",
    "..#.",
    ".#..",
    "####",
)

# ---------------------------------------------------------------------------
# RETRO ESPRESSO / COFFEE MACHINE (20x26)
# ---------------------------------------------------------------------------
COFFEE_MACHINE_PALETTE = {
    "O": "#22171b",
    "S": "#c9d4cb",  # sage-cream brushed metal
    "s": "#98a89d",  # shaded metal
    "D": "#566963",  # deep slate-sage panel
    "d": "#374542",  # recess / shadow
    "C": "#f0e6d2",  # warm cream enamel
    "c": "#c9b89c",  # cream shade
    "B": "#754c39",  # walnut wood handle/accents
    "b": "#4c2f22",  # dark wood
    "R": "#eb6759",  # glowing red power LED
    "G": "#7ee0a2",  # ready green LED
    "K": "#1a1418",  # matte black drip grill
    "W": "#fff7e6",  # specular highlight
    "M": "#c98b5b",  # crema / coffee accent
}

COFFEE_MACHINE = (
    "..OOOOOOOOOOOOOOOO..",
    ".OWCCCCCCCCCCCCCCsO.",
    ".OCSSSSSSSSSSSSSSsO.",
    ".OCSOOOOOOOOOOOOSsO.",
    ".OCSOdRddGdddddOSsO.",
    ".OCSOdWdddSSSSdOSsO.",
    ".OCSOddddddddddOSsO.",
    ".OCSSSSSSSSSSSSSSsO.",
    ".ODDDDDDDDDDDDDDDdO.",
    ".ODddddddddddddddDO.",
    ".ODddOOSSSSSSOOddDO.",
    ".ODddOSSWWWWSSOddDO.",
    ".ODddOSssssssSOddDO.",
    ".ODddOOOBBBBBOOOdDO.",
    ".ODddddOBbBBBBbOOdO.",
    ".ODddddOO..OO.ObBO..",
    ".ODddddOO..OO..OO...",
    ".ODddddddddddddddDO.",
    ".ODddddOOOOOOOOddDO.",
    ".ODddddOCCCCCCOddDO.",
    ".ODddddOCWMMMCOddDO.",
    ".ODddddOCCCCCCOddDO.",
    ".ODdKKKOOOOOOOOdKDO.",
    ".OKKKKKKKKKKKKKKKKO.",
    ".OSSSSSSSSSSSSSSSsO.",
    "..OOOOOOOOOOOOOOOO..",
)

# ---------------------------------------------------------------------------
# COFFEE MUG (11x10)
# ---------------------------------------------------------------------------
MUG_PALETTE = {
    "O": "#2b1a18",
    "C": "#f2e7d3",
    "c": "#cfb99b",
    "T": "#b85f4b",  # terracotta rim band
    "t": "#873f32",
    "K": "#4a2a1d",  # rich dark coffee
    "M": "#8a5a3a",  # crema highlight
    "W": "#fff9ed",
}

COFFEE_MUG = (
    ".OOOOOOOO..",
    "OWKKKKKMKO.",
    "OCTTTTTTcOO",
    "OCTtttttcCO",
    "OCWCCCCCc.O",
    "OCWCCcCCcCO",
    "OCWCCCCcCOO",
    "OCCcCCCcO..",
    ".OcccccO...",
    "..OOOOO....",
)

# Steam frames (9x11)
STEAM_FRAME_A = (
    "....W....",
    "...W.....",
    "..w......",
    "...W..w..",
    "....W..W.",
    "...W..W..",
    "..w..w...",
    "...W..W..",
    "....W..w.",
    "...w..w..",
    ".........",
)

STEAM_FRAME_B = (
    "..w......",
    "...W.....",
    "....W.w..",
    "...W..W..",
    "..w..W...",
    "...W..w..",
    "....W..W.",
    "...W..W..",
    "..w..w...",
    "....W....",
    ".........",
)

# ---------------------------------------------------------------------------
# POTTED BONSAI (14x15, sits on windowsill)
# ---------------------------------------------------------------------------
BONSAI_PALETTE = {
    "O": "#261a18",
    "L": "#5b8f5c",
    "l": "#3e6945",
    "H": "#8abf7c",
    "B": "#754c39",
    "b": "#4d2f22",
    "P": "#b55d47",
    "p": "#823f30",
    "C": "#d98268",
}

BONSAI_SPRITE = (
    ".....OOOO.....",
    "...OOHHHLOO...",
    "..OHHHLLHLLO..",
    ".OHLLLLllLLOO.",
    ".OllLLllLLLHO.",
    "..OOOOBBllLLO.",
    ".....OBBBOOO..",
    "......OBBO....",
    ".....OBbBO....",
    "...OOPPPPPOO..",
    "..OPCPPPPPpO..",
    "...OCCCCCCpO..",
    "...OPPPPPppO..",
    "....OppppOO...",
    ".....OOOO.....",
)

# ---------------------------------------------------------------------------
# LUCKY CAT / MANEKI-NEKO MINI (10x12, sits on bookshelf)
# ---------------------------------------------------------------------------
NEKO_PALETTE = {
    "O": "#2b1a18",
    "W": "#f7efe1",
    "w": "#d9cbb5",
    "R": "#c94646",
    "G": "#f5cb6e",
    "P": "#db868b",
}

MANEKI_NEKO = (
    ".OO...OO..",
    "OWPO.OWPO.",
    "OWWWWWWWOO",
    "OWOWOWOWWO",
    "OWWWPWWwWO",
    ".ORRRRRRO.",
    "OWWOGOWwWO",
    "OWWWWWwWO.",
    "OWWWWWwWO.",
    "OwwwwwwO..",
    ".OOOOOO...",
)

# ---------------------------------------------------------------------------
# TRAILING POTHOS PLANT (18x20, sits on top of bookshelf)
# ---------------------------------------------------------------------------
PLANT_PALETTE = {
    "O": "#241918",
    "H": "#93c985",
    "L": "#5b9460",
    "l": "#3b6643",
    "P": "#ba694e",
    "p": "#8a4632",
    "C": "#e09070",
}

POTHOS_POT = (
    "....OOHHO.OHHO....",
    "..OOHLLHOOHLLHO...",
    ".OHLLllLOOLllLHO..",
    ".OllLLHLHOLLHLlO..",
    "..OOLLLLLLLLLOO...",
    "...OCCCCCCCCCO....",
    "...OPPPPPPPppO....",
    "....OPPPPPPpO.....",
    "....OPPPPPppO.....",
    ".....OppppOO......",
    "......OOOO........",
)

POTHOS_VINE = (
    ".OHO..",
    "OHLlO.",
    ".Oll..",
    "..O...",
    ".OHO..",
    "OllHO.",
    ".OO...",
    "..O...",
    ".OHO..",
    ".Oll..",
    "..O...",
)

# ---------------------------------------------------------------------------
# BOOK SPINE MINI ICONS (5x5)
# ---------------------------------------------------------------------------
BOOK_ICONS: dict[str, tuple[str, ...]] = {
    "shield": (
        "#####",
        "#...#",
        "#.#.#",
        ".#.#.",
        "..#..",
    ),
    "prism": (
        "..#..",
        ".#.#.",
        "#...#",
        "#####",
        "..#..",
    ),
    "star": (
        "..#..",
        ".###.",
        "#####",
        ".#.#.",
        "#...#",
    ),
    "note": (
        "..###",
        "..#.#",
        "..#.#",
        "###.#",
        "###..",
    ),
    "book": (
        "##.##",
        "#.#.#",
        "#.#.#",
        "#.#.#",
        "##.##",
    ),
    "headphones": (
        ".###.",
        "#...#",
        "#...#",
        "##.##",
        "##.##",
    ),
}

# Tiny trophy icon (5x5) for Notice Board achievements
TROPHY_ICON = (
    "#####",
    ".###.",
    "..#..",
    ".###.",
    "#####",
)

# Tiny akari floor lantern (12x16)
LANTERN_PALETTE = {
    "O": "#2b1c17",
    "W": "#fff3d1",
    "w": "#f2d6a0",
    "A": "#e0b675",
    "B": "#523326",
    "b": "#331e17",
}

AKARI_LANTERN = (
    "....OOOO....",
    "..OOWWWWOO..",
    ".OWwWWWWwWO.",
    ".OAAAAAAAAO.",
    "OWWWWWWWWWWO",
    "OWwWWWWWWwWO",
    "OAAAAAAAAAAO",
    "OWWWWWWWWWWO",
    ".OWwWWWWwWO.",
    ".OAAAAAAAAO.",
    "..OOWWWWOO..",
    "...OBBBBO...",
    "..ObB..BbO..",
    "..ObO..ObO..",
    "...O....O...",
)

# Cozy pixel slippers (13x5)
SLIPPERS_PALETTE = {
    "O": "#2b1a18",
    "S": "#557a6b",
    "s": "#3c594d",
    "C": "#f2e7d3",
}

SLIPPERS = (
    ".OOOO...OOOO.",
    "OCSSSO.OCSSSO",
    "OCssSO.OCssSO",
    ".OOOO...OOOO.",
)

"""Pikselowe ilustracje znanych miejsc z Lubelszczyzny.

Każdy obrazek to siatka znaków: jeden znak to jeden piksel, a kolor wynika z PALETY
("." oznacza przezroczysty piksel). Obrazki są zamieniane na SVG (jedna ścieżka na kolor),
więc są ostre w każdym powiększeniu i nie wymagają plików graficznych.
"""
from functools import lru_cache

PALETA = {
    "K": "#2b3245",  # kontur
    "k": "#4a5368",  # ciemne wnętrze bramy, cienie
    "W": "#ffffff",
    "w": "#e3e7ef",  # jasny tynk w cieniu
    "g": "#b9c0cf",  # kamień
    "G": "#8b94a8",  # ciemny kamień
    "R": "#c2493a",  # cegła
    "r": "#dc6a55",  # jasna cegła
    "O": "#efbf55",  # ochra (Kozłówka)
    "o": "#f7dc98",  # jasna ochra
    "P": "#f2a99b",  # róż (ratusz w Zamościu)
    "p": "#f8cdc4",
    "C": "#3f8f7e",  # patyna na hełmach
    "c": "#6fbca8",
    "N": "#4a4f63",  # ciemny dach
    "n": "#6c7389",
    "T": "#b5543b",  # dachówka
    "Y": "#f5c431",  # złoto
    "y": "#fbe39a",
    "B": "#6aa5e8",  # okna, woda
    "b": "#a9d0f6",
    "L": "#58b65b",  # zieleń
    "l": "#8fd37f",
    "D": "#2f8040",  # ciemna zieleń
    "Q": "#e9f0f9",  # chmura
    "q": "#d3deee",  # cień chmury
    "S": "#ffd23f",  # słońce
    "s": "#ffe78a",
}

OBRAZKI = {
    # Brama Krakowska w Lublinie: gotycka ceglana wieża z barokowym hełmem i zegarem.
    "brama": [
        ".........Y.........",
        "........YYY........",
        ".........Y.........",
        ".........K.........",
        "........KCK........",
        "........KcK........",
        ".......KCCCK.......",
        ".......KWKWK.......",
        ".......KCCCK.......",
        "......KCCCcCK......",
        ".....KCCCCCcCK.....",
        "....KCCCCCCCcCK....",
        "....KCCCCCCCCCK....",
        "...KKKKKKKKKKKKK...",
        "....KwWWWWWWWwK....",
        "....KwWKWWWKWwK....",
        "....KwWKWWWKWwK....",
        "....KwWWWWWWWwK....",
        "...KKKKKKKKKKKKK...",
        "...KwWWWWWWWWWwK...",
        "...KwWWWKKKWWWwK...",
        "...KwWWKYYYKWWwK...",
        "...KwWWKYKYKWWwK...",
        "...KwWWKYYYKWWwK...",
        "...KwWWWKKKWWWwK...",
        "...KwWWWWWWWWWwK...",
        "..KKKKKKKKKKKKKKK..",
        "..KRrRRRrRRRrRRrK..",
        "..KRRRRRRRRRRRRRK..",
        "..KRRKKRRRRRKKRRK..",
        "..KRRKBRRrRRKBRRK..",
        "..KRRKBRRRRRKBRRK..",
        "..KrRRRRRRRRRRRrK..",
        "..KRRRRRrRRRRRRRK..",
        "..KRRRRKKKKKRRRRK..",
        "..KRRRKKkkkKKRRRK..",
        "..KRrKKkkkkkKKrRK..",
        "..KRRKkkkkkkkKRRK..",
        "..KRRKkkkkkkkKRRK..",
    ],
    # Zamek Lubelski: neogotycka fasada z wieżą bramną i romański donżon.
    "zamek": [
        ".....K.K.K...................................",
        ".....KKKKK...................................",
        ".....KRrRK...................................",
        ".....KRRRK...........K.K.K.K.................",
        ".....KRRRK...........KKKKKKK.................",
        ".....KRKRK...........KwWWWwK.................",
        ".....KRKRK...........KwKWKwK........KK.......",
        ".....KRRRK...........KwKWKwK.......KTTK......",
        ".....KrRRK...........KwWWWwK......KTTTTK.....",
        ".....KRRRK...........KwWWWwK.....KTTTTTTK....",
        ".K.K.KRRRKK.K.K.K.K.KKKKKKKKK.K.KTTTTTTTTK...",
        ".KKKKKKKKKKKKKKKKKKKKwWWWWWwKKKKKKKKKKKKKKK..",
        ".KwWWWWWWWWWWWWWWWWWKwWKKKWwKWWWWWWWWWWWWwK..",
        ".KwWKWWKWWKWWKWWKWWWKwKBBBKwKWWKWWKWWKWWWwK..",
        ".KwWKWWKWWKWWKWWKWWWKwKBBBKwKWWKWWKWWKWWWwK..",
        ".KwWWWWWWWWWWWWWWWWWKwWWWWWwKWWWWWWWWWWWWwK..",
        ".KwWWWWWWWWWWWWWWWWWKwWWWWWwKWWWWWWWWWWWWwK..",
        ".KwWKWWKWWKWWKWWKWWWKwWKKKWwKWWKWWKWWKWWWwK..",
        ".KwWKWWKWWKWWKWWKWWWKwKkkkKwKWWKWWKWWKWWWwK..",
        ".KwWKWWKWWKWWKWWKWWWKwKkkkKwKWWKWWKWWKWWWwK..",
        ".KwWWWWWWWWWWWWWWWWWKwKkkkKwKWWWWWWWWWWWWwK..",
        "KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.",
    ],
    # Ratusz w Zamościu: wysoka wieża zegarowa i wachlarzowe schody.
    "ratusz": [
        "...............Y...............",
        "..............YYY..............",
        "...............Y...............",
        "...............K...............",
        "..............KNK..............",
        ".............KNNNK.............",
        ".............KKKKK.............",
        ".............KpWpK.............",
        ".............KKKKK.............",
        "............KNNNNNK............",
        "...........KNNNNNNNK...........",
        "...........KKKKKKKKK...........",
        "...........KPPPPPPPK...........",
        "...........KPPKKKPPK...........",
        "...........KPKWWWKPK...........",
        "...........KPKWKWKPK...........",
        "...........KPKWWWKPK...........",
        "...........KPPKKKPPK...........",
        "...........KPPPPPPPK...........",
        "...........KPKWPWKPK...........",
        "...........KPKWPWKPK...........",
        "...........KPPPPPPPK...........",
        "..K.K.K.K.KKKKKKKKKKK.K.K.K.K..",
        "..KKKKKKKKKKWWWWWWWKKKKKKKKKK..",
        "..KWWWWWWWWWWWWWWWWWWWWWWWWWK..",
        "..KPPPPPPPPPPPPPPPPPPPPPPPPPK..",
        "..KPKBKPKBKPKBKPKBKPKBKPKBKPK..",
        "..KPKBKPKBKPKBKPKBKPKBKPKBKPK..",
        "..KPPPPPPPPPPPPPPPPPPPPPPPPPK..",
        "..KWWWWWWWWWWWWWWWWWWWWWWWWWK..",
        "..KPPPPPPPPPPPKkKPPPPPPPPPPPK..",
        "..KPKBKPKBKPPKkkkKPPKBKPKBKPK..",
        "..KPKBKPKBKPKgggggKPKBKPKBKPK..",
        "..KPPPPPPPPKgggggggKPPPPPPPPK..",
        "..KPPPPPPPKgggKKKgggKPPPPPPPK..",
        "..KPPPPPPKgggKKkKKgggKPPPPPPK..",
        "..KPPPPPKgggKPKkKPKgggKPPPPPK..",
        "..KPPPPKgggKPPKkKPPKgggKPPPPK..",
        "..KPPPKgggKPPPKkKPPPKgggKPPPK..",
        "KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK",
    ],
    # Pałac w Kozłówce: barokowy pałac z trójkątnym frontonem i mansardowym dachem.
    "kozlowka": [
        "......................Y.......................",
        ".....................KKK......................",
        "....................KoooK.....................",
        "...................KoOOOoK....................",
        "..................KoOKKKOoK...................",
        ".................KoOOKYKOOoK..................",
        "................KoOOOKKKOOOoK.................",
        "......KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK.......",
        ".....KNNNnNNNNNnNNNNNNNNNNNNNNNnNNNNNnNK......",
        "....KNNKWKNNNKWKNNNNNNNNNNNNNKWKNNNKWKNNK.....",
        "...KNNNKKKNNNKKKNNNNNNNNNNNNNKKKNNNKKKNNNK....",
        "..KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK...",
        "..KWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWK...",
        "..KOOOOOOOOOOOOWOOOOOOOOOOOOOWOOOOOOOOOOOOK...",
        "..KOKBKOKBKOKBKWOKBKOKBKOKBKOWKBKOKBKOKBKOK...",
        "..KOKBKOKBKOKBKWOKBKOKBKOKBKOWKBKOKBKOKBKOK...",
        "..KOOOOOOOOOOOOWOOOOOOOOOOOOOWOOOOOOOOOOOOK...",
        "..KWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWK...",
        "..KOOOOOOOOOOOOWOOOOOOOOOOOOOWOOOOOOOOOOOOK...",
        "..KOKBKOKBKOKBKWOKBKOKkKOKBKOWKBKOKBKOKBKOK...",
        "..KOKBKOKBKOKBKWOKBKKkkkKKBKOWKBKOKBKOKBKOK...",
        "..KOKBKOKBKOKBKWOKBKkkkkkKBKOWKBKOKBKOKBKOK...",
        "..KOOOOOOOOOOOOWOOOOkkkkkOOOOWOOOOOOOOOOOOK...",
        "KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK",
    ],
    # Kazimierz Dolny: baszta na wzgórzu nad Wisłą.
    "kazimierz": [
        "...........K.K.K............",
        "...........KKKKK............",
        "...........KggGK............",
        "...........KgkgK............",
        "...........KgkGK............",
        "...........KggGK............",
        "...........KgggK............",
        "...........KgGgK............",
        "...........KggGK.....DD.....",
        "..........KgggggK...DLLD....",
        ".........KKKKKKKKK.DLLlLD...",
        "........KLLLLLLLLLKDLLLLD...",
        ".......KLLlLLLLLLLLKDLLD....",
        "......KLLLLLLLlLLLLLLKKK....",
        ".....KLLLLLLLLLLLLLLLLLLK...",
        "....KLLlLLLLLLLLLLLlLLLLLK..",
        "...KLLLLLLLLLLLLLLLLLLLLLLK.",
        "..KLLLLLLLLlLLLLLLLLLLLlLLLK",
        "KKBBBBBBBBBBBBBBBBBBBBBBBBBB",
        "BBbBBBBBBBbbBBBBBBBBBBbBBBBB",
        "BBBBBbbBBBBBBBBBbbBBBBBBBBbB",
    ],
    # Kościół na wodzie w Zwierzyńcu (Roztocze): barokowy kościółek na wyspie.
    "kosciol": [
        "..............Y.............",
        ".............YYY............",
        "..............Y.............",
        "..............K.............",
        ".............KNK............",
        "............KNNNK...........",
        "............KKKKK...........",
        "............KWWWK...........",
        "............KWKWK...........",
        "...D........KWWWK...........",
        "..DLD......KNNNNNK..........",
        ".DLLLD....KNNNNNNNK.........",
        ".DLlLD...KKKKKKKKKKK........",
        "DLLLLLD..KWWWWWWWWWKNNNNK...",
        "DLLlLLD..KWKWWWWWKWKNNNNNK..",
        ".DDKDD...KWKWWKWWKWKWWWWWK..",
        "...K.....KWWWKkKWWWKWKWKWK..",
        "LLLKLLLLLKWWWKkKWWWKWWWWWKLL",
        "KKKKKKKKKKKKKKKKKKKKKKKKKKKK",
        "BBBBBBBBBBBBBBBBBBBBBBBBBBBB",
        "BbBBBwBBBwwBwBBBwBBwBBBBbBBB",
        "BBBBBBBbBBBBBBBBBBBBBbBBBBBB",
    ],
    # Rozeta (wycinanka) na logo.
    "rozeta": [
        "......R......",
        ".....RrR.....",
        ".D...RrR...D.",
        "..DD..R..DD..",
        "..DLD.R.DLD..",
        ".R...YYY...R.",
        "RrrRRYRYRRrrR",
        ".R...YYY...R.",
        "..DLD.R.DLD..",
        "..DD..R..DD..",
        ".D...RrR...D.",
        ".....RrR.....",
        "......R......",
    ],
    "chmura": [
        "......QQQQ..........",
        "....QQQQQQQQ...QQ...",
        "...QQQQQQQQQQQQQQQ..",
        ".QQQQQQQQQQQQQQQQQQQ",
        "QQqQQQQQQqQQQQQQqQQQ",
        ".qqqqqqqqqqqqqqqqqq.",
    ],
    "slonce": [
        "....SSSS....",
        "..SSssssSS..",
        ".SssssssssS.",
        ".SsssssssSS.",
        "SssssssssSSS",
        "SsssssssSSSS",
        "SssssssSSSSS",
        "SsssssSSSSSS",
        ".SsssSSSSSS.",
        ".SSSSSSSSSS.",
        "..SSSSSSSS..",
        "....SSSS....",
    ],
    "drzewo": [
        "...D...",
        "..DLD..",
        ".DLLLD.",
        ".DLlLD.",
        "DLLLLLD",
        "DLlLLLD",
        ".DDKDD.",
        "...K...",
    ],
    # Małe ikony do komunikatów w grze.
    "gwiazda": [
        "...Y...",
        "...Y...",
        "..YyY..",
        "YYyyyYY",
        "..YyY..",
        "...Y...",
        "...Y...",
    ],
    "spada": [
        "..RRR..",
        "..RRR..",
        "..RRR..",
        "RRRRRRR",
        ".RRRRR.",
        "..RRR..",
        "...R...",
    ],
    "rosnie": [
        "...L...",
        "..LLL..",
        ".LLLLL.",
        "LLLLLLL",
        "..LLL..",
        "..LLL..",
        "..LLL..",
    ],
    "ludzik": [
        "..KKK..",
        "..KKK..",
        "..KKK..",
        ".......",
        ".KKKKK.",
        "KKKKKKK",
        "KKKKKKK",
    ],
    "pytajnik": [
        ".KKKK.",
        "KK..KK",
        "....KK",
        "...KK.",
        "..KK..",
        "......",
        "..KK..",
    ],
}

# Panorama na stronę startową: (nazwa obrazka, x, y) w pikselach; y to górna krawędź.
# Wszystkie budynki stoją na linii gruntu (y = GRUNT), pod nią trawa, a z prawej Wisła i staw.
PANORAMA_SZER, PANORAMA_WYS, GRUNT = 230, 48, 44
OBRAZKI["grunt"] = [
    "K" * 166 + "B" * 64,
    "".join("l" if x % 9 == 4 else "L" for x in range(166)) + "".join("b" if x % 7 == 2 else "B" for x in range(64)),
    "".join("D" if x % 5 == 2 else "L" for x in range(166)) + "".join("b" if x % 11 == 6 else "B" for x in range(64)),
    "".join("L" if x % 6 == 1 else "D" for x in range(166)) + "B" * 64,
]
PANORAMA = [
    ("grunt", 0, GRUNT),
    ("slonce", 186, 3),
    ("chmura", 22, 7),
    ("chmura", 118, 2),
    ("chmura", 203, 14),
    ("kozlowka", 2, GRUNT - 23),
    ("drzewo", 49, GRUNT - 8),
    ("brama", 58, GRUNT - 39),
    ("zamek", 80, GRUNT - 21),
    ("drzewo", 126, GRUNT - 8),
    ("ratusz", 134, GRUNT - 39),
    ("kazimierz", 168, GRUNT - 18),
    ("kosciol", 200, GRUNT - 18),
]

# Nazwy do podpisów i tekstów alternatywnych.
PODPISY = {
    "brama": "Brama Krakowska w Lublinie",
    "zamek": "Zamek Lubelski",
    "ratusz": "Ratusz w Zamościu",
    "kozlowka": "Pałac w Kozłówce",
    "kazimierz": "Baszta w Kazimierzu Dolnym",
    "kosciol": "Kościół na wodzie w Zwierzyńcu",
}


def rozmiar(nazwa):
    wiersze = OBRAZKI[nazwa]
    return max(len(w) for w in wiersze), len(wiersze)


def _sciezki(warstwy):
    """warstwy: lista (nazwa, x, y). Zwraca {znak: ścieżka SVG} z poziomymi odcinkami pikseli."""
    piksele = {}
    for nazwa, ox, oy in warstwy:
        for y, wiersz in enumerate(OBRAZKI[nazwa]):
            for x, znak in enumerate(wiersz):
                if znak != ".":
                    piksele[(ox + x, oy + y)] = znak  # późniejsze warstwy przykrywają wcześniejsze
    odcinki = {}
    for (x, y), znak in sorted(piksele.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        lista = odcinki.setdefault(znak, [])
        if lista and lista[-1][1] == y and lista[-1][0] + lista[-1][2] == x:
            lista[-1][2] += 1
        else:
            lista.append([x, y, 1])
    return {
        znak: "".join(f"M{x} {y}h{n}v1h-{n}z" for x, y, n in lista) for znak, lista in odcinki.items()
    }


def _svg(warstwy, szer, wys, klasa, tytul):
    """Warstwy rysujemy po kolei (późniejsze przykrywają wcześniejsze). Zabytek z PODPISY trafia
    do własnej grupy z atrybutem data-nazwa, po najechaniu na którą ui.js pokazuje etykietkę."""
    czesci = []
    for warstwa in warstwy:
        sciezki = "".join(
            f'<path class="px-{znak}" fill="{PALETA[znak]}" d="{d}"/>' for znak, d in sorted(_sciezki([warstwa]).items())
        )
        podpis = PODPISY.get(warstwa[0])
        czesci.append(f'<g class="zabytek" data-nazwa="{podpis}">{sciezki}</g>' if podpis else sciezki)
    dostepnosc = f'role="img" aria-label="{tytul}"' if tytul else 'aria-hidden="true"'
    klasy = f"px {klasa}".strip()
    return (
        f'<svg class="{klasy}" viewBox="0 0 {szer} {wys}" width="{szer}" height="{wys}" '
        f'shape-rendering="crispEdges" {dostepnosc}>{"".join(czesci)}</svg>'
    )


@lru_cache(maxsize=None)
def obrazek(nazwa, klasa="", tytul=None):
    """Jeden obrazek jako SVG. `tytul=None` bierze podpis z PODPISY, pusty tekst ukrywa obrazek przed czytnikami."""
    szer, wys = rozmiar(nazwa)
    if tytul is None:
        tytul = PODPISY.get(nazwa, "")
    return _svg([(nazwa, 0, 0)], szer, wys, klasa, tytul)


@lru_cache(maxsize=None)
def panorama(klasa=""):
    tytul = "Pikselowa panorama Lubelszczyzny: " + ", ".join(PODPISY[n] for n, *_ in PANORAMA if n in PODPISY)
    return _svg(PANORAMA, PANORAMA_SZER, PANORAMA_WYS, klasa, tytul)

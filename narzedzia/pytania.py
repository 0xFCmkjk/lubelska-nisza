"""Definicje pytań do gry: listy poprawnych odpowiedzi, aliasy i źródła.

Zasada doboru pytań: każde pytanie ma zamkniętą, sprawdzalną listę odpowiedzi (miasta według
GUS, rzeki według Wikipedii, uprawy według udziału w zbiorach GUS itd.). Pytania o kategorie
z tysiącami niszowych odpowiedzi (miejscowość, osoba, kościół) zostały wycofane, bo baza nie
może ich znać w całości, a gracz z poprawną, ale nieznaną odpowiedzią dostawałby zero.

Odpowiedź opisuje funkcja `o()`:
  o("Nazwa w grze", "Tytuł artykułu w Wikipedii", "alias", "alias", x=1.0, dane=None)
* drugi argument to artykuł (albo krotka artykułów), z którego liczymy wyświetlenia; None oznacza
  tytuł równy nazwie, "" oznacza brak artykułu (odpowiedź dostaje najmniejszą wagę),
* `x` to ręczna korekta wagi tam, gdzie wyświetlenia artykułu wprowadzają w błąd (zawsze z komentarzem),
* `dane` to liczba ze źródła statystycznego (udział w zbiorach, w lasach, liczba mieszkańców).

Pola pytania:
* `dawniej`: poprzednia treść pytania, żeby import przemianował je w bazie zamiast tworzyć nowe
  (zgłoszenia graczy zostają przy pytaniu),
* `usun`: odpowiedzi z poprzedniej wersji bazy, które były duplikatami albo błędem,
* `wagi`: "odslony" (wyświetlenia artykułu) albo "mieszane" (średnia geometryczna wyświetleń i `dane`).
"""

ZESTAWY = [
    {
        "nazwa": "Lubelskie na start",
        "opis": "Miasta, powiaty, rzeki, jeziora, parki i dzielnice Lublina. Dobre na rozgrzewkę.",
        "kolejnosc": 1,
    },
    {
        "nazwa": "Historia i kultura",
        "dawniej": "Historia i ludzie",
        "opis": "Zamki i pałace, muzea, uczelnie, sceny, festiwale i lubelskie firmy.",
        "kolejnosc": 2,
    },
    {
        "nazwa": "Region na co dzień",
        "opis": "Smaki, uprawy, sport, przyroda i przejścia graniczne.",
        "kolejnosc": 3,
    },
]


def o(nazwa, wiki=None, *aliasy, x=1.0, dane=None, dawniej=None):
    return {
        "nazwa": nazwa,
        "wiki": nazwa if wiki is None else wiki,
        "aliasy": list(aliasy),
        "x": x,
        "dane": dane,
        "dawniej": dawniej,
    }


# ------------------------------------------------------------------ dane do pytań liczonych z GUS
# Aliasy miast. Nie dajemy skrótów niejednoznacznych w regionie (np. "Janów": Lubelski i Podlaski).
ALIASY_MIAST = {
    "Biała Podlaska": ["Biała"],
    "Kazimierz Dolny": ["Kazimierz"],
    "Radzyń Podlaski": ["Radzyń"],
    "Międzyrzec Podlaski": ["Międzyrzec"],
    "Tomaszów Lubelski": ["Tomaszów"],
    "Lubycza Królewska": ["Lubycza"],
    "Stoczek Łukowski": ["Stoczek"],
    "Józefów": ["Józefów Biłgorajski", "Józefów Roztoczański"],
}
# Powiaty o nazwach wspólnych z powiatami w innych województwach.
WIKI_POWIATOW = {
    "Powiat opolski": "Powiat opolski (województwo lubelskie)",
    "Powiat świdnicki": "Powiat świdnicki (województwo lubelskie)",
    "Powiat tomaszowski": "Powiat tomaszowski (województwo lubelskie)",
}

# Tytuły artykułów, gdy różnią się od nazwy miasta.
WIKI_MIAST = {
    "Izbica": "Izbica (miasto)",
    "Józefów": "Józefów (powiat biłgorajski)",
    "Kamionka": "Kamionka (powiat lubartowski)",
    "Piaski": "Piaski (miasto)",
    "Zwierzyniec": "Zwierzyniec (miasto)",
}
# Janów Podlaski jest miastem od 1 stycznia 2026, a BDL nie ma jeszcze jego liczby ludności.
# Bierzemy liczbę z infoboksu Wikipedii (zaokrągloną, według danych urzędu gminy).
LUDNOSC_SPOZA_BDL = {"Janów Podlaski": 3000}


# ------------------------------------------------------------------ pytania
PYTANIA = []


def pytanie(etykieta, tresc, zestaw, odpowiedzi=None, *, zrodlo, dawniej=None, usun=(), wagi="odslony", gus=None):
    PYTANIA.append({
        "etykieta": etykieta,
        "tresc": tresc,
        "zestawy": [zestaw] if zestaw else [],
        "odpowiedzi": odpowiedzi or [],
        "zrodlo": zrodlo,
        "dawniej": dawniej,
        "usun": list(usun),
        "wagi": wagi,
        "gus": gus,
        "status": "gotowe",
    })


# ================================================================== Lubelskie na start
pytanie(
    "Miasto", "Podaj miasto w województwie lubelskim.", "Lubelskie na start",
    gus="miasta", wagi="mieszane",
    zrodlo="Lista miast: GUS, Bank Danych Lokalnych, jednostki terytorialne na 2026 r. (58 miast). "
           "Wagi: liczba mieszkańców (GUS, 2025) i wyświetlenia artykułów w Wikipedii.",
)
pytanie(
    "Małe miasto", "Podaj miasto w województwie lubelskim, które ma mniej niż 10 000 mieszkańców.",
    "Lubelskie na start", gus="male_miasta", wagi="mieszane",
    zrodlo="Miasta poniżej 10 000 mieszkańców według GUS (Bank Danych Lokalnych, stan na koniec 2025 r.). "
           "Wagi jak w pytaniu o miasto.",
)
pytanie(
    "Powiat", "Podaj powiat w województwie lubelskim.", "Lubelskie na start",
    gus="powiaty", wagi="mieszane",
    zrodlo="20 powiatów i 4 miasta na prawach powiatu według GUS (Bank Danych Lokalnych). "
           "Wagi: liczba mieszkańców (GUS, 2025) i wyświetlenia artykułów w Wikipedii.",
)

RZEKI = [
    'Smuga (dopływ Czarnego Potoku)', 'Bylina (struga)', 'Bzdurka', 'Ciemięga (dopływ Mininy)',
    'Czarny Potok (dopływ Łabuńki)', 'Gorajka', 'Irenka', 'Jacynka',
    'Kryniczanka (dopływ Wieprza)', 'Krzyworzeka (dopływ Ciemięgi)', 'Łabuńka', 'Łętownia (struga)',
    'Łopa (rzeka)', 'Łopuszanka (dopływ Wieprza)', 'Marianka (dopływ Wieprza)', 'Milutka',
    'Minina', 'Mogilnica (dopływ Wieprza)', 'Nędznica', 'Olszanka (dopływ Radomirki)',
    'Parysówka (struga)', 'Pór', 'Rabik', 'Radomirka (struga)',
    'Rejka (dopływ Wieprza)', 'Siennica (dopływ Wieprza)', 'Sławka (dopływ Wieprza)', 'Świerszcz (dopływ Wieprza)',
    'Świnka (dopływ Wieprza w Łęcznej)', 'Werbka', 'Wieprz (rzeka)', 'Wieprzec (dopływ Topornicy)',
    'Wierzbówka (struga)', 'Wojsławka', 'Wolica (dopływ Wieprza)', 'Zalesianka (dopływ Wieprza)',
    'Żółkiewka (rzeka)', 'Bystrzyca (dopływ Wieprza)', 'Ciemięga (dopływ Bystrzycy koło Sobianowic)', 'Ciemięga (dopływ Krężniczanki)',
    'Ciemięga (południowy dopływ Bystrzycy)', 'Czechówka (struga)', 'Czerniejówka', 'Gałęzówka',
    'Kosarzewka', 'Skrzyniczanka', 'Tyśmienica (dopływ Wieprza)', 'Białka (dopływ Tyśmienicy)',
    'Bobrówka (dopływ Tyśmienicy)', 'Bystrzyca (dopływ Tyśmienicy)', 'Czarna (dopływ Tyśmienicy)', 'Konotopa (struga)',
    'Mała Bystrzyca (rzeka)', 'Motwica (dopływ Czarnej)', 'Piwonia (dopływ Tyśmienicy)', 'Samica (dopływ Bystrzycy)',
    'Stanówka', 'Wilkojadka', 'Bukowa (dopływ Bugu)', 'Czyżówka (dopływ Bugu)',
    'Garka', 'Gdolanka', 'Hanka (rzeka)', 'Huczwa',
    'Janówka (dopływ Uherki)', 'Kmiczynka', 'Prutnik', 'Sieniocha',
    'Udal', 'Uherka', 'Włodawka', 'Wożuczynka',
    'Czapelka (dopływ Krzny)', 'Klukówka', 'Krzna Południowa', 'Krzna Północna',
    'Krzywula (dopływ Krzny)', 'Piszczanka (rzeka)', 'Rudka (dopływ Krzny)', 'Zielawa',
    'Grabarka (dopływ Zielawy)', 'Krynica (dopływ Zielawy)', 'Lutnia (dopływ Zielawy)', 'Muława',
    'Żarnica', 'Łukawica (rzeka)', 'Złota (dopływ Sanu koło Kuryłówki i Łazowa)', 'Złota (dopływ Sanu koło Kuryłówki)',
    'Bukowa (dopływ Sanu)', 'Biała (dopływ Bukowej)', 'Borownica (dopływ Białej)', 'Branew (dopływ Bukowej)',
    'Czartosowa', 'Rakowa (struga)', 'Borowina (rzeka)', 'Czarna Łada',
    'Kiełbasówka', 'Lubienia (dopływ Tanwi)', 'Łada (rzeka)', 'Łosiniecki Potok',
    'Niepryszka', 'Osa (dopływ Białej Łady)', 'Próchnica (struga)', 'Sopot (dopływ Tanwi)',
    'Tanew', 'Złota Nitka', 'Wisła', 'Klikawka',
    'Okrzejka (dopływ Wisły)', 'Urzędówka', 'Wilga (rzeka w województwie mazowieckim)', 'Wyżnica (rzeka)',
    'Bystra (dopływ Wisły)', 'Bochotniczanka', 'Potok Witoszyński', 'Chodelka',
    'Chodlik (rzeka)', 'Poniatówka (dopływ Chodelki)', 'Zalesianka (dopływ Chodelki)', 'Kurówka (dopływ Wisły)',
    'Białka (dopływ Kurówki)', 'Struga Kurowska', 'Plewka (rzeka)', 'Czerniawka (dopływ Plewki)',
    'Przyrwa (dopływ Wisłoka)', 'Sanna (dopływ Wisły)', 'Jamielna', 'Bug',
    'Krzna', 'Sołokija', 'Giełczewka', 'Świder (rzeka)',
    'Warężanka', 'Szum (rzeka)', 'Jeleń (dopływ Tanwi)', 'Łazowna',
    'Karasiówka (rzeka)', 'Lepitucha', 'Łazęga', 'Rzeczyca (dopływ Sołokii)',
    'Wolanka (dopływ Lubienii)',
]
# Aliasy rzek (nazwa w grze -> aliasy). Nazwa to tytuł artykułu bez dopisku w nawiasie.
ALIASY_RZEK = {
    "Łada": ["Biała Łada"],
    "Giełczewka": ["Giełczew"],
    "Gorajka": ["Gorajec"],
    "Rudka": ["Rutka"],
    "Pór": ["Por"],
    "Krzna Południowa": ["Krzna Płd"],
    "Krzna Północna": ["Krzna Płn"],
}
pytanie(
    "Rzeka", "Podaj rzekę, która płynie przez województwo lubelskie.", "Lubelskie na start",
    "rzeki",
    zrodlo="Rzeki z kategorii Wikipedii dorzeczy Wisły, Bugu, Wieprza i Sanu, których artykuł podaje "
           "województwo lubelskie. Rzeki o tej samej nazwie są jedną odpowiedzią. Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Jezioro", "Podaj jezioro lub zalew w województwie lubelskim.", "Lubelskie na start", [
        o("Zalew Zemborzycki", "Jezioro Zemborzyckie", "Jezioro Zemborzyckie", "Zemborzyce", "Zalew w Lublinie"),
        o("Jezioro Białe", "Jezioro Białe (województwo lubelskie)", "Białe Włodawskie", "Jezioro Białe Włodawskie", "Okuninka"),
        o("Jezioro Piaseczno", "Piaseczno (jezioro w województwie lubelskim)"),
        o("Jezioro Łukcze", "Łukcze"),
        o("Zbiornik Nielisz", "Zbiornik Nielisz", "Zalew Nielisz", "Nielisz", "Zalew Nieliski"),
        o("Jezioro Czarne", "Jezioro Czarne Sosnowickie", "Czarne Sosnowickie", "Jezioro Czarne Sosnowickie"),
        o("Jezioro Białe Sosnowickie", None, "Białe Sosnowickie"),
        o("Jezioro Uściwierz", "Uściwierz"),
        o("Jezioro Rogóźno", "Rogóźno (jezioro)"),
        o("Jezioro Sumin", ""),
        o("Jezioro Wytyckie"),
        o("Jezioro Moszne"),
        o("Jezioro Firlej", "Firlej (jezioro)", "Zalew Firlej"),
        o("Jezioro Kleszczów", "Kleszczów (jezioro)"),
        o("Jezioro Krasne", "Krasne (jezioro)"),
        o("Jezioro Kunów", "Kunów (jezioro)"),
        o("Jezioro Mytycze"),
        o("Jezioro Uścimowskie", "Uścimowiec", "Uścimowiec"),
        o("Jezioro Dratów", "Dratów (jezioro)"),
        o("Jezioro Zagłębocze"),
        o("Jezioro Bialskie"),
        o("Jezioro Cycowe"),
        o("Jezioro Gumienko", "Gumienko (jezioro)"),
        o("Jezioro Tomaszne"),
        o("Jezioro Zienkowskie"),
        o("Jezioro Bąbelek"),
        o("Jezioro Brudno", "Brudno (jezioro)"),
        o("Jezioro Długie", "Jezioro Długie (Poleski Park Narodowy)"),
        o("Jezioro Glinki", "Glinki (jezioro w województwie lubelskim)"),
        o("Jezioro Karaśne"),
        o("Jezioro Koseniec", "Koseniec"),
        o("Jezioro Lipiec", "Lipiec (jezioro)"),
        o("Jezioro Łukie"),
        o("Jezioro Orchowe", "Rezerwat przyrody Jezioro Orchowe"),
        o("Jezioro Perespa", "Perespa (jezioro)"),
        o("Jezioro Spólne"),
        o("Jezioro Święte", "Jezioro Święte (województwo lubelskie)"),
        o("Jezioro Kacapka", "Kacapka"),
        o("Zalew Janowski", None, "Zalew w Janowie Lubelskim"),
        o("Zalew Bojary", "Zbiornik retencyjny Bojary", "Zbiornik Bojary"),
        o("Zalew Buksa", "Buksa", "Zbiornik Buksa"),
        o("Zalew Siennica", "Zbiornik retencyjny „Siennica”", "Zbiornik Siennica"),
        o("Zalew Zimna Woda", "Zimna Woda (zalew)"),
        o("Zalew na Piaskach", None, "Zalew w Kraśniku", "Zalew Kraśnicki"),
        o("Stawy Echo", None, "Echo", "Zalew Echo", "Stawy Echo w Zwierzyńcu"),
        # Brak osobnego artykułu, a to jeden z najczęściej odwiedzanych zalewów regionu;
        # liczymy wyświetlenia artykułu o mieście i zmniejszamy je.
        o("Zalew w Krasnobrodzie", "Krasnobród", "Zalew Krasnobrodzki", "Zalew Krasnobród", x=0.15),
    ],
    zrodlo="Kategorie Wikipedii: jeziora w powiatach lubartowskim, łęczyńskim, parczewskim i włodawskim, "
           "sztuczne zbiorniki wodne w województwie lubelskim, uzupełnione o zalewy z artykułami. Wagi: wyświetlenia.",
)

pytanie(
    "Park", "Podaj park narodowy lub krajobrazowy w województwie lubelskim.", "Lubelskie na start", [
        o("Roztoczański Park Narodowy", None, "Roztoczański", "RPN"),
        o("Poleski Park Narodowy", None, "Poleski", "PPN"),
        o("Kazimierski Park Krajobrazowy", None, "Kazimierski"),
        o("Krasnobrodzki Park Krajobrazowy", None, "Krasnobrodzki"),
        o("Szczebrzeszyński Park Krajobrazowy", None, "Szczebrzeszyński"),
        o("Park Krajobrazowy Lasy Janowskie", None, "Lasy Janowskie"),
        o("Nadwieprzański Park Krajobrazowy", None, "Nadwieprzański"),
        o("Skierbieszowski Park Krajobrazowy", None, "Skierbieszowski"),
        o("Chełmski Park Krajobrazowy", None, "Chełmski"),
        o("Kozłowiecki Park Krajobrazowy", None, "Kozłowiecki"),
        o("Krzczonowski Park Krajobrazowy", None, "Krzczonowski"),
        o("Park Krajobrazowy Podlaski Przełom Bugu", None, "Podlaski Przełom Bugu"),
        o("Park Krajobrazowy Pojezierze Łęczyńskie", None, "Pojezierze Łęczyńskie"),
        o("Poleski Park Krajobrazowy", None, "Poleski Krajobrazowy"),
        o("Południoworoztoczański Park Krajobrazowy", None, "Południoworoztoczański"),
        o("Park Krajobrazowy Puszczy Solskiej", None, "Puszcza Solska", "Puszczy Solskiej"),
        o("Sobiborski Park Krajobrazowy", None, "Sobiborski"),
        o("Strzelecki Park Krajobrazowy", None, "Strzelecki"),
        o("Wrzelowiecki Park Krajobrazowy", None, "Wrzelowiecki"),
    ],
    zrodlo="2 parki narodowe i 17 parków krajobrazowych (kategoria Wikipedii i Zespół Lubelskich Parków "
           "Krajobrazowych). Wagi: wyświetlenia artykułów.",
)

# Dzielnice: 27 oficjalnych jednostek (uchwały Rady Miasta z 2006 r.). Pary Czechów, Czuby i Węglin
# (północny i południowy) są jedną odpowiedzią, bo tak mówią o nich mieszkańcy.
# `dane`: liczba zameldowanych mieszkańców (Urząd Miasta Lublin, 31 XII 2017, za Wikipedią).
pytanie(
    "Dzielnica", "Podaj dzielnicę Lublina.", "Lubelskie na start", [
        o("Abramowice", "Abramowice (Lublin)", dane=1680),
        o("Bronowice", "Bronowice (Lublin)", dane=14664),
        o("Czechów", "Czechów (Lublin)", "Czechów Południowy", "Czechów Północny", dane=23469 + 16618),
        o("Czuby", ("Czuby Południowe", "Czuby Północne"), "Czuby Południowe", "Czuby Północne", dane=17639 + 26877),
        o("Dziesiąta", None, dane=22041),
        o("Felin", "Felin (Lublin)", dane=7491),
        o("Głusk", "Głusk (Lublin)", dane=2119),
        o("Hajdów-Zadębie", None, "Hajdów", "Zadębie", dane=1779),
        o("Kalinowszczyzna", None, "Kalina", dane=22597),
        o("Konstantynów", "Konstantynów (Lublin)", dane=8008),
        o("Kośminek", None, dane=12948),
        o("Ponikwoda", None, dane=13429),
        o("Rury", "Rury (Lublin)", "LSM", dane=29140),
        o("Sławin", "Sławin (Lublin)", dane=11872),
        o("Sławinek", None, dane=7095),
        o("Stare Miasto", "Stare Miasto w Lublinie", "Starówka", dane=2371),
        o("Szerokie", "Szerokie (Lublin)", dane=3417),
        o("Śródmieście", "Śródmieście (Lublin)", "Centrum", dane=19260),
        o("Tatary", "Tatary (Lublin)", dane=12031),
        o("Węglin", ("Węglin Południowy", "Węglin Północny"), "Węglin Południowy", "Węglin Północny", dane=9303 + 3815),
        o("Wieniawa", "Wieniawa (Lublin)", dane=11983),
        o("Wrotków", "Wrotków (Lublin)", dane=14785),
        o("Za Cukrownią", None, dane=3494),
        o("Zemborzyce", None, dane=2991),
    ],
    wagi="mieszane",
    zrodlo="27 dzielnic Lublina (Wikipedia: Podział administracyjny Lublina; liczba mieszkańców według "
           "Urzędu Miasta Lublin). Wagi: liczba mieszkańców i wyświetlenia artykułów.",
)

# ================================================================== Historia i kultura
# `dane`: liczba studentów według GUS (Szkolnictwo wyższe w roku akademickim 2023/2024, dla kilku uczelni
# starsze roczniki), za infoboksami artykułów. O uczelniach czyta się głównie na ich własnych stronach,
# więc same wyświetlenia w Wikipedii zaniżają duże uczelnie (np. Politechnikę Lubelską).
# Dla dwóch uczelni z Zamościa Wikipedia nie podaje liczby: przyjmujemy najmniejszą znaną.
_BEZ_LICZBY = 1119

pytanie(
    "Uczelnia", "Podaj uczelnię wyższą z województwa lubelskiego.", "Historia i kultura", [
        o("Uniwersytet Marii Curie-Skłodowskiej", None, "UMCS", "Uniwersytet Marii Curie", dane=15632),
        o("Katolicki Uniwersytet Lubelski", "Katolicki Uniwersytet Lubelski Jana Pawła II", "KUL",
          "Katolicki Uniwersytet Lubelski Jana Pawła II", dane=8052),
        o("Politechnika Lubelska", None, "Politechnika", dane=6764),
        o("Uniwersytet Medyczny w Lublinie", None, "Uniwersytet Medyczny", "UML", "Akademia Medyczna w Lublinie", dane=6912),
        o("Uniwersytet Przyrodniczy w Lublinie", None, "Uniwersytet Przyrodniczy", "UPL", "Akademia Rolnicza w Lublinie", dane=6383),
        o("Uniwersytet WSEI", "Uniwersytet WSEI w Lublinie", "WSEI", "Wyższa Szkoła Ekonomii i Innowacji",
          "Uniwersytet WSEI w Lublinie", dawniej="Wyższa Szkoła Ekonomii i Innowacji", dane=10500),
        o("Wyższa Szkoła Przedsiębiorczości i Administracji", "Wyższa Szkoła Przedsiębiorczości i Administracji w Lublinie", "WSPA", dane=2372),
        o("Akademia Nauk Społecznych i Medycznych w Lublinie",
          "Akademia Nauk Społecznych i Medycznych w Lublinie – Akademia Nauk Stosowanych", "ANSiM",
          "Wyższa Szkoła Nauk Społecznych w Lublinie", dane=1119),
        o("Akademia Nauk Stosowanych Wincentego Pola", "Akademia Nauk Stosowanych Wincentego Pola w Lublinie",
          "Wyższa Szkoła Społeczno-Przyrodnicza", "WSSP", dane=2981),
        o("Akademia Zamojska", "Akademia Zamojska (uczelnia publiczna)", "PWSZ Zamość",
          "Państwowa Wyższa Szkoła Zawodowa w Zamościu", dane=_BEZ_LICZBY),
        o("Wyższa Szkoła Zarządzania i Administracji w Zamościu", None, "WSZiA", dane=_BEZ_LICZBY),
        o("Państwowa Akademia Nauk Stosowanych w Chełmie", None, "PANS Chełm", "Akademia Nauk Stosowanych w Chełmie",
          "PWSZ Chełm", dawniej="Akademia Nauk Stosowanych w Chełmie", dane=1915),
        o("Akademia Bialska im. Jana Pawła II", None, "Akademia Bialska", "PSW Biała Podlaska",
          "Państwowa Szkoła Wyższa w Białej Podlaskiej", dane=1911),
        o("AWF w Białej Podlaskiej",
          "Wydział Wychowania Fizycznego i Zdrowia w Białej Podlaskiej Akademii Wychowania Fizycznego Józefa Piłsudskiego w Warszawie",
          "AWF Biała Podlaska", "Akademia Wychowania Fizycznego w Białej Podlaskiej", dane=2354),
        o("Lotnicza Akademia Wojskowa", None, "LAW", "Szkoła Orląt", "Wyższa Szkoła Oficerska Sił Powietrznych",
          "WSOSP", "Szkoła Orląt w Dęblinie", dane=1418),
    ],
    wagi="mieszane",
    zrodlo="Kategorie Wikipedii: uczelnie w Lublinie i w województwie lubelskim, uzupełnione o Lotniczą "
           "Akademię Wojskową w Dęblinie. Wagi: liczba studentów (GUS, Szkolnictwo wyższe, za infoboksami "
           "Wikipedii) i wyświetlenia artykułów.",
)

pytanie(
    "Zamek lub pałac", "Podaj zamek lub pałac w województwie lubelskim.", "Historia i kultura", [
        o("Zamek Lubelski", "Zamek w Lublinie", "Zamek w Lublinie", "Zamek Królewski w Lublinie"),
        o("Pałac Zamoyskich w Kozłówce", "Pałac w Kozłówce", "Kozłówka", "Pałac w Kozłówce"),
        o("Zamek w Janowcu", None, "Janowiec", "Zamek Janowiec"),
        o("Pałac Czartoryskich w Puławach", None, "Pałac w Puławach"),
        o("Pałac w Radzyniu Podlaskim", None, "Pałac Potockich w Radzyniu", "Radzyń Podlaski"),
        o("Pałac Małachowskich w Nałęczowie", None, "Pałac w Nałęczowie", "Nałęczów"),
        o("Pałac Sanguszków w Lubartowie", None, "Pałac w Lubartowie", "Lubartów"),
        o("Zamek w Kazimierzu Dolnym", None, "Zamek Kazimierski", "Kazimierz Dolny"),
        o("Pałac Zamoyskich w Zamościu", None, "Pałac w Zamościu", "Zamość"),
        o("Pałac Radziwiłłów w Białej Podlaskiej", "Zespół pałacowo-parkowy Radziwiłłów w Białej Podlaskiej",
          "Zamek Radziwiłłów w Białej Podlaskiej", "Zamek w Białej Podlaskiej", "Pałac w Białej Podlaskiej",
          "Biała Podlaska"),
        o("Zamek w Krupem", None, "Krupe"),
        o("Zamek w Bełżycach", None, "Bełżyce"),
        o("Zamek w Bochotnicy", None, "Bochotnica"),
        o("Wysoka Górka w Chełmie", None, "Wysoka Górka"),
        o("Wieża w Bieławinie", None, "Bieławin"),
        o("Zamek w Czemiernikach", None, "Czemierniki"),
        o("Zamek w Hrubieszowie", None, "Hrubieszów"),
        o("Zamek w Kluczkowicach"),
        o("Zamek w Krasnymstawie"),
        o("Zamek w Kryłowie", None, "Kryłów"),
        o("Donżon w Lublinie", None, "Donżon", "Wieża Zamkowa w Lublinie"),
        o("Zamek w Łęcznej", None, "Łęczna"),
        o("Zamek w Łukowie", None, "Łuków"),
        o("Pałac w Opolu Lubelskim", None, "Opole Lubelskie"),
        o("Zamek w Sielcu", None, "Sielec"),
        o("Zamek w Skierbieszowie", None, "Skierbieszów"),
        o("Dwór obronny w Skokówce", None, "Skokówka"),
        o("Wieża w Stołpiu", None, "Stołpie"),
        o("Zamek Strzyżewicki", None, "Zamek w Strzyżewicach", "Strzyżewice"),
        o("Zamek w Szczebrzeszynie", None, "Szczebrzeszyn"),
        o("Zamek w Wąwolnicy", None, "Wąwolnica"),
        o("Zamek w Wilczyskach", None, "Wilczyska"),
        o("Wieża Ariańska w Wojciechowie", None, "Wieża Ariańska", "Wojciechów"),
        o("Pałac biskupów unickich w Chełmie"),
        o("Pałac Kretzschmarów w Chełmie"),
        o("Pałac w Czumowie", None, "Czumów"),
        o("Pałac w Dęblinie", None, "Dęblin"),
        o("Dwór Popławskich w Łysołajach", None, "Łysołaje"),
        o("Pałac w Jabłoniu", None, "Jabłoń"),
        o("Pałac w Kocku", None, "Pałac Jabłonowskiej", "Kock"),
        o("Pałac Biskupi w Krasnymstawie"),
        o("Pałac Szeptyckich w Łaszczowie", None, "Łaszczów"),
        o("Pałac w Klemensowie", "Zespół pałacowo-parkowy Klemensów-Park", "Klemensów"),
        o("Pałac Potockich w Międzyrzecu Podlaskim", None, "Międzyrzec Podlaski"),
        o("Pałac w Kluczkowicach"),
        o("Pałac w Niezdowie", None, "Niezdów"),
        o("Pałac w Różance", None, "Różanka"),
        o("Pałac w Ruskich Piaskach", None, "Ruskie Piaski"),
        o("Pałac w Werbkowicach", None, "Werbkowice"),
        o("Pałac Zamoyskich w Adampolu", None, "Adampol"),
        o("Pałac w Podzamczu", None, "Podzamcze"),
        o("Pałac Marynki w Puławach", None, "Pałac Marynki"),
        o("Pałac w Strzyżowie", None, "Strzyżów"),
        o("Pałac w Celejowie", None, "Celejów"),
        o("Pałac Plenipotenta w Zwierzyńcu", None, "Pałac Plenipotenta"),
        o("Zarząd Ordynacji Zamojskiej w Zwierzyńcu", "Zespół zarządu ordynacji zamojskiej"),
        o("Pałac Biskupi w Lublinie"),
        o("Pałac Czartoryskich w Lublinie"),
        o("Pałac Lubomirskich w Lublinie"),
        o("Pałac Morskich w Lublinie"),
        o("Pałac Parysów w Lublinie"),
        o("Pałac Pawęczkowskiego w Lublinie", "Pałac Pawęczkowskiego", "Pałac Pawęczkowskiego"),
        o("Pałac Potockich w Lublinie"),
        o("Pałac Sobieskich w Lublinie"),
        o("Pałac Tarłów w Lublinie"),
        o("Dwór Gorajskich w Lublinie"),
        o("Dworek Wincentego Pola w Lublinie", None, "Dworek Wincentego Pola"),
    ],
    zrodlo="Kategorie Wikipedii: zamki oraz pałace w województwie lubelskim (z pałacami i dworami w Lublinie). "
           "Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Muzeum", "Podaj muzeum z województwa lubelskiego.", "Historia i kultura", [
        o("Państwowe Muzeum na Majdanku", None, "Muzeum na Majdanku", "Majdanek", "Majdanku"),
        o("Muzeum Wsi Lubelskiej", "Muzeum Wsi Lubelskiej w Lublinie", "Skansen", "Skansen w Lublinie", "Skansen lubelski"),
        o("Muzeum Zamoyskich w Kozłówce", None, "Muzeum w Kozłówce", "Kozłówka"),
        o("Muzeum Narodowe w Lublinie", None, "Muzeum Lubelskie", "Muzeum na Zamku", "Muzeum Lubelskie w Lublinie"),
        o("Muzeum Zamojskie w Zamościu", None, "Muzeum Zamojskie", "Arsenał w Zamościu"),
        o("Muzeum Nadwiślańskie w Kazimierzu Dolnym", None, "Muzeum Nadwiślańskie"),
        o("Muzeum Czartoryskich w Puławach", None, "Muzeum Czartoryskich", "Świątynia Sybilli"),
        o("Muzeum Historii Miasta Lublina", None, "Muzeum Historii Lublina", "Muzeum w Bramie Krakowskiej"),
        o("Muzeum Ziemi Chełmskiej", "Muzeum Ziemi Chełmskiej w Chełmie"),
        o("Muzeum Historyczne Inspektoratu Zamojskiego AK w Bondyrzu",
          "Muzeum Historyczne Inspektoratu Zamojskiego Armii Krajowej w Bondyrzu", "Bondyrz"),
        o("Muzeum Ziemi Biłgorajskiej", "Muzeum Ziemi Biłgorajskiej w Biłgoraju"),
        o("Muzeum Gminne w Biszczy", None, "Biszcza"),
        o("Muzeum Sił Powietrznych w Dęblinie", None, "Muzeum Sił Powietrznych", "Dęblin"),
        o("Muzeum im. ks. Stanisława Staszica w Hrubieszowie", None, "Muzeum Staszica", "Hrubieszów"),
        o("Muzeum Misyjno-Ornitologiczne w Kodniu", None, "Kodeń"),
        o("Muzeum Parafialne w Kraczewicach", None, "Kraczewice"),
        o("Krasnobrodzkie Muzeum Parafialne", "Krasnobrodzkie Muzeum Parafialne w Krasnobrodzie"),
        o("Krasnobrodzkie Muzeum Sakralne", "Krasnobrodzkie Muzeum Sakralne w Krasnobrodzie"),
        o("Muzeum Regionalne w Krasnymstawie", None, "Krasnystaw"),
        o("Muzeum Pożarnictwa w Kraśniku"),
        o("Muzeum 24 Pułku Ułanów w Kraśniku", None, "Muzeum 24 Pułku Ułanów"),
        o("Muzeum Regionalne w Kraśniku"),
        o("Muzeum Parafialne w Lubartowie"),
        o("Muzeum Ziemi Lubartowskiej"),
        o("Muzeum Południowego Podlasia w Białej Podlaskiej", None, "Muzeum Południowego Podlasia", "Biała Podlaska"),
        o("Muzeum Ziemi Łukowskiej", "Muzeum Ziemi Łukowskiej im. Longina Kowalczyka w Łukowie", "Łuków"),
        o("Muzeum Młynarstwa i Rzemiosł Wiejskich"),
        o("Skansen Maszyn i Urządzeń Rolniczych w Niedrzwicy Kościelnej", None, "Niedrzwica Kościelna"),
        o("Muzeum Pożarnictwa w Oseredku", None, "Oseredek"),
        o("Muzeum Bolesława Prusa w Nałęczowie", None, "Muzeum Prusa"),
        o("Muzeum Stefana Żeromskiego w Nałęczowie", None, "Muzeum Żeromskiego"),
        o("Skansen Pszczelarski w Pszczelej Woli", None, "Pszczela Wola"),
        o("Muzeum Józefa Ignacego Kraszewskiego w Romanowie", None, "Muzeum Kraszewskiego", "Romanów"),
        o("Zagroda Sitarska w Biłgoraju", "Skansen „Zagroda Sitarska”", "Zagroda Sitarska"),
        o("Muzeum i Miejsce Pamięci w Sobiborze", "Muzeum Byłego Obozu Zagłady w Sobiborze", "Sobibór",
          "Muzeum w Sobiborze"),
        o("Ośrodek Muzealny Poleskiego Parku Narodowego",
          "Ośrodek Dydaktyczno-Muzealny Poleskiego Parku Narodowego w Starym Załuczu", "Stare Załucze"),
        o("Ośrodek Muzealny Roztoczańskiego Parku Narodowego",
          "Ośrodek Edukacyjno-Muzealny Roztoczańskiego Parku Narodowego w Zwierzyńcu"),
        o("Muzeum Motocykli WSK w Świdniku", "Muzeum Motocykli „Moto Strefa WueSKi” w Świdniku", "Moto Strefa WueSKi",
          "Muzeum WSK", "Świdnik"),
        o("Muzeum Nożyczek w Tarnogrodzie", None, "Muzeum Nożyczek", "Tarnogród"),
        o("Izba Pamięci Terroru Komunistycznego w Tomaszowie Lubelskim"),
        o("Muzeum Regionalne w Tomaszowie Lubelskim"),
        o("Muzeum – Zespół Synagogalny we Włodawie", None, "Zespół Synagogalny we Włodawie", "Muzeum we Włodawie", "Włodawa"),
        o("Muzeum Kowalstwa w Wojciechowie", None, "Muzeum Kowalstwa"),
        o("Muzeum Regionalne w Wojciechowie"),
        o("Muzeum Czynu Bojowego Kleeberczyków w Woli Gułowskiej", None, "Wola Gułowska"),
        o("Muzeum Henryka Sienkiewicza w Woli Okrzejskiej", None, "Muzeum Sienkiewicza", "Wola Okrzejska"),
        o("Muzeum Regionalne w Janowie Lubelskim"),
        o("Skansen Kolei Leśnej w Janowie Lubelskim", None, "Skansen Kolei Leśnej"),
        o("Muzeum klasztoru Ojców Dominikanów w Janowie Lubelskim"),
        o("Dom Słów", None, "Dom Słów w Lublinie"),
        o("Muzeum Wincentego Pola w Lublinie", "Dworek Wincentego Pola w Lublinie", "Muzeum Wincentego Pola",
          "Dworek Wincentego Pola"),
        o("Muzeum Uniwersyteckie Historii KUL w Lublinie", None, "Muzeum KUL"),
        o("Muzeum Uniwersytetu Marii Curie-Skłodowskiej w Lublinie", None, "Muzeum UMCS"),
        o("Muzeum Historii Farmacji w Lublinie", "Muzeum Zakładu Historii Farmacji w Lublinie", "Muzeum Farmacji"),
        o("Piwnica pod Fortuną", None, "Piwnica pod Fortuną w Lublinie"),
        o("Synagoga Chewra Nosim w Lublinie", None, "Synagoga Chewra Nosim", "Izba Pamięci Żydów Lublina"),
        o("Muzeum Józefa Czechowicza w Lublinie", None, "Muzeum Czechowicza", "Muzeum Literackie im. Józefa Czechowicza"),
        o("Muzeum Martyrologii „Pod Zegarem” w Lublinie", None, "Pod Zegarem", "Muzeum Pod Zegarem"),
        o("Muzeum Ziem Wschodnich Dawnej Rzeczypospolitej"),
        o("Muzeum Nietypowych Rowerów w Gołębiu", None, "Muzeum Nietypowych Rowerów"),
        o("Muzeum Pijaństwa"),
        o("Muzeum Skarbów Ziemi i Morza"),
        o("Muzeum Fotografii w Zamościu"),
        o("Rotunda Zamojska", None, "Rotunda", "Rotunda w Zamościu"),
        o("Muzeum Sakralne Katedry Zamojskiej"),
    ],
    usun=["Muzeum Lubelskie"],  # to dawna nazwa Muzeum Narodowego w Lublinie (zmiana w 2020 r.)
    zrodlo="Kategoria Wikipedii: muzea w województwie lubelskim (z podkategoriami). Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Scena", "Podaj teatr, operę, filharmonię lub inną scenę w Lublinie.", "Historia i kultura", [
        o("Teatr im. Juliusza Osterwy", "Teatr im. Juliusza Osterwy w Lublinie", "Teatr Osterwy", "Teatr im. Osterwy"),
        o("Centrum Spotkania Kultur", "Centrum Spotkania Kultur w Lublinie", "CSK"),
        o("Filharmonia Lubelska", None, "Filharmonia im. Henryka Wieniawskiego", "Filharmonia"),
        o("Teatr Stary w Lublinie", None, "Teatr Stary"),
        o("Opera Lubelska", None, "Teatr Muzyczny w Lublinie", "Lubelski Teatr Muzyczny", "Teatr Muzyczny"),
        o("Teatr Andersena", ("Teatr im. Hansa Christiana Andersena w Lublinie", "Teatr Lalki i Aktora im. Hansa Christiana Andersena"),
          "Teatr im. Hansa Christiana Andersena", "Teatr Lalki i Aktora"),
        o("Ośrodek Brama Grodzka – Teatr NN", "Ośrodek „Brama Grodzka – Teatr NN”", "Teatr NN", "Brama Grodzka",
          "Brama Grodzka Teatr NN"),
        o("Akademickie Centrum Kultury Chatka Żaka", "Akademickie Centrum Kultury w Lublinie", "Chatka Żaka", "ACK UMCS"),
        o("Centrum Kultury w Lublinie", None, "Centrum Kultury"),
        o("Teatr Provisorium", None, "Provisorium"),
        o("Teatr ITP"),
        o("Teatr Panopticum"),
        o("Teatr Pantomimy w Lublinie", None, "Teatr Pantomimy"),
        o("Teatr Scena 6", None, "Scena 6"),
        o("Teatr Gong 2", None, "Gong 2"),
        o("Teatr Grupa Chwilowa", None, "Grupa Chwilowa"),
        o("Scena Plastyczna KUL", None, "Scena Plastyczna"),
        o("Teatr Enigmatic KUL", None, "Teatr Enigmatic"),
    ],
    zrodlo="Kategoria Wikipedii: teatry w Lublinie, uzupełniona o filharmonię i duże centra kultury z własną "
           "sceną. Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Festiwal", "Podaj festiwal lub wydarzenie kulturalne z Lubelszczyzny.", "Historia i kultura", [
        o("Noc Kultury"),
        o("Jarmark Jagielloński", "Jarmark Jagielloński w Lublinie"),
        o("Carnaval Sztukmistrzów", None, "Carnaval", "Karnawał Sztukmistrzów"),
        o("Festiwal Filmu i Sztuki Dwa Brzegi", "Festiwal Filmu i Sztuki „Dwa Brzegi”", "Dwa Brzegi"),
        o("Festiwal Kapel i Śpiewaków Ludowych", None, "Festiwal Kapel"),
        o("Mikołajki Folkowe"),
        o("Konfrontacje Teatralne", "Międzynarodowy Festiwal Teatralny „Konfrontacje”", "Konfrontacje"),
        o("Wschód Kultury Inne Brzmienia", "Inne Brzmienia", "Inne Brzmienia", "Inne Brzmienia Art'n'Music Festival"),
        o("Lubelski Festiwal Nauki", None, "Festiwal Nauki"),
        o("Chmielaki Krasnostawskie", None, "Chmielaki"),
        o("Dni Lublina"),
        o("Festiwal Kultury Alternatywnej ZdaErzenia", "Festiwal Kultury Alternatywnej „ZdaErzenia”", "ZdaErzenia"),
        o("Kontestacje", "Studencki Ogólnopolski Festiwal Teatralny Kontestacje"),
        o("Miasto Poezji"),
        o("Rozstaje Europy", "Międzynarodowe Dni Filmu Dokumentalnego „Rozstaje Europy”"),
        o("Lubelskie Spotkania Teatrów Tańca", "Międzynarodowe Lubelskie Spotkania Teatrów Tańca"),
        o("Spotkania Folklorystyczne im. Ignacego Wachowiaka",
          "Międzynarodowe Spotkania Folklorystyczne im. Ignacego Wachowiaka", "Spotkania Folklorystyczne"),
        o("Open City", None, "Festiwal Open City"),
        o("Urban Highline Festival", None, "Highline"),
        o("Zwierciadła", None, "Festiwal Zwierciadła"),
    ],
    zrodlo="Kategoria Wikipedii: festiwale w Lublinie, uzupełniona o festiwale regionu z własnymi artykułami "
           "(Kazimierz Dolny, Krasnystaw). Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Pomnik historii",
    "Podaj miejsce z Lubelszczyzny wpisane na listę Pomników Historii.", "Historia i kultura", [
        # Pomnikiem historii jest zespół staromiejski, ale o starym mieście czyta się w artykule o mieście
        # (Kazimierz Dolny nie ma nawet osobnego). Bierzemy dziesiątą część wyświetleń artykułu o mieście.
        o("Stare Miasto w Lublinie", "Lublin", "Lublin", "Stare Miasto", "Lubelskie Stare Miasto", x=0.1),
        o("Zamość", None, "Stare Miasto w Zamościu", "Zespół staromiejski Zamościa", x=0.1),
        o("Kazimierz Dolny", None, "Kazimierz", x=0.1),
        o("Pałac w Kozłówce", None, "Kozłówka", "Zespół pałacowo-parkowy w Kozłówce"),
        o("Pałac Czartoryskich w Puławach", None, "Puławy", "Zespół pałacowo-parkowy w Puławach"),
        o("Stadnina Koni Janów Podlaski", None, "Janów Podlaski", "Stadnina w Janowie Podlaskim", "Wygoda"),
        o("Monaster w Jabłecznej", "Monaster św. Onufrego w Jabłecznej", "Jabłeczna", "Monaster św. Onufrego"),
    ],
    zrodlo="Lista Pomników Historii (rozporządzenia Prezydenta RP, Narodowy Instytut Dziedzictwa, za Wikipedią): "
           "7 pozycji w województwie lubelskim. Wagi: wyświetlenia artykułów.",
)

pytanie(
    "Firma", "Podaj firmę lub markę związaną z województwem lubelskim.", "Historia i kultura", [
        o("Perła", "Perła – Browary Lubelskie", "Browary Lubelskie", "Piwo Perła"),
        o("Lubella", "Lubella (przedsiębiorstwo)"),
        o("PZL Świdnik", "Leonardo PZL-Świdnik", "PZL-Świdnik", "Leonardo Świdnik", "WSK Świdnik"),
        o("Żuk", "FSC Żuk", "FSC Żuk"),
        o("Fabryka Samochodów Ciężarowych", "Fabryka Samochodów Ciężarowych w Lublinie", "FSC Lublin", "FSC"),
        o("Honker", "Tarpan Honker", "Tarpan Honker"),
        o("Żołądkowa Gorzka", None, "Żołądkowa", "Polmos Lublin"),
        o("Grupa Azoty Puławy", "Grupa Azoty Zakłady Azotowe „Puławy”", "Azoty Puławy", "Zakłady Azotowe Puławy"),
        o("Lubelski Węgiel Bogdanka", "Lubelski Węgiel „Bogdanka”", "Bogdanka", "LW Bogdanka"),
        o("Spomlek", "Spółdzielcza Mleczarnia Spomlek"),
        o("Fabryka Łożysk Tocznych w Kraśniku", "Fabryka Łożysk Tocznych – Kraśnik", "FŁT Kraśnik", "FŁT"),
        o("Drukarnia Dako", "", "Dako", "Dako Lubartów"),
        o("Black Red White", None, "BRW"),
        # Ludzie czytają o marce (Herbapol, Nałęczowianka), a nie o spółce, która ją produkuje: liczymy oba artykuły.
        o("Herbapol Lublin", ("Herbapol Lublin", "Herbapol"), "Herbapol"),
        o("Nałęczów Zdrój", ("Nałęczów Zdrój", "Nałęczowianka"), "Nałęczowianka"),
        o("Solidarność", "Solidarność (przedsiębiorstwo)", "Cukiernia Solidarność", "Śliwka Nałęczowska"),
        o("OSM Krasnystaw", "Okręgowa Spółdzielnia Mleczarska Krasnystaw", "Mleczarnia Krasnystaw"),
        o("OSM Bychawa", "Okręgowa Spółdzielnia Mleczarska w Bychawie", "Mleczarnia Bychawa"),
        o("Cukrownia Krasnystaw"),
        o("Cukrownia Lublin", "Cukrownia „Lublin”"),
        o("Browar Zwierzyniec", "Browar w Zwierzyńcu", "Browar w Zwierzyńcu"),
        o("Browar Jagiełło"),
        o("Browar Janów Lubelski"),
        o("Biawena"),
        o("Polymetal", "Polymetal (polskie przedsiębiorstwo)"),
        o("Sipma"),
        o("Ursus", "Ursus (przedsiębiorstwo)", "Ursus Lublin"),
        o("Ursus Bus"),
        o("Lubelska Wytwórnia Samolotów", None, "LWS"),
        o("Plage i Laśkiewicz"),
        o("Podlaska Wytwórnia Samolotów", None, "PWS"),
        o("Predom EDA", None, "EDA"),
        o("Unitra-Lubartów", None, "Unitra Lubartów"),
        o("Zakłady Futrzarskie Kurów", "Zakłady Futrzarskie „Kurów 1”"),
        o("Asseco Business Solutions"),
        o("Lubelskie Fabryki Wag"),
        o("Lubelskie Zakłady Tytoniowe"),
        o("Lubelska Fabryka Maszyn Rolniczych"),
        o("Malma"),
        o("Młyn Krauzego"),
        o("Protektor", "Protektor (przedsiębiorstwo)"),
        o("Synthaverse", None, "Biomed Lublin", "Biomed"),
        o("Spółdzielnia Pszczelarska APIS", "Spółdzielnia Pszczelarska APIS w Lublinie", "APIS"),
        o("Targi Lublin"),
        o("Vitagenum"),
        o("Wikana"),
        o("Żagiel", "Żagiel (przedsiębiorstwo)"),
        o("Aldik Nova"),
        o("DZT Tymińscy"),
        o("Mostostal Puławy"),
        o("PROZAP"),
        o("Egen"),
        o("BP Tour"),
        o("Getin Noble Bank", "Getin Noble Bank (1990–2012)", "Getin"),
        o("PKP Linia Hutnicza Szerokotorowa", None, "LHS", "PKP LHS", "Linia Hutnicza Szerokotorowa"),
        o("Port Lotniczy Lublin", "Port lotniczy Lublin", "Lotnisko Lublin"),
    ],
    zrodlo="Kategoria Wikipedii: przedsiębiorstwa w województwie lubelskim (z podkategoriami miast i browarów), "
           "bez hoteli, elektrociepłowni i przewoźników miejskich, z najbardziej znanymi markami. "
           "Wagi: wyświetlenia artykułów.",
)

# ================================================================== Region na co dzień
pytanie(
    "Smak", "Podaj potrawę lub produkt regionalny z Lubelszczyzny.", "Region na co dzień", [
        o("Cebularz", "Cebularz lubelski", "Cebularz lubelski", "Cebularze"),
        o("Pierogi biłgorajskie", "Pieróg biłgorajski", "Pieróg biłgorajski", "Pierogi z Biłgoraja"),
        o("Forszmak", None, "Forszmak lubelski"),
        o("Pierogi z kaszy gryczanej i sera", None, "Pierogi z kaszą", "Pierogi z kaszą gryczaną", "Pierogi z kaszą i serem"),
        o("Prażucha", None, "Prażucha lubelska", "Prażoki"),
        o("Gryczaki", None, "Gryczak"),
        o("Gryczak janowski"),
        o("Marchwiak z makiem", None, "Marchwiak"),
        o("Golasy"),
        o("Kaszak", "Kaszak (pieczywo)"),
        o("Fajerczak"),
        o("Szczodraki"),
        o("Szczypka"),
        o("Szulaki", "Szulaki (potrawa)"),
        o("Radamer"),
        o("Ser zamojski"),
        # Pierogi ruskie są w kategorii kuchni lubelskiej, ale ich artykuł czyta cała Polska.
        o("Pierogi ruskie", None, x=0.25),
        o("Kasza gryczana", None, "Gryka", x=0.25),  # jak wyżej: artykuł ogólnopolski
        o("Wiśnia nadwiślanka", None, "Nadwiślanka"),
        # Bez własnego artykułu, a to znany symbol Kazimierza: ułamek wyświetleń artykułu o mieście.
        o("Kogutki kazimierskie", "Kazimierz Dolny", "Kogut kazimierski", "Koguty kazimierskie", x=0.05),
    ],
    usun=["Chmiel", "Chmielak krasnostawski"],  # to uprawa i festiwal, nie potrawa
    zrodlo="Kategoria Wikipedii: kuchnia lubelska, uzupełniona o produkty z unijną ochroną nazwy (wiśnia "
           "nadwiślanka) i z Listy Produktów Tradycyjnych. Wagi: wyświetlenia artykułów.",
)

# `dane`: udział województwa lubelskiego w krajowych zbiorach w 2025 r. (GUS, BDL: Produkcja roślinna,
# Warzywa i owoce). Chmiel: udział w skupie chmielu (GUS). Do pytania trafiają uprawy z udziałem >= 10%.
pytanie(
    "Uprawa", "Podaj uprawę, której Lubelszczyzna daje co najmniej 10% krajowych zbiorów.",
    "Region na co dzień", [
        o("Jabłka", "Jabłoń domowa", "Jabłko", "Jabłonie", "Jabłoń", dane=10.7),
        o("Maliny", "Malina właściwa", "Malina", dane=73.0),
        o("Truskawki", "Truskawka", "Truskawka", dane=12.0),
        o("Chmiel", "Chmiel zwyczajny", "Chmiel zwyczajny", dane=99.5),
        o("Porzeczki", ("Porzeczka czarna", "Porzeczka czerwona"), "Porzeczka", "Czarna porzeczka",
          "Czerwona porzeczka", dane=53.2),
        o("Wiśnie", "Wiśnia pospolita", "Wiśnia", dane=15.7),
        o("Tytoń", "Tytoń szlachetny", dane=62.2),
        o("Agrest", "Porzeczka agrest", dane=42.4),
        o("Aronia", "Aronia czarnoowocowa", "Aronia czarnoowocowa", dane=30.5),
        o("Len", "Len zwyczajny", dane=30.8),
        o("Soja", "Soja warzywna", dane=16.5),
        o("Śliwki", "Śliwa domowa", "Śliwka", dane=15.2),
        o("Rzepak", "Kapusta rzepak", dane=14.6),
        o("Owies", "Owies zwyczajny", dane=13.4),
        o("Pszenica", "Pszenica zwyczajna", dane=13.2),
        o("Rośliny strączkowe", "Rośliny strączkowe", "Strączkowe", "Fasola", "Groch", "Bób", "Łubin", dane=13.3),
        o("Warzywa gruntowe", "Warzywa", "Warzywa", dane=16.1),
        o("Borówki", "Borówka wysoka", "Borówka", "Borówka amerykańska", dane=12.8),
        o("Buraki cukrowe", "Burak cukrowy", "Burak cukrowy", "Buraki", dane=12.0),
        o("Czereśnie", None, "Czereśnia", dane=10.8),
    ],
    wagi="mieszane",
    dawniej="Podaj uprawę, z której słynie Lubelszczyzna.",
    zrodlo="GUS, Bank Danych Lokalnych: udział województwa w krajowych zbiorach w 2025 r. (owoce, warzywa, "
           "zboża, rzepak, buraki, soja, len, tytoń) i w skupie chmielu. Wagi: udział i wyświetlenia artykułów.",
)

pytanie(
    "Klub sportowy", "Podaj klub sportowy z województwa lubelskiego.", "Region na co dzień", [
        o("Motor Lublin", ("Motor Lublin (piłka nożna)", "Motor Lublin (żużel)"), "Motor"),
        o("Górnik Łęczna", ("Górnik Łęczna", "Górnik Łęczna (piłka nożna kobiet)"), "Górnik"),
        o("Bogdanka LUK Lublin", "Luk Lublin", "LUK Lublin", "Bogdanka LUK", "Luk"),
        o("Azoty Puławy", "Azoty-Puławy", "Azoty-Puławy"),
        o("Avia Świdnik", ("Avia Świdnik (piłka nożna)", "Avia Świdnik (piłka siatkowa)"), "Avia"),
        o("Start Lublin", None, "Pszczółka Start Lublin", "Pszczółka Start"),
        o("Lublinianka", "KS Lublinianka", "KS Lublinianka"),
        o("AZS UMCS Lublin", None, "AZS UMCS", "Polski Cukier AZS UMCS"),
        o("MKS Lublin", None, "MKS FunFloor Lublin", "MKS Perła Lublin"),
        o("Hetman Zamość", None, "Hetman"),
        o("Chełmianka Chełm", None, "Chełmianka"),
        o("Wisła Puławy", "Wisła Puławy (piłka nożna)"),
        o("Stal Kraśnik"),
        o("Lewart Lubartów", None, "Lewart"),
        o("Orlęta Radzyń Podlaski", None, "Orlęta Radzyń"),
        o("Unia Hrubieszów"),
        o("Tomasovia Tomaszów Lubelski", ("Tomasovia Tomaszów Lubelski (piłka nożna)",
                                         "Tomasovia Tomaszów Lubelski (piłka siatkowa kobiet)"), "Tomasovia"),
        o("Budowlani Lublin", "Budowlani Lublin (piłka nożna)"),
        o("Cisy Nałęczów"),
        o("Czarni Dęblin"),
        o("Huragan Międzyrzec Podlaski", None, "Huragan Międzyrzec"),
        o("Lot Biała Podlaska"),
        o("Łada Biłgoraj", None, "Łada 1945 Biłgoraj"),
        o("Orlęta Dęblin"),
        o("Orlęta Łuków"),
        o("Podlasie Biała Podlaska"),
        o("Ruch Izbica"),
        o("Stal Poniatowa"),
        o("Start Krasnystaw"),
        o("Strzelec Łuków"),
        o("Świdniczanka Świdnik", None, "Świdniczanka"),
        o("Włodawianka Włodawa", None, "Włodawianka"),
        o("ChKS Chełm", "Podziemia Kredowe ChKS Chełm", "Podziemia Kredowe ChKS Chełm"),
        o("Szóstka Biłgoraj"),
        o("WKS 34 pp Biała Podlaska"),
        o("WKS 47 pp Biała Podlaska"),
        o("AZS Lublin", "AZS Lublin (piłka nożna)"),
        o("Gwardia Lublin"),
        o("Hakoah Lublin"),
        o("Hapoel Lublin"),
        o("HKS Lublin"),
        o("Jardenia Lublin"),
        o("Jutrznia Lublin"),
        o("Rapid Lublin", "KP Rapid Lublin", "KP Rapid Lublin"),
        o("LWS Lublin"),
        o("Makkabi Lublin"),
        o("Ogniwo Lublin"),
        o("Sokół Lublin"),
        o("Strzelec Lublin"),
        o("Sygnał Lublin"),
        o("Sztern Lublin"),
        o("Wieniawa Lublin"),
        o("WKS Lublin"),
        o("ŻAKS Lublin"),
        o("KMŻ Lublin"),
        o("LKŻ Lublin"),
        o("LPŻ Lublin"),
        o("Speedway Lublin"),
        o("TŻ Lublin"),
    ],
    zrodlo="Kategorie Wikipedii: kluby piłkarskie, siatkarskie, żużlowe i inne kluby sportowe w województwie "
           "lubelskim (także dawne). Wagi: wyświetlenia artykułów (dla klubów wielosekcyjnych zsumowane).",
)

REZERWATY = [
    'Rezerwat przyrody Bachus', 'Rezerwat przyrody Bagno Serebryskie', 'Rezerwat przyrody Broczówka',
    'Rezerwat przyrody Brudzieniec', 'Rezerwat przyrody Brzeźno', 'Rezerwat przyrody Chmiel',
    'Rezerwat przyrody Chmielinne', 'Rezerwat przyrody Czapli Stóg', 'Rezerwat przyrody Czapliniec koło Gołębia',
    'Rezerwat przyrody Czapliniec w Uroczysku Feliksówka', 'Rezerwat przyrody Czarny Las', 'Rezerwat przyrody Czartowe Pole',
    'Rezerwat przyrody Debry', 'Rezerwat przyrody Dobryń', 'Rezerwat przyrody Doły Szczeckie',
    'Rezerwat przyrody Gliniska', 'Rezerwat przyrody Głęboka Dolina', 'Rezerwat przyrody Hubale',
    'Rezerwat przyrody Imielty Ług', 'Rezerwat przyrody Jalinka', 'Rezerwat przyrody Jata',
    'Rezerwat przyrody Jezioro Brzeziczno', 'Rezerwat przyrody Jezioro Łukietek', 'Rezerwat przyrody Jezioro Obradowskie',
    'Rezerwat przyrody Jezioro Świerszczów', 'Rezerwat przyrody Kacze Błota', 'Rezerwat przyrody Kania (województwo lubelskie)',
    'Rezerwat przyrody Kąty', 'Rezerwat przyrody Kozie Góry', 'Rezerwat przyrody Kra Jurajska',
    'Rezerwat przyrody Krowia Wyspa', 'Rezerwat przyrody Królowa Droga', 'Rezerwat przyrody Księżostany',
    'Rezerwat przyrody Kulak', 'Rezerwat przyrody Kurhany-Namule', 'Rezerwat przyrody Las Królewski',
    'Rezerwat przyrody Las Lipowy w Uroczysku Bukowiec', 'Rezerwat przyrody „Las Ochoża” imienia Marka Kellera', 'Rezerwat przyrody Las Wagramski',
    'Rezerwat przyrody Lasy Janowskie', 'Rezerwat przyrody Lasy Parczewskie', 'Rezerwat przyrody Liski (powiat bialski)',
    'Rezerwat przyrody Liski (powiat chełmski i hrubieszowski)', 'Rezerwat przyrody Łabunie', 'Rezerwat przyrody Łęg Dębowy koło Janowa Podlaskiego',
    'Rezerwat przyrody Łęg na Kępie w Puławach', 'Rezerwat przyrody Machnowska Góra', 'Rezerwat przyrody Magazyn',
    'Rezerwat przyrody Małoziemce', 'Rezerwat przyrody Marynopole', 'Rezerwat przyrody Mięćmierz',
    'Rezerwat przyrody Nad Tanwią', 'Rezerwat przyrody Natalin', 'Rezerwat przyrody Nowiny',
    'Rezerwat przyrody Obary', 'Rezerwat przyrody Olszanka (woj. lubelskie)', 'Rezerwat przyrody Omelno',
    'Rezerwat przyrody Jezioro Orchowe', 'Rezerwat przyrody Piekiełko koło Tomaszowa Lubelskiego', 'Rezerwat przyrody Piskory',
    'Rezerwat przyrody Podzamcze', 'Rezerwat przyrody Popówka', 'Rezerwat przyrody Przecinka',
    'Rezerwat przyrody Kahiża', 'Rezerwat przyrody Rogów', 'Rezerwat przyrody Roskosz',
    'Rezerwat przyrody Serniawy', 'Rezerwat przyrody Siedliszcze', 'Rezerwat przyrody Skarpa Dobrska',
    'Rezerwat przyrody Skarpa Dobużańska', 'Rezerwat przyrody Skrzypny Ostrów', 'Rezerwat przyrody Sosnowiec',
    'Rezerwat przyrody Starodrzew Sosnowy', 'Rezerwat przyrody Stary Las', 'Rezerwat przyrody Stasin',
    'Rezerwat przyrody Stawska Góra', 'Rezerwat przyrody „Sugry” imienia Janusza Szostakiewicza', 'Rezerwat przyrody Suśle Wzgórza',
    'Rezerwat przyrody Szklarnia', 'Rezerwat przyrody Szum', 'Rezerwat przyrody Szwajcaria Podlaska',
    'Rezerwat przyrody Święty Roch', 'Rezerwat przyrody Topór', 'Rezerwat przyrody Torfowisko przy Jeziorze Czarnym',
    'Rezerwat przyrody Torfowisko Sobowice', 'Rezerwat przyrody Trzy Jeziora', 'Rezerwat przyrody Warzewo',
    'Rezerwat przyrody Wielkie Bagno', 'Rezerwat przyrody Wieprzec', 'Rezerwat przyrody Wierzchowiska',
    'Rezerwat przyrody Wisła pod Zawichostem', 'Rezerwat przyrody Wodny Dół', 'Rezerwat przyrody Wolwinów',
    'Rezerwat przyrody Wygon Grabowiecki', 'Rezerwat przyrody Zakrzów', 'Rezerwat przyrody Zarośle',
    'Rezerwat przyrody Żmudź', 'Rezerwat przyrody Żółwiowe Błota',
]
pytanie(
    "Rezerwat", "Podaj rezerwat przyrody w województwie lubelskim.", "Region na co dzień",
    "rezerwaty",
    zrodlo="Kategoria Wikipedii: rezerwaty przyrody w województwie lubelskim (bez obszarów ochrony ścisłej "
           "parków narodowych). Wagi: wyświetlenia artykułów.",
)

# Nazwy gatunków ujednolicone do tego, co wpisuje gracz ("jeleń", nie "jeleń szlachetny"). Pominięte
# gatunki morskie, górskie (kozica, świstak, żbik) i niewystępujące w regionie (żubr, muflon).
pytanie(
    "Dziki ssak", "Podaj dzikiego ssaka żyjącego na Lubelszczyźnie.", "Region na co dzień", [
        o("Jeleń", "Jeleń szlachetny", "Jeleń szlachetny", "Jeleń europejski"),
        o("Sarna", "Sarna europejska", "Sarna europejska"),
        o("Dzik", "Dzik euroazjatycki", "Dzik euroazjatycki"),
        o("Łoś", "Łoś euroazjatycki", "Łoś euroazjatycki"),
        o("Daniel", "Daniel zwyczajny", "Daniel zwyczajny"),
        o("Wilk", "Wilk szary", "Wilk szary"),
        o("Lis", "Lis rudy", "Lis rudy"),
        o("Ryś", "Ryś euroazjatycki", "Ryś euroazjatycki"),
        o("Niedźwiedź", "Niedźwiedź brunatny", "Niedźwiedź brunatny", x=0.3),  # tylko zabłąkane osobniki
        o("Szakal złocisty", None, "Szakal"),
        o("Jenot", "Jenot azjatycki", "Jenot azjatycki"),
        o("Borsuk", "Borsuk europejski", "Borsuk europejski"),
        o("Wydra", "Wydra europejska", "Wydra europejska"),
        o("Kuna", ("Kuna leśna", "Kuna domowa"), "Kuna leśna", "Kuna domowa", "Kuna kamionka"),
        o("Tchórz", "Tchórz zwyczajny", "Tchórz zwyczajny", "Tchórz stepowy"),
        o("Łasica", "Łasica pospolita", "Łasica pospolita"),
        o("Gronostaj", "Gronostaj europejski"),
        o("Norka amerykańska", None, "Norka"),
        o("Bóbr", "Bóbr europejski", "Bóbr europejski"),
        o("Piżmak", "Piżmak amerykański", "Piżmak amerykański"),
        o("Zając", "Zając szarak", "Zając szarak", "Szarak"),
        o("Wiewiórka", "Wiewiórka pospolita", "Wiewiórka pospolita", "Wiewiórka ruda"),
        o("Jeż", ("Jeż wschodni", "Jeż zachodni"), "Jeż wschodni", "Jeż zachodni", "Jeż europejski"),
        o("Kret", "Kret europejski", "Kret europejski"),
        o("Ryjówka", ("Ryjówka aksamitna", "Ryjówka malutka"), "Ryjówka aksamitna", "Ryjówka malutka"),
        o("Rzęsorek", "Rzęsorek rzeczek", "Rzęsorek rzeczek", "Rzęsorek mniejszy"),
        o("Zębiełek", "Zębiełek karliczek", "Zębiełek karliczek", "Zębiełek białawy"),
        o("Nietoperz", "Nietoperze", "Nietoperze"),
        o("Nocek", ("Nocek duży", "Nocek rudy", "Nocek Natterera"), "Nocek duży", "Nocek rudy", "Nocek Natterera",
          "Nocek łydkowłosy", "Nocek wąsatek", "Nocek Brandta"),
        o("Mroczek", ("Mroczek późny", "Mroczek posrebrzany"), "Mroczek późny", "Mroczek posrebrzany", "Mroczek pozłocisty"),
        o("Karlik", ("Karlik malutki", "Karlik większy"), "Karlik malutki", "Karlik większy", "Karlik drobny"),
        o("Gacek", ("Gacek brunatny", "Gacek szary"), "Gacek brunatny", "Gacek szary", "Gacek wielkouch"),
        o("Borowiec", "Borowiec wielki", "Borowiec wielki", "Borowiaczek"),
        o("Mopek", "Mopek zachodni", "Mopek zachodni"),
        o("Suseł perełkowany", None, "Suseł", "Suseł perełkowy"),
        o("Chomik europejski", None, "Chomik"),
        o("Popielica", "Popielica szara", "Popielica szara"),
        o("Orzesznica", "Orzesznica leszczynowa", "Orzesznica leszczynowa"),
        o("Koszatka", "Koszatka leśna", "Koszatka leśna"),
        o("Smużka", "Smużka leśna", "Smużka leśna", "Smużka stepowa"),
        o("Badylarka", "Badylarka pospolita", "Badylarka pospolita"),
        o("Mysz", ("Mysz domowa", "Mysz polna", "Mysz leśna"), "Mysz domowa", "Mysz polna", "Mysz leśna",
          "Mysz zaroślowa", "Mysz wschodnia"),
        o("Szczur", ("Szczur wędrowny", "Szczur śniady"), "Szczur wędrowny", "Szczur śniady"),
        o("Nornica ruda", None, "Nornica"),
        o("Nornik", ("Nornik zwyczajny", "Nornik północny"), "Nornik zwyczajny", "Nornik północny", "Nornik polny",
          "Nornik bury", "Nornik podziemny"),
        o("Karczownik", "Karczownik ziemnowodny", "Karczownik ziemnowodny", "Szczur wodny"),
    ],
    zrodlo="Wikipedia: Ssaki Polski (lista gatunków dziko żyjących), bez gatunków morskich, wysokogórskich "
           "i niewystępujących w regionie; gatunki bliskie połączone w odpowiedzi takie, jakie wpisują gracze. "
           "Wagi: wyświetlenia artykułów.",
)

# `dane`: udział gatunku w powierzchni lasów województwa lubelskiego w 2025 r. (GUS, BDL: Lasy wg składu
# gatunkowego drzewostanów). Gatunki z grup "pozostałe liściaste" (2,7%) i "pozostałe iglaste" (0,9%)
# dostają po równo udział swojej grupy.
_LISC, _IGL = 2.7 / 10, 0.9 / 5
pytanie(
    "Drzewo", "Podaj gatunek drzewa rosnący w lasach Lubelszczyzny.", "Region na co dzień", [
        o("Sosna", "Sosna zwyczajna", "Sosna zwyczajna", dane=53.5),
        o("Dąb", ("Dąb szypułkowy", "Dąb bezszypułkowy"), "Dąb szypułkowy", "Dąb bezszypułkowy", "Dąb czerwony", dane=14.5),
        o("Brzoza", "Brzoza brodawkowata", "Brzoza brodawkowata", "Brzoza omszona", dane=8.3),
        o("Olcha", "Olsza czarna", "Olsza", "Olcha czarna", "Olsza czarna", dane=7.7),
        o("Grab", "Grab zwyczajny", "Grab pospolity", dane=4.8),
        o("Buk", "Buk zwyczajny", "Buk zwyczajny", dane=3.3),
        o("Osika", "Topola osika", "Topola osika", dane=2.2),
        o("Jodła", "Jodła pospolita", "Jodła pospolita", dane=1.2),
        o("Świerk", "Świerk pospolity", "Świerk pospolity", dane=0.8),
        o("Topola", "Topola czarna", "Topola czarna", "Topola biała", dane=0.2),
        o("Jesion", "Jesion wyniosły", "Jesion wyniosły", dane=_LISC),
        o("Klon", "Klon zwyczajny", "Klon zwyczajny", dane=_LISC),
        o("Jawor", "Klon jawor", "Klon jawor", dane=_LISC),
        o("Lipa", "Lipa drobnolistna", "Lipa drobnolistna", "Lipa szerokolistna", dane=_LISC),
        o("Wiąz", "Wiąz pospolity", "Wiąz pospolity", "Wiąz szypułkowy", dane=_LISC),
        o("Wierzba", "Wierzba biała", "Wierzba biała", dane=_LISC),
        o("Robinia akacjowa", None, "Akacja", "Robinia", dane=_LISC),
        o("Czereśnia ptasia", "Wiśnia ptasia", "Czereśnia", "Trześnia", "Wiśnia ptasia", dane=_LISC),
        o("Jarząb pospolity", None, "Jarzębina", "Jarząb", dane=_LISC),
        o("Grusza", "Grusza pospolita", "Grusza pospolita", "Dzika grusza", dane=_LISC),
        o("Modrzew", "Modrzew europejski", "Modrzew europejski", "Modrzew polski", dane=_IGL),
        o("Daglezja", "Daglezja zielona", "Daglezja zielona", dane=_IGL),
        o("Sosna wejmutka", None, "Wejmutka", dane=_IGL),
        o("Cis", "Cis pospolity", "Cis pospolity", dane=_IGL),
        o("Jałowiec", "Jałowiec pospolity", "Jałowiec pospolity", dane=_IGL),
    ],
    wagi="mieszane",
    zrodlo="GUS, Bank Danych Lokalnych: lasy według składu gatunkowego drzewostanów, województwo lubelskie, "
           "2025 r. Wagi: udział gatunku w lasach i wyświetlenia artykułów.",
)

pytanie(
    "Przejście graniczne",
    "Podaj przejście graniczne w województwie lubelskim (miejscowość po polskiej stronie).",
    "Region na co dzień", [
        o("Dorohusk", ("Przejście graniczne Dorohusk-Jagodzin (drogowe)", "Przejście graniczne Dorohusk-Jagodzin (kolejowe)"),
          "Dorohusk-Jagodzin", "Dorohusk – Jagodzin", "Jagodzin"),
        o("Terespol", ("Przejście graniczne Terespol-Brześć (drogowe)", "Przejście graniczne Terespol-Brześć (kolejowe)"),
          "Terespol-Brześć", "Terespol – Brześć", "Brześć"),
        o("Hrebenne", ("Przejście graniczne Hrebenne-Rawa Ruska (drogowe)", "Przejście graniczne Hrebenne-Rawa Ruska (kolejowe)"),
          "Hrebenne-Rawa Ruska", "Hrebenne – Rawa Ruska", "Rawa Ruska"),
        o("Zosin", "Przejście graniczne Zosin-Uściług", "Zosin-Uściług", "Zosin – Uściług", "Uściług"),
        o("Dołhobyczów", "Przejście graniczne Dołhobyczów-Uhrynów", "Dołhobyczów-Uhrynów", "Dołhobyczów – Uhrynów", "Uhrynów"),
        o("Sławatycze", "Przejście graniczne Sławatycze-Domaczewo", "Sławatycze-Domaczewo", "Sławatycze – Domaczewo",
          "Domaczewo"),
        o("Kukuryki", "Przejście graniczne Kukuryki-Kozłowiczy", "Kukuryki-Kozłowiczy", "Kukuryki – Kozłowicze",
          "Koroszczyn"),
        o("Hrubieszów", "Przejście graniczne Hrubieszów-Włodzimierz Wołyński", "Hrubieszów-Włodzimierz",
          "Hrubieszów – Włodzimierz Wołyński", "Włodzimierz Wołyński"),
        o("Werchrata", "Przejście graniczne Werchrata-Rawa Ruska", "Werchrata-Rawa Ruska"),
        o("Zbereże", "Przejście graniczne Zbereże-Adamczuki", "Zbereże-Adamczuki", "Adamczuki"),
    ],
    zrodlo="Wikipedia: polskie przejścia graniczne z Ukrainą i z Białorusią (drogowe, kolejowe i rzeczne) "
           "leżące w województwie lubelskim. Wagi: wyświetlenia artykułów.",
)

# ------------------------------------------------------------------ wycofane pytania
# Zostają w bazie (z historią zgłoszeń), ale trafiają do archiwum i nie są losowane do gry.
# Import nie tworzy ich w nowej bazie, tylko archiwizuje istniejące.
WYCOFANE = [
    ("Miejscowość", "Podaj miejscowość w województwie lubelskim (miasto lub wieś)."),
    ("Zwierzę", "Podaj zwierzę żyjące w Poleskim lub Roztoczańskim Parku Narodowym."),
    ("Atrakcja", "Podaj zabytek, muzeum lub miejsce warte odwiedzenia w Lublinie."),
    ("Osoba", "Podaj osobę związaną z Lubelszczyzną (urodzoną tu, mieszkającą lub tworzącą)."),
    ("Wydarzenie", "Podaj wydarzenie z historii Lubelszczyzny."),
    ("Kościół", "Podaj kościół lub sanktuarium z województwa lubelskiego."),
    ("Kultura", "Podaj teatr lub instytucję kultury z Lublina."),
    ("Roślina", "Podaj roślinę lub drzewo typowe dla Roztocza albo Polesia."),
    ("Roztocze", "Podaj miejscowość lub miejsce na Roztoczu."),
]

# ------------------------------------------------------------------ pytania w ankiecie (prototypy)
# Bez listy odpowiedzi: odpowiedzi zbiera ankieta, a moderator zatwierdza je w panelu.
ANKIETA = [
    ("Gmina wiejska", "Podaj gminę wiejską z województwa lubelskiego."),
    ("Osiedle", "Podaj osiedle lub dzielnicę Lublina."),
    ("Ulica", "Podaj ulicę w Lublinie."),
    ("Weekend", "Podaj miejsce w województwie lubelskim, do którego warto pojechać na weekend."),
    ("Muzyka", "Podaj wykonawcę lub zespół muzyczny związany z Lubelszczyzną."),
    ("Pisarz", "Podaj pisarza lub poetę związanego z Lubelszczyzną."),
    ("Szlak", "Podaj szlak, trasę lub ścieżkę turystyczną w województwie lubelskim."),
    ("Lokalny produkt", "Podaj lokalną markę żywności z Lubelszczyzny."),
]

"""Testy symulatora. Uruchom po każdej zmianie:  python test_cache.py
(działa też z pytest). Testy sprawdzają luki na przykładach, które da się policzyć ręcznie."""
import math
import sys
import time

from cache_sym import Hierarchia, PoziomCache, rozmiesc, slad_ijk, slad_ikj, slad_kafelki, symuluj

PAR_MALY = {"linia_B": 64, "poziomy": [{"nazwa": "L1", "rozmiar_B": 32 * 1024, "drog": 8},
                                       {"nazwa": "L2", "rozmiar_B": 256 * 1024, "drog": 4}]}


def test_bezposrednie_odwzorowanie():
    # 4 linie, 1 droga: linie 0 i 4 trafiają do zestawu 0 i wypychają się nawzajem
    p = PoziomCache("X", 4 * 64, 1)
    wyniki = [p.dostep(l) for l in [0, 4, 0, 1, 1]]
    assert wyniki == [False, False, False, False, True], wyniki
    assert (p.trafienia, p.chybienia) == (1, 4)


def test_lru():
    # 2 zestawy po 2 drogi: linie 0, 2, 4, 6 trafiają do zestawu 0
    p = PoziomCache("X", 4 * 64, 2)
    assert p.zestawow == 2
    wyniki = [p.dostep(l) for l in [0, 2, 0, 4, 2, 0]]
    # 0 C, 2 C, 0 T (0 najświeższa), 4 C wyrzuca 2 (najdawniej użytą), 2 C wyrzuca 0, 0 C
    assert wyniki == [False, False, True, False, False, False], wyniki
    p2 = PoziomCache("X", 4 * 64, 2)
    wyniki = [p2.dostep(l) for l in [0, 2, 4, 0]]
    # 4 wyrzuca 0 (najdawniej użytą), więc ostatni dostęp do 0 chybia
    assert wyniki == [False, False, False, False], wyniki


def test_hierarchia_przejscie_po_kolei():
    h = Hierarchia([PoziomCache("L1", 1024, 2), PoziomCache("L2", 4096, 4)])
    for a in range(0, 64 * 8, 8):          # 64 liczby double = 8 linii
        h.dostep(a)
    s = h.statystyki()
    assert s["dostepow"] == 64
    assert (s["L1_trafienia"], s["L1_chybienia"]) == (56, 8), s
    assert (s["L2_trafienia"], s["L2_chybienia"], s["z_pamieci"]) == (0, 8, 8), s
    for a in range(0, 64 * 8, 8):          # drugie przejście: 8 linii mieści się w L1 (16 linii)
        h.dostep(a)
    s = h.statystyki()
    assert (s["L1_chybienia"], s["z_pamieci"]) == (8, 8), s


def test_hierarchia_L2_trafia():
    # L1 ma 2 linie (1 zestaw, 2 drogi), L2 większe: trzecia linia wypycha pierwszą z L1, ale nie z L2
    h = Hierarchia([PoziomCache("L1", 128, 2), PoziomCache("L2", 1024, 4)])
    for a in [0, 64, 128, 0]:
        h.dostep(a)
    s = h.statystyki()
    assert (s["L1_chybienia"], s["L2_trafienia"], s["z_pamieci"]) == (4, 1, 3), s


def test_hierarchia_trafienie_L1_nie_pyta_L2():
    # dostęp, który trafił w L1, nie dociera do L2: L2 nie liczy go ani jako trafienia, ani chybienia
    h = Hierarchia([PoziomCache("L1", 128, 2), PoziomCache("L2", 1024, 4)])
    for a in [0, 64, 0, 64, 0]:
        h.dostep(a)
    s = h.statystyki()
    assert (s["L1_trafienia"], s["L1_chybienia"]) == (3, 2), s
    assert (s["L2_trafienia"], s["L2_chybienia"], s["z_pamieci"]) == (0, 2, 2), s


def _zbierz(f, *arg):
    adresy = []
    f(adresy.append, *arg)
    return adresy


def test_liczba_dostepow():
    N, el = 12, 8
    A, B, C = rozmiesc(N, el)
    assert len(_zbierz(slad_ijk, N, el, A, B, C, range(N))) == 2 * N ** 3 + N ** 2
    assert len(_zbierz(slad_ikj, N, el, A, B, C, range(N))) == 2 * N ** 3 + N ** 2
    # w kafelkach A[i,k] jest czytane raz na każdy blok jj, czyli ceil(N/T) razy
    assert len(_zbierz(slad_kafelki, N, el, A, B, C, range(math.ceil(N / 5)), 5)) == 2 * N ** 3 + N ** 2 * math.ceil(N / 5)


def test_adresy_w_zakresie():
    N, el = 7, 4
    A, B, C = rozmiesc(N, el)
    for f, arg in [(slad_ijk, ()), (slad_ikj, ()), (slad_kafelki, (3,))]:
        zewn = range(math.ceil(N / 3)) if f is slad_kafelki else range(N)
        adresy = _zbierz(f, N, el, A, B, C, zewn, *arg)
        for baza in (A, B, C):
            w = [a for a in adresy if baza <= a < baza + N * N * el]
            assert len(set(w)) == N * N, (f.__name__, len(set(w)))   # każdy element dokładnie raz osiągnięty
            assert all((a - baza) % el == 0 for a in w)


def test_kafelki_T_rowne_N_to_ikj():
    N, el = 10, 8
    A, B, C = rozmiesc(N, el)
    assert _zbierz(slad_kafelki, N, el, A, B, C, range(1), N) == _zbierz(slad_ikj, N, el, A, B, C, range(N))


def test_ikj_kolejnosc():
    # N = 3: i=0,k=0: A[0,0], potem dla j = 0..2: B[0,j], C[0,j]; i=0,k=1: A[0,1], B[1,0] (= B + N), C[0,0], ...
    N, el = 3, 1
    A, B, C = rozmiesc(N, el)
    a = _zbierz(slad_ikj, N, el, A, B, C, range(N))
    assert a[:7] == [A, B, C, B + 1, C + 1, B + 2, C + 2], [x - min(A, B, C) for x in a[:7]]
    assert a[7:10] == [A + 1, B + N, C], "drugi obrót pętli po k: A[0,1], B[1,0], C[0,0]"
    assert a[21:24] == [A + N, B, C + N], "drugi wiersz: A[1,0], B[0,0], C[1,0]"


def test_kafelki_kolejnosc_blokow():
    # N = 4, T = 2: pierwszy blok (ii=0, kk=0, jj=0) to 4 pary (i,k) po 1 + 2*2 dostępów = 20 dostępów;
    # następny blok to (kk=0, jj=2): znów A[0,0], ale B[0,2] i C[0,2] (pętla po jj jest wewnątrz pętli po kk)
    N, el = 4, 1
    A, B, C = rozmiesc(N, el)
    a = _zbierz(slad_kafelki, N, el, A, B, C, range(1), 2)
    assert a[20:23] == [A, B + 2, C + 2], [x - min(A, B, C) for x in a[20:23]]


def test_probkowanie_kafelki_niepelny_blok():
    # N = 40, T = 16: bloki mają 16, 16 i 8 wierszy. Liczba dostępów z próbkowania (po przeskalowaniu)
    # musi być taka sama jak w pełnym śladzie: skala liczy wiersze, a nie bloki.
    pelny = symuluj(PAR_MALY, "kafelki16", 40, 8)
    prob = symuluj(PAR_MALY, "kafelki16", 40, 8, rozgrzewka=1, pomiar=1)
    assert pelny["dostepow"] == 2 * 40 ** 3 + 40 ** 2 * 3
    assert abs(prob["dostepow"] - pelny["dostepow"]) < 1e-6 * pelny["dostepow"], (prob["dostepow"], pelny["dostepow"])


def test_adresy_zmierzone():
    # rozmieszczenie z podanych adresów: ślad zaczyna się od A[0,0] pod podanym adresem
    N, el = 8, 8
    A, B, C = rozmiesc(N, el, adresy=(0x1000, 0x5010, 0x9020))
    assert (A, B, C) == (0x1000, 0x5010, 0x9020)
    s1 = symuluj(PAR_MALY, "ikj", N, el, adresy=(0x1000, 0x5010, 0x9020))
    assert s1["dostepow"] == 2 * N ** 3 + N ** 2 and s1["adresy"] == "zmierzone"


def test_kafelki_kolejnosc_w_bloku():
    # N = 4, T = 2: pierwsze dostępy to blok (ii=0, kk=0, jj=0): i=0, k=0: A[0,0], B[0,0], C[0,0], B[0,1], C[0,1]
    N, el = 4, 1
    A, B, C = rozmiesc(N, el)
    a = _zbierz(slad_kafelki, N, el, A, B, C, range(1), 2)
    assert a[:5] == [A, B, C, B + 1, C + 1], [x - min(A, B, C) for x in a[:5]]
    assert a[5] == A + 1          # i=0, k=1: A[0,1]


def test_probkowanie_a_pelny_slad():
    # N = 96, double: B ma 72 KiB, czyli nie mieści się w L1 (32 KiB), a mieści w L2 (256 KiB).
    # Chybienia L1 to stan ustalony: próbkowanie po rozgrzaniu daje prawie to samo co pełny ślad.
    # Chybienia L2 to tu prawie wyłącznie chybienia na zimno (pierwsze wczytanie linii), a próbkowanie
    # pomija te dla macierzy B, która po rozgrzaniu już jest w L2: różnica to ok. N*N*8/64 linii.
    N, el = 96, 8
    for w in ["naiwny", "ikj"]:
        pelny = symuluj(PAR_MALY, w, N, el)
        prob = symuluj(PAR_MALY, w, N, el, rozgrzewka=2, pomiar=4)
        assert abs(prob["L1_chybienia"] - pelny["L1_chybienia"]) / pelny["L1_chybienia"] < 0.02, (w, pelny, prob)
        zimne_B = N * N * el / 64
        assert abs((pelny["L2_chybienia"] - prob["L2_chybienia"]) - zimne_B) < 0.05 * zimne_B, (w, pelny, prob)


def test_przypadek_konfliktowy():
    # W2: przy N = 512 (double) kolumna B wpada w niewiele zestawów L1 i L2, przy N = 500 nie.
    # Pętla naiwna musi mieć przy 512 wyraźnie więcej chybień L2 na dostęp niż przy 500.
    s500 = symuluj(PAR_MALY, "naiwny", 500, 8, rozgrzewka=1, pomiar=1)
    s512 = symuluj(PAR_MALY, "naiwny", 512, 8, rozgrzewka=1, pomiar=1)
    assert s512["L2_chybien_globalnie"] > 2 * s500["L2_chybien_globalnie"], (s500, s512)


def test_przewidywany_czas():
    from cache_sym import przewidywany_czas
    s = {"L1_trafienia": 1000, "L2_trafienia": 100, "z_pamieci": 10}
    t = przewidywany_czas(s, {"L1": 1.0, "L2": 4.0, "pamiec": 80.0}, ["L1", "L2"])
    assert abs(t - (1000 * 1 + 100 * 4 + 10 * 80) * 1e-9) < 1e-15, t


def test_szybkosc():
    # nie test poprawności: ile dostępów na sekundę liczy Twój symulator
    h = Hierarchia([PoziomCache("L1", 32 * 1024, 8), PoziomCache("L2", 256 * 1024, 4)])
    N, el = 128, 8
    A, B, C = rozmiesc(N, el)
    t = time.perf_counter()
    slad_ijk(h.dostep, N, el, A, B, C, range(16))
    dt = time.perf_counter() - t
    print(f"    szybkość: {h.dostepow / dt / 1e6:.2f} mln dostępów/s (pętla naiwna, N = {N})")


if __name__ == "__main__":
    testy = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    bledy = 0
    for nazwa, f in testy:
        try:
            f()
            print(f"OK    {nazwa}")
        except NotImplementedError as e:
            print(f"LUKA  {nazwa}: {e}")
            bledy += 1
        except AssertionError as e:
            print(f"BŁĄD  {nazwa}: {e}")
            bledy += 1
    print("wszystkie testy przechodzą" if not bledy else f"{bledy} z {len(testy)} nie przechodzi")
    sys.exit(1 if bledy else 0)

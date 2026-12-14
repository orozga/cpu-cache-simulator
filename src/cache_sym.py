"""Symulator pamięci podręcznej (cache) do projektu A2.

Model:
- każdy poziom (L1, L2, ewentualnie L3) jest zbiorczo-skojarzeniowy (set-associative) z polityką LRU
  (przy chybieniu wyrzucamy linię, której najdłużej nikt nie używał);
- wszystkie poziomy mają tę samą długość linii (zwykle 64 B);
- dostęp idzie od L1 w dół; przy chybieniu linia trafia do każdego poziomu, który ją sprawdzał
  (żaden poziom nie usuwa linii z innego: to uproszczenie, prawdziwe procesory bywają inne);
- odczyt i zapis liczą się tak samo (zapis z alokacją linii); nie liczymy ruchu przy wyrzucaniu
  zmienionych linii z powrotem do pamięci (write-back);
- nie ma prefetchera ani instrukcji wektorowych: to właśnie jest pytanie projektu, czego model nie widzi.
"""
import math


class PoziomCache:
    """Jeden poziom pamięci podręcznej: rozmiar_B bajtów, `drog` linii w każdym zestawie (set)."""

    def __init__(self, nazwa, rozmiar_B, drog, linia_B=64):
        assert rozmiar_B % (drog * linia_B) == 0, f"{nazwa}: rozmiar nie dzieli się na drogi i linie"
        self.nazwa = nazwa
        self.rozmiar_B = rozmiar_B
        self.drog = drog
        self.linia_B = linia_B
        self.zestawow = rozmiar_B // (drog * linia_B)
        # zestawy[s] = lista znaczników (tagów) linii obecnych w zestawie s,
        # uporządkowana od najdawniej do najświeżej użytej (na końcu najświeższa)
        self.zestawy = [[] for _ in range(self.zestawow)]
        self.trafienia = 0
        self.chybienia = 0

    def dostep(self, linia):
        """Dostęp do linii o numerze `linia` (= adres // linia_B). Zwraca True przy trafieniu."""
        # TODO: 1. numer zestawu i znacznik z numeru linii (linia = znacznik * zestawow + numer zestawu)
        # TODO: 2. trafienie: znacznik jest w zestawie -> przesuń go na koniec listy (najświeżej użyty),
        # TODO:    zwiększ self.trafienia, zwróć True
        # TODO: 3. chybienie: jeśli zestaw ma już `drog` linii, usuń najdawniej użytą (pierwszą);
        # TODO:    dopisz znacznik na końcu, zwiększ self.chybienia, zwróć False
        raise NotImplementedError("LUKA: PoziomCache.dostep")

    def zeruj_liczniki(self):
        self.trafienia = self.chybienia = 0

    def __repr__(self):
        return (f"{self.nazwa}: {self.rozmiar_B // 1024} KiB, {self.drog} dróg, {self.zestawow} zestawów, "
                f"linia {self.linia_B} B")


class Hierarchia:
    """Poziomy od najbliższego procesorowi (L1) do najdalszego; za ostatnim jest pamięć główna (DRAM)."""

    def __init__(self, poziomy):
        self.poziomy = poziomy
        self.linia_B = poziomy[0].linia_B
        assert all(p.linia_B == self.linia_B for p in poziomy), "różne długości linii nie są obsługiwane"
        self.dostepow = 0
        self.z_pamieci = 0       # dostępy, które chybiły na wszystkich poziomach
        self._ostatnia = None    # numer ostatnio użytej linii (patrz dostep)

    def dostep(self, adres):
        """Jeden odczyt albo zapis pod adresem `adres` (w bajtach)."""
        linia = adres // self.linia_B
        self.dostepow += 1
        # Skrót, który nie zmienia wyniku: linia użyta przed chwilą jest w L1 najświeższa w swoim
        # zestawie, więc kolejny dostęp do niej to na pewno trafienie i kolejność LRU się nie zmienia.
        # Przy przechodzeniu tablicy po kolei (8 liczb double w linii) oszczędza to 7 z 8 wywołań.
        if linia == self._ostatnia:
            self.poziomy[0].trafienia += 1
            return
        self._ostatnia = linia
        # TODO: pytaj kolejne poziomy (metoda dostep poziomu); pierwsze trafienie kończy dostęp.
        # TODO: Jeśli żaden poziom nie trafił, dane przyszły z pamięci głównej: zwiększ self.z_pamieci.
        raise NotImplementedError("LUKA: Hierarchia.dostep")

    def zeruj_liczniki(self):
        self.dostepow = self.z_pamieci = 0
        for p in self.poziomy:
            p.zeruj_liczniki()

    def statystyki(self, skala=1.0):
        """Liczniki (przemnożone przez `skala` przy próbkowaniu) i współczynniki chybień."""
        s = {"dostepow": self.dostepow * skala, "z_pamieci": self.z_pamieci * skala}
        for p in self.poziomy:
            n = p.trafienia + p.chybienia
            s[f"{p.nazwa}_trafienia"] = p.trafienia * skala
            s[f"{p.nazwa}_chybienia"] = p.chybienia * skala
            # współczynnik lokalny: chybienia / dostępy, które dotarły do tego poziomu
            s[f"{p.nazwa}_chybien_lokalnie"] = p.chybienia / n if n else float("nan")
            # współczynnik globalny: chybienia / wszystkie dostępy programu
            s[f"{p.nazwa}_chybien_globalnie"] = p.chybienia / self.dostepow if self.dostepow else float("nan")
        return s


def hierarchia_z_parametrow(par):
    """par: słownik z pliku parametrów procesora (parametry.json)."""
    return Hierarchia([PoziomCache(p["nazwa"], p["rozmiar_B"], p["drog"], par.get("linia_B", 64))
                       for p in par["poziomy"]])


# ---------------------------------------------------------------------------
# Rozmieszczenie macierzy w pamięci i ślady adresów
# ---------------------------------------------------------------------------

def rozmiesc(N, el, wyrownanie=4096, przesuniecie=16, adresy=None):
    """Adresy początków A, B, C (każda N x N liczb po `el` bajtów, wierszami).

    adresy=(A, B, C): prawdziwe adresy z Twojego programu (petle.cpp wypisuje je w linii ADRESY;...).
    To jest pewniejsze niż założenie poniżej, bo rozmieszczenie zależy od systemu i jego ustawień.

    Bez adresów: założenie jak dla dużych tablic w glibc w Linuksie (malloc przez mmap): każda tablica
    zaczyna się `przesuniecie` bajtów za początkiem strony, a tablice leżą jedna za drugą. W Windows
    i macOS, a czasem i w Linuksie (małe tablice, inne ustawienia malloc), jest inaczej. Dla pętli
    naiwnej i i-k-j prawie nie ma to znaczenia (liczy się długość wiersza N * el); dla kafelków przy N
    będącym potęgą dwójki zmienia współczynnik chybień L1 o kilkadziesiąt procent swojej wartości.
    """
    if adresy is not None:
        A, B, C = (int(a) for a in adresy)
        rozm = N * N * el
        pary = sorted([A, B, C])
        assert pary[1] - pary[0] >= rozm and pary[2] - pary[1] >= rozm, "podane tablice nachodzą na siebie"
        return [A, B, C]
    bazy, adres = [], 0x10_0000_0000
    for _ in range(3):
        bazy.append(adres + przesuniecie)
        adres += math.ceil((N * N * el + przesuniecie) / wyrownanie) * wyrownanie
    return bazy


def slad_ijk(d, N, el, A, B, C, zewn):
    """Pętla naiwna i-j-k: s = suma po k A[i,k] * B[k,j]; potem C[i,j] = s.

    d: funkcja dostępu (Hierarchia.dostep), zewn: numery i do przejścia (pętla zewnętrzna).
    """
    wiersz = N * el
    for i in zewn:
        a0 = A + i * wiersz
        c0 = C + i * wiersz
        for j in range(N):
            b = B + j * el
            for k in range(N):
                d(a0 + k * el)        # A[i,k]
                d(b + k * wiersz)     # B[k,j]
            d(c0 + j * el)            # C[i,j] = s


def slad_ikj(d, N, el, A, B, C, zewn):
    """Pętla i-k-j: a = A[i,k]; potem dla każdego j: C[i,j] += a * B[k,j].

    C przed pętlą jest wyzerowane (to osobne przejście, którego tu nie liczymy).
    Odczyt i zapis C[i,j] w jednym obrocie liczymy jako jeden dostęp (ta sama linia, zaraz po sobie).
    """
    # TODO: wzoruj się na slad_ijk; kolejność dostępów: A[i,k] raz na obrót pętli po k,
    # TODO: potem w pętli po j: B[k,j], C[i,j]
    raise NotImplementedError("LUKA: slad_ikj")


def slad_kafelki(d, N, el, A, B, C, zewn, T):
    """Kafelki T x T: pętle po blokach ii, kk, jj, a w środku i-k-j na kawałkach.

    zewn: numery bloków wierszy (ii = 0 .. ceil(N/T)-1). Kolejność pętli musi być taka jak w kodzie,
    który mierzysz (sprawdź swój mnoz_kafelki z lab 1 albo petle.cpp).
    """
    # TODO: pętle: for ii in zewn, for kk (co T), for jj (co T), for i w bloku ii, for k w bloku kk,
    # TODO: d(A[i,k]), for j w bloku jj: d(B[k,j]), d(C[i,j]). Pamiętaj o końcówce, gdy N nie dzieli się przez T.
    # TODO: Test: dla T = N ślad musi być identyczny jak slad_ikj.
    raise NotImplementedError("LUKA: slad_kafelki")


def wariant(nazwa):
    """'naiwny' (i-j-k), 'ikj' albo 'kafelki<T>', np. 'kafelki32'.

    Zwraca (funkcja śladu bez parametru T, liczba iteracji pętli zewnętrznej dla danego N,
    liczba wierszy macierzy liczonych w iteracji zewnętrznej nr z)."""
    if nazwa in ("naiwny", "ijk"):
        return slad_ijk, (lambda N: N), (lambda N, z: 1)
    if nazwa == "ikj":
        return slad_ikj, (lambda N: N), (lambda N, z: 1)
    if nazwa.startswith("kafelki"):
        T = int(nazwa[len("kafelki"):])
        return ((lambda d, N, el, A, B, C, zewn: slad_kafelki(d, N, el, A, B, C, zewn, T)),
                (lambda N: math.ceil(N / T)),
                (lambda N, z: min(T, N - z * T)))      # ostatni blok bywa niepełny
    raise ValueError(f"nieznany wariant: {nazwa}")


def symuluj(par, nazwa, N, el, rozgrzewka=None, pomiar=None, adresy=None):
    """Symulacja jednego wariantu pętli dla jednego N.

    rozgrzewka=None, pomiar=None: pełny ślad (wszystkie iteracje pętli zewnętrznej, z chybieniami
    na zimno). Inaczej próbkowanie: `rozgrzewka` iteracji pętli zewnętrznej bez liczenia, potem
    `pomiar` iteracji z liczeniem, od środka zakresu; liczniki mnożone przez
    (wszystkie wiersze macierzy / wiersze policzone w pomiarze). W kafelkach iteracja zewnętrzna to
    blok T wierszy, a ostatni blok jest niepełny, gdy N nie dzieli się przez T: dlatego skala liczy
    wiersze, a nie bloki. Uzasadnienie próbkowania (i jego sprawdzenie na małym N) należy do Ciebie.
    adresy=(A, B, C): prawdziwe adresy tablic (patrz rozmiesc).
    """
    slad, ile_zewn, wierszy = wariant(nazwa)
    h = hierarchia_z_parametrow(par)
    A, B, C = rozmiesc(N, el, adresy=adresy)
    Z = ile_zewn(N)
    if pomiar is None:
        slad(h.dostep, N, el, A, B, C, range(Z))
        skala = 1.0
    else:
        start = max(Z // 2, rozgrzewka)
        assert start + pomiar <= Z, f"za mało iteracji pętli zewnętrznej ({Z}) na próbkowanie"
        slad(h.dostep, N, el, A, B, C, range(start - rozgrzewka, start))
        h.zeruj_liczniki()
        slad(h.dostep, N, el, A, B, C, range(start, start + pomiar))
        skala = N / sum(wierszy(N, z) for z in range(start, start + pomiar))
    s = h.statystyki(skala)
    s.update({"wariant": nazwa, "N": N, "el": el, "probkowanie": "pelny" if pomiar is None
              else f"{rozgrzewka}+{pomiar}/{Z}", "adresy": "zmierzone" if adresy is not None else "zalozone"})
    return s


def przewidywany_czas(s, opoznienia_ns, nazwy_poziomow):
    """Przewidywany czas [s] z liczników symulacji `s` i opóźnień poziomów.

    opoznienia_ns: słownik {nazwa poziomu: ns, ..., "pamiec": ns}.
    Najprostszy model: każdy dostęp czeka pełne opóźnienie poziomu, z którego przyszły dane,
    a dostępy się nie nakładają. To celowo zbyt prosty model: porównanie z pomiarem pokaże, o ile.
    """
    # TODO: suma po poziomach: trafienia na poziomie * opóźnienie poziomu, plus z_pamieci * opóźnienie pamięci;
    # TODO: wynik w sekundach. Liczniki trafień: s[f"{nazwa}_trafienia"], z pamięci: s["z_pamieci"].
    raise NotImplementedError("LUKA: przewidywany_czas")

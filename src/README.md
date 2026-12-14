# A2: symulator pamięci podręcznej a Twoje pomiary · materiały startowe

**Sprzętowe wspomaganie obliczeń AI** · mini-projekt A2 · zespoły BC, MM+OR, DH

Pytanie projektu: na ile prosty model pamięci podręcznej (cache) tłumaczy czasy mnożenia macierzy zmierzone na Twoim laptopie, i czego nie widzi.

## Co jest w paczce

| Plik | Co robi | Twoja praca |
|---|---|---|
| `cache_sym.py` | symulator: poziom pamięci podręcznej z LRU, hierarchia poziomów, ślady adresów trzech pętli, próbkowanie, model czasu | **5 luk** (`raise NotImplementedError`): `PoziomCache.dostep`, `Hierarchia.dostep`, `slad_ikj`, `slad_kafelki`, `przewidywany_czas` |
| `test_cache.py` | 17 testów luk na przykładach policzalnych ręcznie; na końcu szybkość symulatora | uruchamiasz po każdej zmianie |
| `wykryj_parametry.py` | tworzy `parametry.json` z rozmiarami i liczbą dróg L1 i L2 Twojego procesora (Linux, częściowo macOS) | uzupełniasz opóźnienia i źródła |
| `parametry_przyklad.json` | przykład: laptop z pokazów W2 (i5-7300U) | tylko wzór |
| `symuluj.py` | symulacja wariantów pętli dla wielu N, wynik w `symulacja.csv` | wybierasz N, warianty, próbkowanie |
| `petle.cpp` | te same trzy pętle w C++, z dokładnie taką kolejnością dostępów jak w symulatorze; mediana czasu, linia CSV jak na lab 1 i linia `ADRESY` z adresami tablic | kompilujesz i mierzysz |
| `wykres.py` | wykres przewidywanie–pomiar i tabela „zmierzony / przewidywany” | |

Wymagania: Python 3.9+ z `matplotlib`, kompilator C++ (ten sam co na lab 1).

## Kolejność pracy

1. **Parametry procesora.** `python wykryj_parametry.py` (Linux: z `/sys`; macOS: rozmiary z `sysctl`, liczby dróg z dokumentacji; Windows: wszystko ręcznie, np. z CPU-Z, zakładka *Caches*). Uzupełnij w `parametry.json` pełną nazwę procesora, opóźnienia L1, L2 i pamięci (`opoznienia_ns`) i **źródła**. Opóźnienia możesz zmierzyć skryptem pokazu z W2 (czas dostępu w funkcji rozmiaru zbioru roboczego). Procesor hybrydowy (rdzenie P i E, np. Intel od 12. generacji): rdzenie mają różne L1 i L2; wybierz rdzeń `--cpu` i mierz na nim (Linux: `taskset -c <nr> ./petle ...`).
2. **Luki.** Uzupełnij pięć luk w `cache_sym.py`, aż `python test_cache.py` wypisze „wszystkie testy przechodzą”. Testy sprawdzają LRU na kilku liniach, przejście tablicy po kolei, trafienie w L2 po wypchnięciu z L1 (i to, że trafienie w L1 nie dociera do L2), liczbę i kolejność dostępów każdej pętli, kolejność bloków w kafelkach (dla T = N ślad musi być identyczny jak i-k-j) i przypadek konfliktowy (N = 512 a 500).
3. **Próbkowanie.** Pełny ślad pętli naiwnej dla N = 1024 to ok. 2·10⁹ dostępów; symulator w Pythonie liczy kilka milionów na sekundę (test szybkości na końcu `test_cache.py`), czyli kilka–kilkanaście minut na jeden wariant tylko przy bardzo szybkim kodzie. `symuluj.py` dla N powyżej `--pelny-do` symuluje kilka iteracji pętli zewnętrznej po rozgrzaniu i mnoży liczniki. **Uzasadnienie należy do Ciebie**: porównaj próbkowanie z pełnym śladem dla N, dla którego policzysz oba (test `test_probkowanie_a_pelny_slad` pokazuje, czego próbkowanie nie liczy: chybień na zimno). W kafelkach iteracja zewnętrzna to cały blok T wierszy, więc jedna próbka kosztuje T razy więcej niż w pętli naiwnej; liczniki są skalowane liczbą wierszy (ostatni blok jest niepełny, gdy N nie dzieli się przez T).
4. **Symulacja.** Przykład (double, N i kafelki jak w Twoich parametrach):
   ```
   python symuluj.py parametry.json --el 8 --N 200 500 512 1000 1024 --warianty naiwny ikj kafelki32 kafelki64
   ```
   Czasy na maszynie testowej (Xeon w chmurze, Python 3.13): pętla naiwna przy N = 1024 ok. 1 s na iterację pętli zewnętrznej, kafelki 32 ok. 25 s na blok. Cały zestaw powyżej: kilka minut.
5. **Pomiar.** `g++ -std=c++17 -O3 -march=native petle.cpp -o petle` (float: dodaj `-DTYP=float`; macOS z clang: `-mcpu=native`; MSVC: `cl /O2 /std:c++17 /EHsc petle.cpp`). Najpierw `./petle test`, potem dla każdego wariantu i N, np. `./petle 1024 kafelki 32 >> pomiary.txt`. Program robi rozgrzewkę, mierzy co najmniej 5 razy i co najmniej 2 s, wypisuje medianę. Laptop na zasilaczu, w trybie wydajności, bez innych programów; zapisz to. Jeśli mierzysz własnym `matmul.cpp` z lab 1, sprawdź, czy kolejność pętli jest taka jak w symulatorze.
6. **Adresy tablic.** Symulator domyślnie zakłada rozmieszczenie tablic jak dla dużych tablic w Linuksie (każda 16 bajtów za początkiem strony, jedna za drugą). Twój system może kłaść je inaczej, a `petle.cpp` wypisuje prawdziwe adresy (linia `ADRESY;N;el;A;B;C` w `pomiary.txt`). Powtórz symulację z `--adresy pomiary.txt` (do innego pliku: `--wyjscie symulacja_adresy.csv`) i porównaj. Na maszynie testowej dla pętli naiwnej i i-k-j różnicy nie było, a dla kafelków 32 przy N = 512 współczynnik chybień L1 wyszedł 6,6 % zamiast 8,2 %. Która wersja jest bliżej pomiaru i dlaczego rozmieszczenie ma znaczenie akurat w kafelkach?
7. **Wykres i analiza.** `python wykres.py symulacja.csv pomiary.txt` → `wykres_a2.png` i tabela „zmierzony / przewidywany”.

## Model w `przewidywany_czas` jest celowo za prosty

Każdy dostęp czeka pełne opóźnienie poziomu, z którego przyszły dane, a dostępy się nie nakładają. Na maszynie testowej przewidywanie wyszło **od kilku do kilkudziesięciu razy dłuższe niż pomiar**, różnie dla różnych pętli. To jest punkt wyjścia analizy, nie błąd. Pytania, na które warto odpowiedzieć liczbami:

- Ile kosztuje trafienie w L1, jeśli procesor wykonuje 2–3 odczyty na takt, a kolejne niezależne dostępy się nakładają (przepustowość zamiast opóźnienia)?
- Chybienia, które idą do pamięci po kolei, ogranicza raczej przepustowość pamięci (bajty / GB/s) niż opóźnienie: prefetcher pobiera kolejne linie z wyprzedzeniem. Dla której pętli to ma znaczenie, a dla której nie (pętla naiwna czyta B w kolumnie)?
- Czas liczenia: 2N³ działań przy szczycie jednego rdzenia (lab 1, W2) i instrukcje wektorowe, których symulator nie widzi. Model typu „czas = max(liczenie, pamięć)” to roofline z W2.
- Przypadek konfliktowy (N = 512 a 500, 1024 a 1000): czy symulator przewiduje skok we właściwym miejscu i o właściwy czynnik? W kafelkach przy N będącym potęgą dwójki wiersze kafelka B wpadają do tych samych zestawów L1; sprawdź w symulacji.

## Czego model nie widzi (materiał do karty wyniku)

prefetcher sprzętowy · instrukcje wektorowe (SIMD) · nakładanie się wielu chybień naraz · L3 (chyba że go dodasz: przenieś z `pominiete_poziomy` do `poziomy` w `parametry.json` i dodaj opóźnienie) · zapis zmienionych linii z powrotem do pamięci · bufor tłumaczenia adresów (TLB) · prawdziwe procesory mają przybliżone LRU, a L3 bywa inkluzywny albo nie · adresy fizyczne: program zna tylko adresy wirtualne, a te zgadzają się z fizycznymi tylko w obrębie strony pamięci (4 KiB, 12 najmłodszych bitów). Zestaw L1 wybierają bity 6–11, więc dla L1 adresy z `--adresy` są dokładne; L2 i L3 wybierają zestaw także wyższymi bitami adresu fizycznego, o których decyduje system (i które zmieniają się między uruchomieniami), więc dla nich symulacja jest przybliżeniem.

## Parametry zespołów

MM+OR i DH: z komentarzy do deklaracji (ten sam temat w jednej grupie, więc parametry się różnią). BC: bez przydziału, wiersz to propozycja.

| Zespół | Typ | Kafelki | N |
|---|---|---|---|
| BC | double (propozycja) | 32 (propozycja) | co najmniej 5 wartości, w tym 500, 512, 1000, 1024 |
| MM+OR | double | 32 i 64 | 200, 500, 512, 1000, 1024, 1500 |
| DH | float (`--el 4`, `-DTYP=float`) | 16 i 32 | 256, 500, 512, 1000, 1024 |

## Wiersze do tablicy

Zmierzone GFLOPS każdego wariantu: linie `CSV;cpp;...` z `petle.cpp` mają format z lab 1, więc wklejasz je do zakładki „Lab 1: macierze” od kolumny C (w kolumnach A–B grupa i zespół, w „sprzęt” nazwa procesora), z wariantem opisanym np. `A2_ikj`. W karcie wyniku: współczynniki chybień L1 i L2 z symulatora, czas przewidywany i zmierzony.

Zasada z laboratoriów: każdą liczbę i każdy fragment kodu, także z modelu językowego, musisz umieć wyjaśnić. Na prezentacji zapytam np. o to, do którego zestawu L1 trafia `B[k][j]` przy N = 512.

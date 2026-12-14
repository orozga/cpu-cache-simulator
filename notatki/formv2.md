# Deklaracja tematu

## 1. Temat

A2. Symulator pamięci podręcznej a pomiary z lab 1

Budowa dwupoziomowego symulatora cache (L1d + L2) w Pythonie, wyznaczenie przewidywanego czasu wykonania trzech wersji mnożenia macierzy oraz porównanie predykcji modelu z rzeczywistymi pomiarami w C++ na dwóch platformach sprzętowych.

## 2. Zespół

- Olaf Rózga, nr indeksu: 426435
- Mikołaj Mydel, nr indeksu: 427809

## 3. Platforma

Pomiary oraz symulacje zostaną przeprowadzone dla dwóch laptopów (na platformie 1 thread pinning na P-core, aby uniknąć migracji wątków między rdzeniami P/E; na macOS thread pinning nie jest możliwy, dlatego preferencja P-core zostanie wymuszona przez klasę QoS, a poprawność kontrolowana przez `powermetrics` i powtórzenia pomiaru):

- Platforma 1: HP EliteBook 650 G10
  - CPU: Intel Core i5-1335U (13. gen., Raptor Lake-U, 2x P-core + 8x E-core)
  - Cache (dla P-core, na którym będą prowadzone pomiary):
    - L1d: 48 KiB, 12-drożna, 64 zbiory, cache line 64 B
    - L2: 1,25 MiB, 10-drożna, 2048 zbiorów, cache line 64 B
    - L3: 12 MiB (współdzielona), 12-drożna
  - System i kompilator: [np. Linux / g++ z flagami -O3 -march=native]
- Platforma 2: Apple MacBook Pro (M3 Pro)
  - CPU: Apple M3 Pro (6x P-core + 6x E-core)
  - Cache (dla P-core):
    - L1d: 128 KiB na rdzeń, 8-drożna, cache line 64 B
    - L2: 16 MiB współdzielone przez 6 rdzeni, 16-drożna, cache line 128 B
  - Cache (dla E-core):
    - L1d: 64 KiB na rdzeń, 8-drożna, cache line 64 B
    - L2: 4 MiB współdzielone przez 6 rdzeni, 16-drożna, cache line 128 B
  - SLC (odpowiednik L3): 12 MiB
  - System i kompilator: macOS 26.5.2, Apple clang++ 17.0.0, flagi `-O3 -mcpu=native`

## 4. Co zmierzymy

1. Wersje algorytmu (C++ oraz ślad adresów dla symulatora w Pythonie):
   - mnożenie macierzy w trzech wariantach pętli: `i-j-k`, `i-k-j` oraz wersja z tilingiem dla kafli 32×32 i 64×64 (64×64 mieści się tylko w L1 M3, na Intelu jest za duży).
2. Rozmiary macierzy N:
   - N = {200, 500, 512, 1000, 1024, 1500} (dla liczb `double`, 8 B).
   - Konflikt 1: N = 500 vs N = 512 (krok wiersza 4096 B):
     - Intel: konflikt w L1d (krok zbioru 4 KiB, cała kolumna w 1 zbiorze, 12 cache lines) oraz w L2 (32 zbiory × 10 dróg = 320 cache lines < 512),
     - M3: konflikt tylko w L1d (krok zbioru 16 KiB, kolumna w 4 zbiorach × 8 dróg = 32 cache lines); w L2 kolumna się mieści.
   - Konflikt 2 (przypadek z W2): N = 1000 vs N = 1024 (krok wiersza 8192 B):
     - Intel: różnica głównie w L2 (16 zbiorów × 10 dróg = 160 cache lines < 1024, a dla N = 1000 kolumna mieści się w L2); w L1d kolumna nie mieści się dla żadnego z tych N (768 cache lines < 1000),
     - M3: różnica w L1d (2 zbiory × 8 dróg = 16 cache lines, a dla N = 1000 kolumna mieści się w L1d); w L2 brak konfliktu.
   - Ze względu na rozmiar śladu adresów dla dużych N zastosujemy próbkowanie: symulujemy tylko kilka iteracji zewnętrznej pętli `i` (po rozgrzaniu cache) i ekstrapolujemy wynik; poprawność metody sprawdzimy dla N = 200, porównując z pełną symulacją.
3. Metryki i wyniki:
   - Z symulatora (dla parametrów L1d/L2 obu CPU): liczba trafień i chybień oraz współczynnik chybień (miss rate) L1 i L2 dla każdej wersji pętli i każdego N, a na ich podstawie przewidywany czas wykonania (z latencji poziomów pamięci, wyznaczonych pomiarem pointer chasing jak w W2, osobno na obu platformach).
   - Porównanie trzech polityk zastępowania w symulatorze: LRU, FIFO oraz losowej - sprawdzenie ich wpływu na współczynnik chybień L1/L2.
   - Z pomiarów w C++: rzeczywisty czas wykonania oraz wydajność w GFLOPS dla każdej wersji pętli i rozmiaru N (wiersz do tablicy).
   - Analiza porównawcza: wykresy przewidywanie-pomiar dla obu platform oraz omówienie rozbieżności między prostym modelem a sprzętem (wpływ sprzętowego prefetchera, instrukcji wektorowych SIMD (AVX / NEON), wykonywania poza kolejnością oraz cache L3 / SLC).
   - Ten sam kod i zbiór N uruchamiamy na obu platformach; różnice w geometrii cache (krok zbioru L1d: 4 KiB vs 16 KiB, L2: 128 KiB vs 1 MiB) pozwalają sprawdzić, czy symulator poprawnie przewiduje, na której platformie i na którym poziomie wystąpi konflikt.

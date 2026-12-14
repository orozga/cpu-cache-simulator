# CPU Cache Simulator

Symulator dwupoziomowej pamięci podręcznej procesora (**L1** i **L2**) napisany w Pythonie wraz z zestawem benchmarków mnożenia macierzy w C++. Projekt bada, na ile prosty model pamięci podręcznej tłumaczy rzeczywiste różnice wydajnościowe na współczesnym sprzęcie oraz jakich efektów sprzętowych (np. prefetcher, instrukcje wektorowe SIMD) nie uwzględnia.

## Cel projektu

- Zaimplementowanie dwupoziomowego symulatora cache (L1, L2) z parametrami (rozmiar, liczba dróg / asocjatywność, rozmiar linii, opóźnienia) odwzorowującymi procesory dwóch testowych laptopów.
- Przeprowadzenie symulacji na śladach adresów pamięci generowanych przez różne warianty mnożenia macierzy typu `double`.
- Przewidywanie czasu wykonania na podstawie liczby trafień i chybień oraz opóźnień poszczególnych poziomów pamięci.
- Porównanie predykcji symulatora z rzeczywistymi pomiarami wydajności w C++ na dwóch laptopach — ze szczególnym uwzględnieniem **rozmiarów konfliktowych** ($N = 512, 1024$) względem **niekonfliktowych** ($N = 500, 1000$).

## Zakres eksperymentów

### Warianty mnożenia macierzy (`double`)

1. **`i-j-k`** — klasyczna kolejność pętli
2. **`i-k-j`** — kolejność poprawiająca lokalność przestrzenną
3. **Kafelkowanie (tiling) `32×32`**
4. **Kafelkowanie (tiling) `64×64`**

### Rozmiary macierzy

$$N \in \{200, 500, 512, 1000, 1024, 1500\}$$

Zestaw obejmuje pary rozmiarów niekonfliktowych i konfliktowych ($500$ vs $512$ oraz $1000$ vs $1024$), co pozwala obserwować degradację wydajności spowodowaną konfliktami w zbiorach pamięci podręcznej (*conflict misses*).

### Polityki zastępowania w symulatorze

- **LRU** (*Least Recently Used*)
- **FIFO** (*First In, First Out*)
- **Random** (losowa)

## Zbierane metryki (tablica wyników)

Dla każdego wariantu algorytmu oraz rozmiaru $N$ zbierane i porównywane są:

| Źródło | Metryka | Jednostka |
| :--- | :--- | :--- |
| Pomiar rzeczywisty (C++, 2 laptopy) | Wydajność | GFLOPS |
| Pomiar rzeczywisty (C++, 2 laptopy) | Rzeczywisty czas wykonania | ms |
| Symulator cache (Python: LRU / FIFO / Random) | Współczynnik chybień L1 (*miss rate*) | % |
| Symulator cache (Python: LRU / FIFO / Random) | Współczynnik chybień L2 (*miss rate*) | % |
| Symulator cache (Python) | Przewidywany czas wykonania | ms |

## Analiza i wizualizacja

- **Wykresy przewidywanie–pomiar** zestawiające przewidywany czas wykonania z rzeczywistymi wynikami na obu platformach sprzętowych.
- **Analiza porównawcza polityk zastępowania** (LRU, FIFO, losowa).
- **Analiza przypadków konfliktowych** ($N = 512, 1024$ vs $N = 500, 1000$).
- **Dyskusja ograniczeń modelu** — wpływ mechanizmów nieobecnych w prostym symulatorze (sprzętowy *prefetcher*, instrukcje wektorowe SIMD, wykonywanie poza kolejnością).

## Wyzwania techniczne

Pełny ślad adresów pamięci dla mnożenia macierzy o rozmiarze $N = 1024$ lub $N = 1500$ obejmuje miliardy dostępów ($O(N^3)$), co czyni naiwną symulację w Pythonie bardzo kosztowną czasowo. W projekcie uwzględniane są strategie radzenia sobie z tym ograniczeniem (próbkowanie śladu lub symulacja dla mniejszych $N$ wraz z analizą skalowania).

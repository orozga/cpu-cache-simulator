Zespół MM+OR (Mikołaj Mydel, Olaf Rózga), projekt A2: symulator pamięci podręcznej a pomiary. Parametry: double, kafelki 32 i 64, N = 200, 500, 512, 1000, 1024, 1500; dwie platformy: Apple M3 Pro i Intel i5-1335U.

Co działa:
- Parametry cache obu platform ze źródłami. M3 Pro (P-core): L1d 128 KiB, 8 dróg, linia 64 B; L2 16 MiB, 16 dróg, linia 128 B (Apple Silicon CPU Optimization Guide, tabele 5.24 i 5.29, oraz sysctl). i5-1335U (P-core): L1d 48 KiB, 12 dróg; L2 1,25 MiB, 10 dróg (CPUID przez /sys).
- Opóźnienia na M3 Pro zmierzone metodą pointer chasing jak w W2: L1 ok. 1,7 ns, L2 ok. 5 ns, SLC od ok. 13 ns (16 MB) do ok. 50 ns (32 MB), RAM ok. 80-110 ns.
- Opóźnienia na i5-1335U zmierzone tym samym skryptem (W2_pokaz.py, przypięte taskset -c 0 do P-core): L1 ok. 2,3-3,0 ns (skok po 48 KB), L2 ok. 7,2-8,1 ns (skok po 1,25 MB), L3 ok. 30-36 ns (2-4 MB), RAM ok. 130-142 ns.
- Pliki parametrów dla obu platform: `parametry_mac.json` (rozmiary z sysctl dla rdzenia P, drogi z przewodnika Apple, opóźnienia z pomiaru, przyjęta linia 64 B) oraz `parametry_intel.json` (rozmiary i drogi z /sys dla cpu0 P-core, opóźnienia z pomiaru: L1 3,0 ns, L2 7,6 ns, RAM 133 ns; L3 12 MiB w `pominiete_poziomy`).
- Pomiary `petle.cpp` na obu platformach: wszystkie 24 na każdą (4 warianty × 6 wartości N, mediana z co najmniej 5 powtórzeń). Wyniki [GFLOPS]:

  **Apple M3 Pro (P-core):**

  | Wariant | N = 200 | N = 500 | N = 512 | N = 1000 | N = 1024 | N = 1500 |
  |---|---:|---:|---:|---:|---:|---:|
  | naiwna (`i-j-k`) | 3,12 | 2,33 | 2,23 | 2,04 | 1,80 | 1,95 |
  | `i-k-j` | 14,43 | 14,65 | 14,88 | 14,39 | 14,47 | 14,39 |
  | kafelki 32 | 12,96 | 13,45 | 10,99 | 13,02 | 8,30 | 13,36 |
  | kafelki 64 | 17,07 | 18,62 | 11,47 | 17,19 | 10,18 | 17,79 |

  Na M3 Pro konflikt przy N = 512 i 1024 widać wyraźnie w kafelkach (spadek o 18–41 %), w pętli naiwnej tylko o 4–12 %, a `i-k-j` utrzymuje ok. 14,4–14,9 GFLOPS dla wszystkich N.

  **Intel Core i5-1335U (P-core, `taskset -c 0`):**

  | Wariant | N = 200 | N = 500 | N = 512 | N = 1000 | N = 1024 | N = 1500 |
  |---|---:|---:|---:|---:|---:|---:|
  | naiwna (`i-j-k`) | 2,20 | 1,76 | 0,38 | 1,21 | 0,31 | 0,93 |
  | `i-k-j` | 7,13 | 5,44 | 4,70 | 4,13 | 5,04 | 3,29 |
  | kafelki 32 | 7,55 | 6,83 | 4,35 | 5,06 | 4,45 | 7,25 |
  | kafelki 64 | 8,44 | 7,91 | 4,24 | 8,02 | 5,33 | 8,25 |

  Na Intelu konflikt przy N = 512 i 1024 bardzo mocno uderza w pętlę naiwną (spadek o 74–78 %, ok. 4–4,6× wolniej) oraz wyraźnie w kafelki (spadek o 12–46 %).
- Na M3 Pro pomiar opóźnień powtórzony skryptem razem z pomiarami: czas dostępu ok. 1,6 ns aż do 128 KB i skok dopiero przy 256 KB, L2 do ok. 16 MB. To granice cache rdzenia P (na rdzeniu E skoki byłyby przy 64 KB i 4 MB), więc pomiary szły na rdzeniu P. Na Intelu przypięcie `taskset -c 0` potwierdzone progiem L2 między 1024 KB (8,1 ns) a 2048 KB (30,1 ns) — zgodnie z 1280 KiB L2 rdzenia P.
- Skrypt komendy.sh wykonuje cały zestaw pomiarów jednym poleceniem na macOS i Linuksie (ta sama kolejność, te same N i warianty), żeby wyniki z obu laptopów były porównywalne.
- Materiały startowe w repozytorium, środowisko gotowe.

Co nie działa / jest w trakcie:
- 5 luk w cache_sym.py jeszcze niewypełnionych, więc symulacja (symuluj.py) i wykres jeszcze nie działają.
- macOS nie pozwala przypiąć wątku do rdzenia (brak taskset); obecne pomiary są bez przypinania, planujemy wymusić rdzeń P klasą QoS i powtórzyć pomiar dla kontroli.

Przewidywanie wyników symulatora (w liczbach, zanim go uruchomimy):
1. Współczynnik chybień L1 pętli naiwnej i-j-k (2 dostępy na obrót: A[i][k] po kolei, B[k][j] w kolumnie):
   - gdy kolumna B mieści się w L1: ok. 12,5 % (1 chybienie na 8 doubli w linii 64 B, dla A i B);
   - gdy kolumna B nie mieści się z powodu konfliktu: ok. 56 % (B chybia przy każdym dostępie).
   - M3: N = 500 ok. 12,5 %, N = 512 ok. 56 % (krok wiersza 4 KiB, kolumna trafia do 4 zestawów × 8 dróg = 32 linii); N = 1000 ok. 12,5 %, N = 1024 ok. 56 % (2 zestawy × 8 dróg = 16 linii).
   - Intel: N = 500 ok. 12,5 %, N = 512 ok. 56 % (cała kolumna w 1 zestawie, 12 linii); N = 1000 i 1024 oba ok. 56 % (kolumna 1000 linii > 768 linii L1d), różnica dopiero w L2.
2. Przewidywany skok czasu pętli naiwnej w symulatorze: przy N = 512 względem 500 wyraźny na obu platformach (skok chybień L1), przy N = 1024 względem 1000 wyraźny na M3 (skok w L1), a na Intelu napędzany głównie konfliktami w L2 (co już widać w pomiarach: spadek z 1,21 do 0,31 GFLOPS).
3. Kafelki 64 kontra 32 w symulatorze: trzy kafelki 64×64 double to 96 KiB, więc na M3 mieszczą się w L1d (128 KiB) i symulator przewidzi dla nich wynik co najmniej tak dobry jak dla 32; na Intelu nie mieszczą się w L1d (48 KiB), więc symulator prawdopodobnie faworyzuje kafelki 32 (mimo że w rzeczywistym pomiarze kafelki 64 wyszły szybciej — dzięki L2 1,25 MiB, mniejszemu narzutowi pętli i prefetcherowi).
4. Prosty model czasu (każdy dostęp czeka pełne opóźnienie, bez nakładania) przeszacuje czas kilka do kilkudziesięciu razy, najbardziej dla i-k-j i kafelków (dostępy po kolei, które ukrywa prefetcher i SIMD), najmniej dla pętli naiwnej przy N konfliktowych.

Zespół MM+OR (Mikołaj Mydel, Olaf Rózga), projekt A2: symulator pamięci podręcznej a pomiary. Parametry: double, kafelki 32 i 64, N = 200, 500, 512, 1000, 1024, 1500; dwie platformy: Apple M3 Pro i Intel i5-1335U.

Co działa:
- Parametry cache obu platform ze źródłami. M3 Pro (P-core): L1d 128 KiB, 8 dróg, linia 64 B; L2 16 MiB, 16 dróg, linia 128 B (Apple Silicon CPU Optimization Guide, tabele 5.24 i 5.29, oraz sysctl). i5-1335U (P-core): L1d 48 KiB, 12 dróg; L2 1,25 MiB, 10 dróg (CPUID przez /sys).
- Opóźnienia na M3 Pro zmierzone metodą pointer chasing jak w W2: L1 ok. 1,7 ns, L2 ok. 5 ns, SLC od ok. 13 ns (16 MB) do ok. 50 ns (32 MB), RAM ok. 80-110 ns.
- Plik parametrów dla M3 Pro (parametry_mac.json): rozmiary z sysctl dla rdzenia P (wykryj_parametry.py domyślnie bierze rdzeń E: 64 KiB / 4 MiB, poprawione na 128 KiB / 16 MiB), drogi z przewodnika Apple, opóźnienia z pomiaru; symulator ma jedną długość linii, przyjęliśmy 64 B (L1).
- Pomiary petle.cpp na M3 Pro: wszystkie 24 (4 warianty × 6 wartości N), mediana z co najmniej 5 powtórzeń. Wybrane wyniki [GFLOPS]:
  - naiwna i-j-k: N = 500: 2,33, N = 512: 2,23, N = 1000: 2,04, N = 1024: 1,80;
  - i-k-j: ok. 14,4-14,9 dla wszystkich N;
  - kafelki 32: N = 500: 13,45, N = 512: 10,99, N = 1000: 13,02, N = 1024: 8,30;
  - kafelki 64: N = 500: 18,62, N = 512: 11,47, N = 1000: 17,19, N = 1024: 10,18.
  Konflikt przy N = 512 i 1024 widać wyraźnie w kafelkach (spadek o 18-41 %), w pętli naiwnej tylko o 4-12 %.
- Pomiar opóźnień powtórzony skryptem razem z pomiarami: czas dostępu ok. 1,6 ns aż do 128 KB i skok dopiero przy 256 KB, L2 do ok. 16 MB. To granice cache rdzenia P (na rdzeniu E skoki byłyby przy 64 KB i 4 MB), więc pomiary szły na rdzeniu P.
- Skrypt komendy.sh wykonuje cały zestaw pomiarów jednym poleceniem na macOS i Linuksie (ta sama kolejność, te same N i warianty), żeby wyniki z obu laptopów były porównywalne.
- Materiały startowe w repozytorium, środowisko gotowe.

Co nie działa / jest w trakcie:
- 5 luk w cache_sym.py jeszcze niewypełnionych, więc symulacja (symuluj.py) i wykres jeszcze nie działają.
- macOS nie pozwala przypiąć wątku do rdzenia (brak taskset); obecne pomiary są bez przypinania, planujemy wymusić rdzeń P klasą QoS i powtórzyć pomiar dla kontroli.

Przewidywanie (w liczbach):
1. Współczynnik chybień L1 pętli naiwnej i-j-k (2 dostępy na obrót: A[i][k] po kolei, B[k][j] w kolumnie):
   - gdy kolumna B mieści się w L1: ok. 12,5 % (1 chybienie na 8 doubli w linii 64 B, dla A i B);
   - gdy kolumna B nie mieści się z powodu konfliktu: ok. 56 % (B chybia przy każdym dostępie).
   - M3: N = 500 ok. 12,5 %, N = 512 ok. 56 % (krok wiersza 4 KiB, kolumna trafia do 4 zestawów × 8 dróg = 32 linii); N = 1000 ok. 12,5 %, N = 1024 ok. 56 % (2 zestawy × 8 dróg = 16 linii).
   - Intel: N = 500 ok. 12,5 %, N = 512 ok. 56 % (cała kolumna w 1 zestawie, 12 linii); N = 1000 i 1024 oba ok. 56 % (kolumna 1000 linii > 768 linii L1d), różnica dopiero w L2.
2. Skok czasu pętli naiwnej przy N = 512 względem 500 (na element): wyraźny na obu platformach, przy N = 1024 względem 1000 wyraźny na M3, na Intelu mniejszy.
3. Kafelki 64 kontra 32: trzy kafelki 64×64 double to 96 KiB, więc na M3 mieszczą się w L1d (128 KiB) i kafelki 64 będą co najmniej tak szybkie jak 32; na Intelu nie mieszczą się (48 KiB) i kafelki 32 będą szybsze.
4. Prosty model czasu (każdy dostęp czeka pełne opóźnienie, bez nakładania) przeszacuje czas kilka do kilkudziesięciu razy, najbardziej dla i-k-j i kafelków (dostępy po kolei, które ukrywa prefetcher i SIMD), najmniej dla pętli naiwnej przy N konfliktowych.

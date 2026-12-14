# Źródła parametrów cache

## Intel Core i5-1335U
- Parametry z CPUID: `/sys/devices/system/cpu/cpu0/cache/index*/` (`size`, `ways_of_associativity`, `coherency_line_size`, `number_of_sets`)

## Apple M3 Pro
- **Oficjalnie:** Apple Silicon CPU Optimization Guide 5.0 (plik `Apple-Silicon-CPU-Optimization-Guide.pdf`):
  - Table 5.24 (L1D, M3 Family): P 128 KiB, 8-way, 64 B; E 64 KiB, 8-way, 64 B
  - Table 5.29 (Shared LL = „L2”, M3 Family): P cluster 16 MiB, 16-way, 128 B; E cluster 4 MiB, 16-way, 128 B
  - Sekcja 5.6.3: latencja trafienia w L1D = 4 cykle; sekcja 5.6.5: Shared LL ≈ 15 cykli (średnio, bez obciążenia)
  - SLC nie jest opisany w przewodniku
- Rozmiary L1d / L2 (P i E), rozmiar strony 16 KiB: `sysctl hw.perflevel0.*`, `hw.perflevel1.*`, `hw.pagesize`
- L1d P-core 128 KiB, 8 dróg, linia 64 B — pomiar na M3 Pro: https://github.com/Malevrovich/cache-measurements
- Parametry M1 (L1d 8 dróg / 256 zbiorów / 64 B; L2 P 12 dróg / 8192 zbiory / 128 B; L1d E 8 dróg / 128 zbiorów; L2 E 16 dróg / 2048 zbiorów) — Yu et al., „Timer-less Cache Side-Channel Attacks on the Apple M1”, USENIX Security '23, Table 1: https://www.usenix.org/system/files/usenixsecurity23-yu-jiyong.pdf
- Indeksowanie zbiorów L1d (M1): PRIME+RETOUCH, https://arxiv.org/pdf/2402.15425
- SLC 12 MiB — **tylko źródła wtórne**, brak w przewodniku Apple:
  - https://forums.macrumors.com/threads/m3-pro-max-l2-and-slc-sizes.2410275 (oszacowanie ze zdjęć układu)
  - https://www.notebookcheck.net/Apple-M3-Pro-11-Core-vs-M1-Pro_16354_13845.247596.0.html
- Ogólne: https://en.wikipedia.org/wiki/Apple_M3

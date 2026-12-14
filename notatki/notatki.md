# Notatki

## Intel i5-1335U (P-core)
- write-back + write-allocate
- polityka zastępowania i inclusive/exclusive: nieudokumentowane
- L2 indeksowane fizycznie → symulator może zawyżać konflikty w L2
- strona 4 KiB, SIMD AVX2 (4 double)
- latencje (W2_pokaz.py, taskset -c 0): L1 ≈ 2,3–3,0 ns (przyjęto 3,0), L2 ≈ 7,2–8,1 ns (przyjęto 7,6), L3 (12 MiB, 2–4 MB) ≈ 30–36 ns, RAM ≈ 130–142 ns (przyjęto 133)

## Apple M3 Pro (P-core)
- write-back + write-allocate
- linia L1d 64 B, L2 128 B; L2 wspólne dla klastra
- SLC (~12 MiB) wyłączny (exclusive) → L2 + SLC ≈ 28 MiB
- strona 16 KiB, SIMD NEON (2 double), agresywny prefetcher
- latencje: L1 ≈ 1,7 ns, L2 ≈ 5 ns, RAM ≈ 80–110 ns
- SLC: brak płaskiego schodka, płynne przejście 16 MB (~13 ns) → 24 MB (~35 ns) → 32–36 MB (~50 ns) → 64 MB+ (RAM); dla N = 1000/1024 (~24 MB) t_dalej ≈ 35–40 ns

## Komendy

Mac – parametry z systemu:
```bash
sysctl -a | grep -Ei 'brand_string|cachelinesize|l1dcachesize|l2cachesize|perflevel.*(name|physicalcpu:|cache)|pagesize'
clang++ --version; sw_vers -productVersion
```

Mac – tabele z przewodnika Apple (Table 5.24 L1D, 5.27, 5.29 L2; sekcje 5.6.3, 5.6.5, 5.6.13.1):
```bash
pdftotext Apple-Silicon-CPU-Optimization-Guide.pdf guide.txt
grep -n -E 'Table 5\.2[4-9]' guide.txt
```

Latencje (pointer chasing), z katalogu `wspomaganie-obliczen`:
```bash
uv run python W2_pokaz.py                    # Mac: L1, L2, RAM (druga tabela)
taskset -c 0 uv run python W2_pokaz.py       # Intel/Linux, przypięte do P-core
uv run python 2811/slc.py                    # gęsto 8–128 MB (SLC)
```

Intel/Linux – parametry cache i P-core:
```bash
for d in /sys/devices/system/cpu/cpu0/cache/index*; do
  echo "$(cat $d/level) $(cat $d/type) $(cat $d/size) ways=$(cat $d/ways_of_associativity) line=$(cat $d/coherency_line_size) sets=$(cat $d/number_of_sets)"
done
cat /sys/devices/cpu_core/cpus
```

#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ "$(uname)" = "Darwin" ]; then
  P=mac
  clang++ -std=c++17 -O3 -mcpu=native petle.cpp -o petle
  PIN=""
else
  P=intel
  CPU=${CPU:-0}
  cat /sys/devices/cpu_core/cpus 2>/dev/null || true
  g++ -std=c++17 -O3 -march=native petle.cpp -o petle
  PIN="taskset -c $CPU"
fi

POMIARY=../pomiary/pomiary_$P.txt
PARAMETRY=../pomiary/parametry_$P.json
OPOZNIENIA=../pomiary/opoznienia_$P.txt
for f in "$POMIARY" "$PARAMETRY" "$OPOZNIENIA"; do
  if [ -e "$f" ]; then echo "$f już istnieje, usuń go, jeśli chcesz mierzyć od nowa"; exit 1; fi
done

./petle test

if [ "$P" = mac ]; then
  uv run python wykryj_parametry.py --wyjscie "$PARAMETRY"
else
  uv run python wykryj_parametry.py --cpu "$CPU" --wyjscie "$PARAMETRY"
fi

MPLBACKEND=Agg $PIN uv run python W2_pokaz.py | tee "$OPOZNIENIA"
mv W2_pokaz.png "../pomiary/W2_pokaz_$P.png"

for N in 200 500 512 1000 1024 1500; do
  $PIN ./petle $N naiwny     >> "$POMIARY"
  $PIN ./petle $N ikj        >> "$POMIARY"
  $PIN ./petle $N kafelki 32 >> "$POMIARY"
  $PIN ./petle $N kafelki 64 >> "$POMIARY"
done

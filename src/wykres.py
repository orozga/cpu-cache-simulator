"""Wykres przewidywanie–pomiar dla projektu A2.

    python wykres.py symulacja.csv pomiary.txt [--wyjscie wykres_a2.png]

symulacja.csv: wynik symuluj.py.
pomiary.txt: linie wypisane przez petle.cpp (albo matmul.cpp z lab 1), np.
    CSV;cpp;ikj;1024;0.123456;17.395
albo prosty CSV z nagłówkiem: wariant;N;czas_s. Nazwy wariantów muszą być takie jak w symulacji
(naiwny, ikj, kafelki32, ...). Kilka pomiarów tego samego wariantu i N: brana jest mediana.
"""
import argparse
import csv
import math
from collections import defaultdict
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def wczytaj_symulacje(plik):
    sym = {}
    with open(plik, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            sym[(r["wariant"], int(r["N"]))] = r   # przy powtórzeniach: ostatni wiersz
    return sym


def wczytaj_pomiary(plik):
    zebrane = defaultdict(list)
    with open(plik, encoding="utf-8-sig") as f:
        for linia in f:
            pola = [p.strip() for p in linia.strip().split(";")]
            if pola[0] == "ADRESY":          # adresy tablic z petle.cpp: nie pomiar
                continue
            if len(pola) >= 5 and pola[0] == "CSV":
                wariant, N, czas = pola[2], pola[3], pola[4]
            elif len(pola) >= 3 and pola[0] != "wariant":
                wariant, N, czas = pola[0], pola[1], pola[2]
            else:
                continue
            try:
                zebrane[(wariant, int(N))].append(float(czas.replace(",", ".")))
            except ValueError:
                continue
    return {k: median(v) for k, v in zebrane.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("symulacja")
    ap.add_argument("pomiary")
    ap.add_argument("--wyjscie", default="wykres_a2.png")
    a = ap.parse_args()
    sym, pom = wczytaj_symulacje(a.symulacja), wczytaj_pomiary(a.pomiary)

    wspolne = sorted(k for k in sym if k in pom and math.isfinite(float(sym[k]["t_przewidywany_s"])))
    if not wspolne:
        raise SystemExit("brak par (wariant, N) z symulacją i pomiarem; sprawdź nazwy wariantów i opóźnienia")
    print(f"{'wariant':10s} {'N':>5s} {'przewidywany [s]':>17s} {'zmierzony [s]':>14s} {'zmierzony/przew.':>17s}")
    for k in wspolne:
        tp, tz = float(sym[k]["t_przewidywany_s"]), pom[k]
        print(f"{k[0]:10s} {k[1]:5d} {tp:17.5f} {tz:14.5f} {tz / tp:17.3f}")

    warianty = sorted({k[0] for k in wspolne})
    kolory = dict(zip(warianty, plt.rcParams["axes.prop_cycle"].by_key()["color"]))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    for w in warianty:
        ks = [k for k in wspolne if k[0] == w]
        x = [float(sym[k]["t_przewidywany_s"]) for k in ks]
        y = [pom[k] for k in ks]
        ax1.scatter(x, y, color=kolory[w], label=w)
        for k, xi, yi in zip(ks, x, y):
            ax1.annotate(str(k[1]), (xi, yi), textcoords="offset points", xytext=(4, 4), fontsize=8)
        Ns = [k[1] for k in ks]
        ax2.plot(Ns, [2 * n ** 3 / pom[k] / 1e9 for n, k in zip(Ns, ks)], "o-", color=kolory[w],
                 label=f"{w}: zmierzone")
        ax2.plot(Ns, [float(sym[k]["gflops_przewidywane"]) for k in ks], "s--", color=kolory[w],
                 mfc="none", label=f"{w}: przewidywane")
    lo = min(min(float(sym[k]["t_przewidywany_s"]), pom[k]) for k in wspolne) / 2
    hi = max(max(float(sym[k]["t_przewidywany_s"]), pom[k]) for k in wspolne) * 2
    ax1.plot([lo, hi], [lo, hi], color="0.6", lw=1, label="zmierzony = przewidywany")
    ax1.set_xscale("log"); ax1.set_yscale("log")
    ax1.set_xlabel("czas przewidywany z symulacji [s]"); ax1.set_ylabel("czas zmierzony [s]")
    ax1.set_title("Przewidywanie a pomiar (etykiety: N)")
    ax1.legend(fontsize=8)
    ax2.set_xlabel("N"); ax2.set_ylabel("GFLOPS"); ax2.set_yscale("log")
    ax2.set_title("Wydajność w funkcji N")
    ax2.legend(fontsize=7, ncol=2)
    proc = next(iter(sym.values())).get("procesor", "")
    fig.suptitle(f"A2: symulator pamięci podręcznej a pomiar   {proc}", fontsize=10)
    fig.tight_layout()
    fig.savefig(a.wyjscie, dpi=130)
    print(f"zapisano {a.wyjscie}")


if __name__ == "__main__":
    main()

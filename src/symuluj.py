"""Symulacja wariantów pętli dla wielu N; wynik dopisywany do CSV.

Przykład (double, dwa warianty pętli, kafelki 32 i 64):
    python symuluj.py parametry.json --el 8 --N 200 500 512 1000 1024 --warianty naiwny ikj kafelki32 kafelki64

Dla N <= --pelny-do symulowany jest pełny ślad, dla większych próbkowanie: --rozgrzewka iteracji pętli
zewnętrznej bez liczenia i --pomiar iteracji z liczeniem (w kafelkach iteracja to cały blok T wierszy,
dlatego osobne --rozgrzewka-kafelki i --pomiar-kafelki). Ile próbkować i dlaczego tyle wystarczy,
uzasadniasz sam/sama: porównaj próbkowanie z pełnym śladem dla N, dla którego da się policzyć oba.

--adresy pomiary.txt: petle.cpp wypisuje obok czasu linię ADRESY;N;el;A;B;C z prawdziwymi adresami tablic.
Z tą opcją symulator rozmieszcza tablice tak jak Twój system, a nie według założenia z rozmiesc().
"""
import argparse
import csv
import json
import math
import os
import time

from cache_sym import przewidywany_czas, symuluj


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("parametry", help="plik JSON z parametrami procesora (wykryj_parametry.py)")
    ap.add_argument("--el", type=int, required=True, help="bajtów na liczbę: 8 (double) albo 4 (float)")
    ap.add_argument("--N", type=int, nargs="+", required=True)
    ap.add_argument("--warianty", nargs="+", default=["naiwny", "ikj", "kafelki32"])
    ap.add_argument("--pelny-do", type=int, default=128, help="do tego N pełny ślad (domyślnie 128)")
    ap.add_argument("--rozgrzewka", type=int, default=2)
    ap.add_argument("--pomiar", type=int, default=4)
    ap.add_argument("--rozgrzewka-kafelki", type=int, default=1)
    ap.add_argument("--pomiar-kafelki", type=int, default=1)
    ap.add_argument("--wyjscie", default="symulacja.csv")
    ap.add_argument("--adresy", help="plik z liniami ADRESY;N;el;A;B;C z petle.cpp (np. pomiary.txt): dla N, które "
                                     "w nim są, symulacja używa prawdziwych adresów tablic zamiast założenia")
    a = ap.parse_args()

    par = json.load(open(a.parametry, encoding="utf-8"))
    poziomy = [p["nazwa"] for p in par["poziomy"]]
    opozn = par.get("opoznienia_ns") or {}
    brak = [n for n in poziomy + ["pamiec"] if opozn.get(n) is None]
    if brak:
        print(f"UWAGA: brak opóźnień dla {brak} w {a.parametry}: czas przewidywany nie będzie policzony")

    adresy = {}
    if a.adresy:
        for linia in open(a.adresy, encoding="utf-8-sig"):
            pola = linia.strip().split(";")
            if len(pola) == 6 and pola[0] == "ADRESY" and int(pola[2]) == a.el:
                adresy[int(pola[1])] = tuple(int(x) for x in pola[3:6])     # przy powtórzeniach: ostatnia linia
        print(f"adresy tablic z {a.adresy} dla N = {sorted(adresy)}; dla pozostałych N założenie z rozmiesc()")

    nowy = not os.path.exists(a.wyjscie)
    with open(a.wyjscie, "a", newline="", encoding="utf-8") as fh:
        w = None
        for wariant in a.warianty:
            for N in a.N:
                kaf = wariant.startswith("kafelki")
                t0 = time.perf_counter()
                if N <= a.pelny_do:
                    s = symuluj(par, wariant, N, a.el, adresy=adresy.get(N))
                else:
                    s = symuluj(par, wariant, N, a.el,
                                rozgrzewka=a.rozgrzewka_kafelki if kaf else a.rozgrzewka,
                                pomiar=a.pomiar_kafelki if kaf else a.pomiar, adresy=adresy.get(N))
                s["czas_symulacji_s"] = round(time.perf_counter() - t0, 2)
                s["procesor"] = par.get("procesor", "")
                if not brak:
                    t = przewidywany_czas(s, opozn, poziomy)
                    s["t_przewidywany_s"] = t
                    s["gflops_przewidywane"] = 2 * N ** 3 / t / 1e9
                else:
                    s["t_przewidywany_s"] = s["gflops_przewidywane"] = float("nan")
                if w is None:
                    pola = ["procesor", "wariant", "N", "el", "probkowanie", "adresy", "dostepow"]
                    pola += [k for k in s if k.startswith(tuple(poziomy))] + ["z_pamieci", "t_przewidywany_s",
                                                                             "gflops_przewidywane",
                                                                             "czas_symulacji_s"]
                    w = csv.DictWriter(fh, fieldnames=pola, delimiter=";", extrasaction="ignore")
                    if nowy:
                        w.writeheader()
                w.writerow(s)
                fh.flush()
                l1 = s[f"{poziomy[0]}_chybien_globalnie"]
                l2 = s[f"{poziomy[1]}_chybien_lokalnie"] if len(poziomy) > 1 else float("nan")
                print(f"{wariant:10s} N={N:5d} {s['probkowanie']:>12s}: chybienia {poziomy[0]} {100 * l1:6.2f} % "
                      f"dostępów, {poziomy[1] if len(poziomy) > 1 else ''} {100 * l2:6.2f} % (lokalnie), "
                      f"przewidywane {s['gflops_przewidywane']:.2f} GFLOPS  [{s['czas_symulacji_s']} s]")
    print(f"zapisano: {a.wyjscie}")


if __name__ == "__main__":
    main()

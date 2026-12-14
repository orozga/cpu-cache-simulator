"""Tworzy plik parametry.json z rozmiarami pamięci podręcznej Twojego procesora.

Linux: czyta /sys/devices/system/cpu/cpuN/cache (rozmiar, liczba dróg, długość linii).
macOS: czyta sysctl (rozmiary i długość linii; liczby dróg sysctl nie podaje: uzupełnij z dokumentacji).
Windows: rozmiary i drogi wpisz ręcznie (np. CPU-Z, zakładka „Caches”, albo dokumentacja producenta).

Opóźnienia (opoznienia_ns) zawsze uzupełniasz sam/sama: z dokumentacji (podaj źródło w polu "zrodla")
albo z własnego pomiaru (np. skrypt pokazu z W2: czas dostępu w funkcji rozmiaru zbioru roboczego).

Procesory hybrydowe (np. Intel od 12. generacji): rdzenie P i E mają różne L1 i L2. Wybierz rdzeń
(--cpu), na którym mierzysz, i przypnij do niego pomiar (Linux: taskset -c <nr> ./petle ...).

Użycie:  python wykryj_parametry.py [--cpu 0] [--wyjscie parametry.json]
"""
import argparse
import glob
import json
import os
import platform
import subprocess


def _rozmiar(tekst):
    tekst = tekst.strip().upper()
    for przyr, mn in (("K", 1024), ("M", 1024 ** 2), ("G", 1024 ** 3)):
        if tekst.endswith(przyr):
            return int(tekst[:-1]) * mn
    return int(tekst)


def linux(cpu):
    poziomy = []
    for d in sorted(glob.glob(f"/sys/devices/system/cpu/cpu{cpu}/cache/index*")):
        czytaj = lambda n: open(os.path.join(d, n)).read().strip()
        typ = czytaj("type")
        if typ == "Instruction":
            continue
        poziomy.append({"nazwa": f"L{czytaj('level')}", "rozmiar_B": _rozmiar(czytaj("size")),
                        "drog": int(czytaj("ways_of_associativity")),
                        "linia_B": int(czytaj("coherency_line_size")),
                        "wspoldzielony_przez_cpu": czytaj("shared_cpu_list")})
    return poziomy


def macos():
    def s(nazwa):
        try:
            return int(subprocess.run(["sysctl", "-n", nazwa], capture_output=True, text=True).stdout.strip())
        except ValueError:
            return None
    linia = s("hw.cachelinesize") or 64
    return [{"nazwa": "L1", "rozmiar_B": s("hw.l1dcachesize"), "drog": None, "linia_B": linia},
            {"nazwa": "L2", "rozmiar_B": s("hw.l2cachesize"), "drog": None, "linia_B": linia}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu", type=int, default=0)
    ap.add_argument("--wyjscie", default="parametry.json")
    a = ap.parse_args()

    system = platform.system()
    if system == "Linux":
        wykryte = linux(a.cpu)
    elif system == "Darwin":
        wykryte = macos()
    else:
        wykryte = [{"nazwa": "L1", "rozmiar_B": None, "drog": None, "linia_B": 64},
                   {"nazwa": "L2", "rozmiar_B": None, "drog": None, "linia_B": 64}]

    for p in wykryte:
        print(p)
    dwa = [p for p in wykryte if p["nazwa"] in ("L1", "L2")]
    reszta = [p for p in wykryte if p["nazwa"] not in ("L1", "L2")]
    par = {
        "procesor": platform.processor() or platform.machine(),
        "linia_B": dwa[0]["linia_B"] if dwa else 64,
        "poziomy": [{"nazwa": p["nazwa"], "rozmiar_B": p["rozmiar_B"], "drog": p["drog"]} for p in dwa],
        "pominiete_poziomy": [{"nazwa": p["nazwa"], "rozmiar_B": p["rozmiar_B"], "drog": p["drog"]} for p in reszta],
        "opoznienia_ns": {**{p["nazwa"]: None for p in dwa}, "pamiec": None},
        "zrodla": "UZUPEŁNIJ: skąd rozmiary, drogi i opóźnienia (adres dokumentacji albo opis pomiaru)",
    }
    if os.path.exists(a.wyjscie):
        print(f"{a.wyjscie} już istnieje; nie nadpisuję. Wynik wykrywania:")
        print(json.dumps(par, indent=2, ensure_ascii=False))
        return
    with open(a.wyjscie, "w", encoding="utf-8") as f:
        json.dump(par, f, indent=2, ensure_ascii=False)
    print(f"zapisano {a.wyjscie}. Uzupełnij: procesor (pełna nazwa), wartości null, opóźnienia i źródła.")
    if reszta:
        print(f"Poziomy {[p['nazwa'] for p in reszta]} są w 'pominiete_poziomy'. Żeby je symulować, "
              f"przenieś je do 'poziomy' i dodaj ich opóźnienia.")
    if any(p["drog"] is None or p["rozmiar_B"] is None for p in dwa):
        print("Brakuje rozmiaru albo liczby dróg: uzupełnij z dokumentacji procesora.")


if __name__ == "__main__":
    main()

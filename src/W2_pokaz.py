# %% [markdown]
# # W2 · Pokaz: hierarchia pamięci widziana z programu
#
# Dwa pomiary, oba na tym samym rdzeniu, oba liczą **tę samą liczbę dodawań**.
# Zmienia się tylko to, *skąd* przychodzą dane.
#
# 1. **Krok dostępu** (stride): sumujemy co k-ty element dużej tablicy.
#    Liczba dodawań stała (262 144). Zmienia się tylko odległość między kolejnymi odczytami.
# 2. **Zbiór roboczy** (working set): skaczemy po tablicy losowo (każdy element wskazuje następny),
#    zawsze 2 mln skoków, ale tablica ma raz 4 KB, raz 64 MB.
#
# Kod wewnętrznych pętli jest kompilowany (Numba), żeby mierzyć pamięć, a nie interpreter.
# Działa w Colab i lokalnie (`pip install numba`). Czas całości: ok. 1 min.

# %%
import time, platform, os, re, subprocess, sys
import numpy as np
from numba import njit


def info_cpu():
    """Nazwa procesora i rozmiary cache [KB] odczytane z systemu (ten z kolei ma je z instrukcji CPUID).
    Zwraca (nazwa, {"L1": kb, "L2": kb, "L3": kb}); brakujące poziomy pomija. Bez internetu."""
    nazwa, cache = platform.processor() or platform.machine(), {}
    try:
        if sys.platform.startswith("linux"):
            for linia in open("/proc/cpuinfo"):
                if linia.startswith("model name"):
                    nazwa = linia.split(":", 1)[1].strip(); break
            baza = "/sys/devices/system/cpu/cpu0/cache"
            for idx in sorted(x for x in os.listdir(baza) if x.startswith("index")):
                d = os.path.join(baza, idx)
                poziom = open(f"{d}/level").read().strip()
                typ = open(f"{d}/type").read().strip()            # Data / Instruction / Unified
                if typ == "Instruction":
                    continue
                rozm = open(f"{d}/size").read().strip()           # np. "48K", "2048K", "24M"
                kb = int(rozm[:-1]) * (1024 if rozm.endswith("M") else 1)
                cache["L" + poziom] = kb
        elif sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            ps = ["powershell", "-NoProfile", "-Command"]
            try:
                nazwa = subprocess.check_output(ps + ["(Get-CimInstance Win32_Processor).Name"], text=True).strip() or nazwa
            except Exception:
                pass
            # GetLogicalProcessorInformation: każdy cache osobno (poziom, typ, rozmiar NA RDZEŃ);
            # WMI (Win32_CacheMemory) podaje sumy po rdzeniach i L1 łącznie z instrukcjami, dlatego go nie używamy.
            class CACHE_DESCRIPTOR(ctypes.Structure):
                _fields_ = [("Level", ctypes.c_ubyte), ("Associativity", ctypes.c_ubyte), ("LineSize", wintypes.WORD),
                            ("Size", wintypes.DWORD), ("Type", ctypes.c_int)]
            class _U(ctypes.Union):
                _fields_ = [("Cache", CACHE_DESCRIPTOR), ("Reserved", ctypes.c_ulonglong * 2)]
            class SLPI(ctypes.Structure):
                _fields_ = [("ProcessorMask", ctypes.c_size_t), ("Relationship", ctypes.c_int), ("u", _U)]
            fn = ctypes.windll.kernel32.GetLogicalProcessorInformation
            n = wintypes.DWORD(0)
            fn(None, ctypes.byref(n))                                  # pierwsze wywołanie: ile bajtów potrzeba
            buf = (SLPI * (n.value // ctypes.sizeof(SLPI)))()
            if fn(buf, ctypes.byref(n)):
                for e in buf:
                    if e.Relationship == 2 and e.u.Cache.Type != 1:  # 2 = RelationCache; Type 1 = tylko instrukcje
                        cache["L" + str(e.u.Cache.Level)] = e.u.Cache.Size // 1024
        elif sys.platform == "darwin":
            nazwa = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip() or nazwa
            for klucz, poziom in [("hw.perflevel0.l1dcachesize", "L1"), ("hw.perflevel0.l2cachesize", "L2"),
                                  ("hw.l1dcachesize", "L1"), ("hw.l2cachesize", "L2"), ("hw.l3cachesize", "L3")]:
                if poziom in cache:
                    continue
                try:
                    cache[poziom] = int(subprocess.check_output(["sysctl", "-n", klucz], text=True, stderr=subprocess.DEVNULL)) // 1024
                except Exception:
                    pass
    except Exception as e:                                        # detekcja jest tylko ozdobą; pomiar działa bez niej
        print("(nie udało się odczytać rozmiarów cache:", e, ")")
    return nazwa, cache


NAZWA_CPU, CACHE = info_cpu()
print(NAZWA_CPU, "| rdzeni:", os.cpu_count())
print("cache (z systemu):", ", ".join(f"{k} = {v} KB" for k, v in sorted(CACHE.items())) or "nieznane")

def czas(fn, *a, powt=5):
    fn(*a)                                   # rozgrzewka (pierwsze wywołanie = kompilacja!)
    t = [0.0] * powt
    for i in range(powt):
        t0 = time.perf_counter(); fn(*a); t[i] = time.perf_counter() - t0
    return sorted(t)[powt // 2]              # mediana

# %% [markdown]
# ## 1. Krok dostępu: ta sama liczba dodawań, inna odległość między odczytami

# %%
@njit(cache=True)
def suma_co_k(a, k, n_odczytow):
    s = 0.0
    for j in range(n_odczytow):
        s += a[j * k]
    return s

N_ODCZYTOW = 262_144                          # 256 tys. odczytów, zawsze tyle samo
a = np.ones(N_ODCZYTOW * 512)                 # 1 GB double: nawet największy krok nie zawija się po tablicy

print(f"{'krok [liczb]':>12} {'krok [B]':>9} {'ns / odczyt':>12}   uwaga")
wyniki_krok = []
for k in [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]:
    dt = czas(suma_co_k, a, k, N_ODCZYTOW)
    ns = dt / N_ODCZYTOW * 1e9
    wyniki_krok.append((k, ns))
    uwaga = {1: "co liczba", 8: "co 64 B = co paczkę (linię)", 512: "co 4 KB = co stronę pamięci"}.get(k, "")
    print(f"{k:>12} {k*8:>9} {ns:>12.2f}   {uwaga}")

# %% [markdown]
# **Co zobaczyć:** od kroku 1 do 8 czas prawie nie rośnie (wszystkie odczyty są z tej samej paczki 64 B
# albo z sąsiedniej, którą sprzęt już ściągnął). Powyżej 8 każdy odczyt to nowa paczka.
# Im większy krok, tym mniej pomaga sprzętowe pobieranie z wyprzedzeniem; przy 4 KB (granica strony pamięci)
# zostaje prawie gołe opóźnienie DRAM. **Liczba dodawań była za każdym razem identyczna.**

# %% [markdown]
# ## 2. Zbiór roboczy: losowe skoki po tablicy o różnym rozmiarze

# %%
@njit(cache=True)
def skacz(nast, n_skokow):
    i = 0
    for _ in range(n_skokow):
        i = nast[i]
    return i

def losowy_cykl(n, rng):
    """Permutacja będąca jednym cyklem: każdy element wskazuje następny, kolejność losowa."""
    p = rng.permutation(n)
    nast = np.empty(n, dtype=np.int64)
    nast[p] = np.roll(p, -1)
    return nast

N_SKOKOW = 2_000_000
rng = np.random.default_rng(0)
print(f"{'rozmiar':>9} {'ns / skok':>10}   {'taktów (przy 4 GHz)':>20}   poziom wg rozmiaru")
wyniki_zbior = []
for kb in [4, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536]:
    n = kb * 1024 // 8
    nast = losowy_cykl(n, rng)
    dt = czas(skacz, nast, N_SKOKOW, powt=3)
    ns = dt / N_SKOKOW * 1e9
    wyniki_zbior.append((kb, ns))
    poziom = next((p for p in ("L1", "L2", "L3") if p in CACHE and kb <= CACHE[p]), "DRAM" if CACHE else "")
    print(f"{kb:>6} KB {ns:>10.1f}   {ns*4:>20.0f}   {poziom}")

# %% [markdown]
# **Co zobaczyć:** schody. Płasko, dopóki tablica mieści się w L1 (32–48 KB), skok, płasko do L2 (1–2 MB),
# skok, płasko do L3 (8–32 MB), skok do ~80–100 ns. Każdy skok to kolejny poziom hierarchii z tabeli na slajdzie.
# Skok jest tu „losowy”, więc pobieranie z wyprzedzeniem nie pomaga: widać gołe opóźnienie każdego poziomu.
# Linie przerywane na wykresie to rozmiary cache odczytane z systemu dla tego procesora.
# Środkowe stopnie bywają rozmyte: na rozmiary cache nakłada się zasięg bufora tłumaczenia adresów (TLB,
# zwykle ~256 KB i ~8 MB przy stronach 4 KB); krawędź L1 i poziom DRAM są zawsze wyraźne.
#
# Porównaj ostatni wiersz (DRAM) z czasem jednego MAC w pętli Pythona z ćwiczeń 0 (~64–120 ns):
# **interpreter Pythona i odczyt z DRAM kosztują tyle samo.**

# %%
try:
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    ks, ns1 = zip(*wyniki_krok); ax[0].plot([k * 8 for k in ks], ns1, "o-", color="#A71930")
    ax[0].set_xscale("log", base=2); ax[0].set_xlabel("krok [B]"); ax[0].set_ylabel("ns na odczyt"); ax[0].set_title("krok dostępu")
    ax[0].axvline(64, color="#999", ls="--"); ax[0].text(70, max(ns1) * 0.9, "64 B", color="#666")
    ax[0].axvline(4096, color="#999", ls="--"); ax[0].text(4400, max(ns1) * 0.9, "4 KB", color="#666")
    kbs, ns2 = zip(*wyniki_zbior); ax[1].plot(kbs, ns2, "o-", color="#00693C")
    ax[1].set_xscale("log", base=2); ax[1].set_xlabel("rozmiar tablicy [KB]"); ax[1].set_ylabel("ns na skok"); ax[1].set_title("zbiór roboczy")
    for i, (p, kb) in enumerate(sorted(CACHE.items())):          # linie z prawdziwych rozmiarów cache tej maszyny
        ax[1].axvline(kb, color="#999", ls="--")
        ax[1].text(kb * 1.08, max(ns2) * (0.92 - 0.1 * i), f"{p} {kb} KB" if kb < 1024 else f"{p} {kb/1024:g} MB", color="#666")
    fig.suptitle(NAZWA_CPU, fontsize=10, color="#555")
    plt.tight_layout(); plt.savefig("W2_pokaz.png", dpi=110); plt.show()
except ImportError:
    pass

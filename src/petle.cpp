// Trzy wersje mnożenia macierzy z dokładnie taką kolejnością dostępów jak w symulatorze (cache_sym.py).
//
// Kompilacja (GCC/clang):  g++ -std=c++17 -O3 -march=native petle.cpp -o petle
//            float:        g++ -std=c++17 -O3 -march=native -DTYP=float petle.cpp -o petle_f
// MSVC:                    cl /O2 /std:c++17 /EHsc petle.cpp      (float: dodaj /DTYP=float)
//
// Użycie:   ./petle N wariant [T]     wariant: naiwny | ikj | kafelki (wtedy T, np. 32)
//           ./petle test              sprawdza zgodność wszystkich wersji z naiwną dla kilku N
// Wynik:    linia CSV jak na lab 1:   CSV;cpp;<wariant>;N;czas_s;gflops   (czas = mediana)
//           i linia z adresami tablic: ADRESY;N;<bajtów na liczbę>;A;B;C  (dla symuluj.py --adresy)
//
// Jeśli wolisz mierzyć swoim matmul.cpp z lab 1, sprawdź, czy kolejność pętli jest taka sama
// (zwłaszcza w kafelkach): symulator musi odtwarzać dokładnie ten kod, który mierzysz.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#ifndef TYP
#define TYP double
#endif
using T_el = TYP;

// i-j-k: suma w zmiennej, jeden zapis C[i,j]
void mnoz_naiwny(const T_el* A, const T_el* B, T_el* C, int N) {
    for (int i = 0; i < N; ++i)
        for (int j = 0; j < N; ++j) {
            T_el s = 0;
            for (int k = 0; k < N; ++k) s += A[(size_t)i * N + k] * B[(size_t)k * N + j];
            C[(size_t)i * N + j] = s;
        }
}

// i-k-j: C wyzerowane wcześniej (poza pomiarem)
void mnoz_ikj(const T_el* A, const T_el* B, T_el* C, int N) {
    for (int i = 0; i < N; ++i)
        for (int k = 0; k < N; ++k) {
            const T_el a = A[(size_t)i * N + k];
            for (int j = 0; j < N; ++j) C[(size_t)i * N + j] += a * B[(size_t)k * N + j];
        }
}

// kafelki T x T: bloki ii, kk, jj, w środku i-k-j; C wyzerowane wcześniej
void mnoz_kafelki(const T_el* A, const T_el* B, T_el* C, int N, int T) {
    for (int ii = 0; ii < N; ii += T)
        for (int kk = 0; kk < N; kk += T)
            for (int jj = 0; jj < N; jj += T) {
                const int i_do = std::min(ii + T, N), k_do = std::min(kk + T, N), j_do = std::min(jj + T, N);
                for (int i = ii; i < i_do; ++i)
                    for (int k = kk; k < k_do; ++k) {
                        const T_el a = A[(size_t)i * N + k];
                        for (int j = jj; j < j_do; ++j) C[(size_t)i * N + j] += a * B[(size_t)k * N + j];
                    }
            }
}

static void licz(const std::string& w, const T_el* A, const T_el* B, T_el* C, int N, int T) {
    if (w == "naiwny") mnoz_naiwny(A, B, C, N);
    else if (w == "ikj") mnoz_ikj(A, B, C, N);
    else if (w == "kafelki") mnoz_kafelki(A, B, C, N, T);
    else { std::fprintf(stderr, "nieznany wariant: %s\n", w.c_str()); std::exit(2); }
}

static void wypelnij(std::vector<T_el>& v, unsigned ziarno) {
    for (auto& x : v) { ziarno = ziarno * 1664525u + 1013904223u; x = (T_el)((ziarno >> 8) % 1000) / 1000; }
}

static int test() {
    for (int N : {1, 7, 33, 64, 100}) {
        std::vector<T_el> A(N * N), B(N * N), C0(N * N), C(N * N);
        wypelnij(A, 1); wypelnij(B, 2);
        mnoz_naiwny(A.data(), B.data(), C0.data(), N);
        for (auto [w, T] : {std::pair<std::string, int>{"ikj", 0}, {"kafelki", 8}, {"kafelki", 32}, {"kafelki", 5}}) {
            std::fill(C.begin(), C.end(), T_el(0));
            licz(w, A.data(), B.data(), C.data(), N, T);
            double maks = 0;
            for (int i = 0; i < N * N; ++i) maks = std::max(maks, (double)std::fabs(C[i] - C0[i]));
            if (maks > 1e-3 * N) { std::printf("BLAD: %s T=%d N=%d, roznica %g\n", w.c_str(), T, N, maks); return 1; }
        }
    }
    std::printf("OK: ikj i kafelki zgodne z naiwnym\n");
    return 0;
}

int main(int argc, char** argv) {
    if (argc >= 2 && std::strcmp(argv[1], "test") == 0) return test();
    if (argc < 3) { std::fprintf(stderr, "uzycie: %s N naiwny|ikj|kafelki [T]   albo   %s test\n", argv[0], argv[0]); return 2; }
    const int N = std::atoi(argv[1]);
    const std::string w = argv[2];
    const int T = argc >= 4 ? std::atoi(argv[3]) : 32;
    std::vector<T_el> A((size_t)N * N), B((size_t)N * N), C((size_t)N * N);
    wypelnij(A, 1); wypelnij(B, 2);

    std::vector<double> czasy;
    double suma_kontrolna = 0, laczny = 0;
    // pierwsze wywołanie jest rozgrzewką; potem powtórzenia, aż łącznie >= 2 s i co najmniej 5 pomiarów
    for (int r = 0; r < 1000 && (czasy.size() < 5 || laczny < 2.0); ++r) {
        std::fill(C.begin(), C.end(), T_el(0));
        auto t0 = std::chrono::steady_clock::now();
        licz(w, A.data(), B.data(), C.data(), N, T);
        double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        suma_kontrolna += C[(size_t)(r % N) * N + (r * 7) % N];   // kompilator nie może usunąć liczenia
        if (r > 0) { czasy.push_back(dt); laczny += dt; }
        if (r == 0 && dt > 20) { czasy.push_back(dt); break; }    // bardzo wolny wariant: jeden pomiar
    }
    std::sort(czasy.begin(), czasy.end());
    const double med = czasy[czasy.size() / 2];
    const std::string nazwa = w == "kafelki" ? "kafelki" + std::to_string(T) : w;
    std::fprintf(stderr, "%s N=%d typ=%s: mediana %.4f s z %zu (min %.4f, maks %.4f), suma kontrolna %g\n",
                 nazwa.c_str(), N, sizeof(T_el) == 4 ? "float" : "double", med, czasy.size(), czasy.front(),
                 czasy.back(), suma_kontrolna);
    std::printf("CSV;cpp;%s;%d;%.6f;%.3f\n", nazwa.c_str(), N, med, 2.0 * N * N * (double)N / med / 1e9);
    // gdzie system położył tablice: symulator może użyć tych adresów zamiast założenia (symuluj.py --adresy)
    std::printf("ADRESY;%d;%zu;%llu;%llu;%llu\n", N, sizeof(T_el), (unsigned long long)(uintptr_t)A.data(),
                (unsigned long long)(uintptr_t)B.data(), (unsigned long long)(uintptr_t)C.data());
    return 0;
}

#!/usr/bin/env python3
"""Parte I - Calculos de los Problemas 1 y 3 (Amdahl, Gustafson, speedup y eficiencia)."""
import numpy as np

print("Problema 1 - Amdahl y Gustafson con f = 0.05 (f = fraccion serial)")
f = 0.05
amdahl = lambda p, f: 1 / (f + (1 - f) / p)
gustafson = lambda p, f: p - f * (p - 1)
print(f"  S_Amdahl(24)    = 1/({f} + {1-f}/24) = {amdahl(24, f):.4f}")
print(f"  S_Amdahl(inf)   = 1/f = {1/f:.1f}")
print(f"  E_Amdahl(24)    = {amdahl(24, f)/24:.4f}")
print(f"  S_Gustafson(24) = 24 - {f}*23 = {gustafson(24, f):.4f}")

print("\nProblema 3 - Speedup, eficiencia y fraccion serial efectiva")
p = np.array([1, 4, 16, 24])
t = np.array([100.0, 30.0, 11.0, 9.0])
S = t[0] / t
E = S / p
print(f"  {'p':>3} {'t (s)':>6} {'S':>7} {'E':>6} {'f(p) despejada':>15}")
for pi, ti, Si, Ei in zip(p, t, S, E):
    fp = (1 / Si - 1 / pi) / (1 - 1 / pi) if pi > 1 else float("nan")
    print(f"  {pi:>3} {ti:>6.0f} {Si:>7.3f} {Ei:>6.3f} {fp:>15.4f}")
x = 1 - 1 / p[1:]
y = 1 / S[1:] - 1 / p[1:]
f_ls = np.sum(x * y) / np.sum(x * x)
print(f"  E < 0.5 a partir de p = {p[E < 0.5].min()}")
print(f"  f efectiva (minimos cuadrados, 1/S - 1/p = f(1 - 1/p)) = {f_ls:.4f}")
print(f"  -> S maximo de Amdahl = 1/f = {1/f_ls:.1f}")
# p a partir del cual E < 0.5 segun el modelo ajustado
pp = np.arange(1, 200)
print(f"  Modelo ajustado: E(p) < 0.5 desde p = {pp[amdahl(pp, f_ls)/pp < 0.5].min()}")

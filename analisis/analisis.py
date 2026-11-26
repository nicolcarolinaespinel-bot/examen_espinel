#!/usr/bin/env python3
"""
Analisis del examen final de Computacion Cientifica (benchmarking de VASP en Granado).

Lee datos/resultados.csv (generado por analisis/recolectar.sh) y produce:
  - analisis/figuras/*.png   graficas de las Partes A, B y C
  - analisis/tablas/*.csv    tablas resumen (media y desviacion estandar)
  - un resumen en pantalla con los numeros que van en el reporte

Uso (desde la raiz del repositorio):
    python3 analisis/analisis.py

Solo necesita numpy y matplotlib.
"""
import csv
import os
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(RAIZ, "datos", "resultados.csv")
FIG = os.path.join(RAIZ, "analisis", "figuras")
TAB = os.path.join(RAIZ, "analisis", "tablas")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

EPS = 2.0 ** -52          # epsilon de maquina en doble precision, real(8)
AZUL, NARANJA, AQUA, GRIS = "#257de0", "#f47230", "#00b894", "#8a8a8a"

plt.rcParams.update({
    "figure.dpi": 150, "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6, "axes.axisbelow": True, "lines.linewidth": 2,
    "legend.frameon": False,
})

# --------------------------------------------------------------------------
# Lectura: agrupa las repeticiones por (tarea, caso)
# --------------------------------------------------------------------------
datos = defaultdict(list)
with open(CSV) as f:
    for fila in csv.DictReader(f):
        if not fila["tiempo_s"]:          # corridas canceladas o fallidas
            continue
        datos[(fila["tarea"], fila["caso"])].append({
            "t": float(fila["tiempo_s"]),
            "E": float(fila["energia_eV"]) if fila["energia_eV"] else np.nan,
            "mem": float(fila["mem_max_kb"]) / 1024 if fila["mem_max_kb"] else np.nan,  # MB
            "it": int(fila["n_iter"]),
        })


ATIPICOS = []   # repeticiones descartadas (criterio documentado abajo)


def resumen(tarea, caso):
    """Media, desviacion estandar y n de los tiempos de un caso.
    Criterio de valores atipicos (solo con >= 3 repeticiones): se descarta una
    repeticion que tarde mas de 1.5 veces la mediana del caso (contencion por
    otros jobs en el nodo). Las descartadas se listan al final."""
    reps = datos[(tarea, caso)]
    t = np.array([r["t"] for r in reps])
    if len(t) >= 3:
        med = np.median(t)
        ok = t <= 1.5 * med
        for r, bueno in zip(reps, ok):
            if not bueno and (tarea, caso, r["t"]) not in ATIPICOS:
                ATIPICOS.append((tarea, caso, r["t"]))
        reps = [r for r, bueno in zip(reps, ok) if bueno]
        t = t[ok]
    s = t.std(ddof=1) if len(t) > 1 else 0.0
    return t.mean(), s, len(t), reps


def barrido(tarea, ps):
    m, s, n = zip(*[resumen(tarea, f"p{p}")[:3] for p in ps])
    return np.array(m), np.array(s), np.array(n)


def ajuste_amdahl(p, S):
    """Ajusta la fraccion serial f de S(p) = 1/[f + (1-f)/p] por minimos cuadrados.
    Se linealiza: 1/S - 1/p = f (1 - 1/p), una recta por el origen."""
    x = 1 - 1 / p
    y = 1 / S - 1 / p
    return float(np.sum(x * y) / np.sum(x * x))


def amdahl(p, f):
    return 1 / (f + (1 - f) / p)


def guardar_tabla(nombre, encabezado, filas):
    with open(os.path.join(TAB, nombre), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(encabezado)
        w.writerows(filas)


# ==========================================================================
# PARTE A - Escalamiento fuerte: MPI (A.1) vs OpenMP (A.2, modulo V2)
# ==========================================================================
P = np.array([1, 2, 4, 8, 12, 16, 24])
modos = {
    "MPI": ("parteA_mpi", AZUL, "o"),
    "OpenMP": ("A2_V2", NARANJA, "s"),
}
resA = {}
print("=" * 70)
print("PARTE A - Escalamiento fuerte")
print("=" * 70)
filasA = []
for nombre, (tarea, color, marca) in modos.items():
    t, s, n = barrido(tarea, P)
    S = t[0] / t
    sS = S * np.sqrt((s[0] / t[0]) ** 2 + (s / t) ** 2)   # propagacion de errores
    E = S / P
    sE = sS / P
    f = ajuste_amdahl(P, S)
    resA[nombre] = dict(t=t, s=s, S=S, sS=sS, E=E, sE=sE, f=f, color=color, marca=marca)
    debajo = P[E < 0.5]
    print(f"\n{nombre}:  fraccion serial ajustada f = {f:.3f}  ->  S(inf) = {1/f:.1f}")
    print(f"  E(p) < 0.5 a partir de p = {debajo.min() if len(debajo) else '-'}")
    print(f"  {'p':>3} {'t medio (s)':>12} {'desv (s)':>9} {'n':>2} {'S':>6} {'E':>6}")
    for i, p in enumerate(P):
        print(f"  {p:>3} {t[i]:>12.1f} {s[i]:>9.1f} {n[i]:>2} {S[i]:>6.2f} {E[i]:>6.2f}")
        filasA.append([nombre, p, f"{t[i]:.1f}", f"{s[i]:.1f}", n[i],
                       f"{S[i]:.3f}", f"{sS[i]:.3f}", f"{E[i]:.3f}", f"{sE[i]:.3f}"])
guardar_tabla("parteA_escalamiento_fuerte.csv",
              ["modo", "p", "t_medio_s", "t_desv_s", "n", "S", "S_desv", "E", "E_desv"], filasA)

# Hyperthreading: en Granado, p CPUs de Slurm = max(1, p/2) nucleos fisicos
# (cada nucleo se entrega con sus dos hilos). Eficiencia por nucleo fisico:
C = np.maximum(1, P // 2)
print("\nMPI por nucleo fisico (c = max(1, p/2)):")
rM = resA["MPI"]
mask = P != 2            # p = 2 usa el mismo nucleo fisico que p = 1
fC = ajuste_amdahl(C[mask].astype(float), rM["S"][mask])
for i, p in enumerate(P):
    print(f"  p={p:>2}  c={C[i]:>2}  S={rM['S'][i]:5.2f}  E_fisica = S/c = {rM['S'][i]/C[i]:4.2f}")
print(f"  Amdahl contra nucleos fisicos (sin p=2): f = {fC:.3f} -> S(inf) = {1/fC:.1f}")

pf = np.linspace(1, 24, 200)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
ax1.plot(pf, pf, "--", color=GRIS, lw=1.2, label="Ideal S = p")
for nombre, r in resA.items():
    ax1.errorbar(P, r["S"], yerr=r["sS"], fmt=r["marca"] + "-", color=r["color"],
                 ms=6, capsize=3, label=f"{nombre} (medido)")
    ax1.plot(pf, amdahl(pf, r["f"]), ":", color=r["color"], lw=1.5,
             label=f"{nombre}: Amdahl, f = {r['f']:.2f}")
ax1.set(xlabel="p (CPUs asignadas por Slurm)", ylabel="Aceleración S(p) = t(1)/t(p)",
        title="Aceleración", xticks=P, ylim=(0, 12))
ax1.legend(fontsize=8, loc="upper left")
ax2.axhline(1, ls="--", color=GRIS, lw=1.2, label="Ideal E = 1")
ax2.axhline(0.5, ls=":", color=GRIS, lw=1, label="Umbral E = 0.5")
for nombre, r in resA.items():
    ax2.errorbar(P, r["E"], yerr=r["sE"], fmt=r["marca"] + "-", color=r["color"],
                 ms=6, capsize=3, label=nombre)
ax2.set(xlabel="p (CPUs asignadas por Slurm)", ylabel="Eficiencia E(p) = S(p)/p",
        title="Eficiencia paralela", xticks=P, ylim=(0, 1.15))
ax2.legend(fontsize=8, loc="upper right", bbox_to_anchor=(1, 0.92))
fig.suptitle("Parte A - Escalamiento fuerte, Fe$_2$Br$_2$O (malla 6×6×1, 500 eV)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "A_speedup_eficiencia.png"))
plt.close(fig)

# Figura: eficiencia MPI por nucleo fisico
fig, ax = plt.subplots(figsize=(6, 4))
cf = np.linspace(1, 12, 100)
ax.plot(cf, cf, "--", color=GRIS, lw=1.2, label="Ideal")
ax.errorbar(C[mask], rM["S"][mask], yerr=rM["sS"][mask], fmt="o-", color=AZUL, ms=6,
            capsize=3, label="MPI, contra núcleos físicos")
ax.plot(cf, amdahl(cf, fC), ":", color=AZUL, lw=1.5, label=f"Amdahl, f = {fC:.2f}")
ax.set(xlabel="Núcleos físicos c = p/2", ylabel="Aceleración S", xticks=[1, 2, 4, 6, 8, 12],
       title="A.3 - MPI medido contra núcleos físicos (hyperthreading)")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "A3_nucleos_fisicos.png"))
plt.close(fig)

# Figura complementaria: OpenMP antes y despues de corregir OpenBLAS
fig, ax = plt.subplots(figsize=(6, 4))
for tarea, etiq, color, marca in [
        ("parteA_omp", "Módulo original (OpenBLAS con hilos anidados)", GRIS, "x"),
        ("parteA_omp2", "Original + OPENBLAS_NUM_THREADS=1", AQUA, "^"),
        ("A2_V2", "Módulo V2 (OpenBLAS recompilado)", NARANJA, "s")]:
    ps = [p for p in P if (tarea, f"p{p}") in datos]
    t, s, _ = barrido(tarea, ps)
    ax.errorbar(ps, t, yerr=s, fmt=marca + "-", color=color, ms=6, capsize=3, label=etiq)
ax.set(xlabel="Hilos OpenMP", ylabel="Tiempo de pared (s)", xticks=P,
       title="A.2 - Diagnóstico de OpenMP")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "A2_diagnostico_openmp.png"))
plt.close(fig)

# ==========================================================================
# PARTE B.1 - Escalamiento debil (KPAR = p, malla 4 x 4p x 1, ISYM = 0)
# ==========================================================================
PB = np.array([1, 4, 12, 24])
t, s, n = barrido("B1_debil", PB)
Ew = t[0] / t
sEw = Ew * np.sqrt((s[0] / t[0]) ** 2 + (s / t) ** 2)
mem = np.array([np.mean([r["mem"] for r in resumen("B1_debil", f"p{p}")[3]]) for p in PB])
print("\n" + "=" * 70)
print("PARTE B.1 - Escalamiento debil")
print("=" * 70)
print(f"  {'p':>3} {'t (s)':>8} {'desv':>6} {'Ew':>5} {'mem/proceso (MB)':>17} {'mem total (GB)':>15}")
filasB1 = []
for i, p in enumerate(PB):
    tot = mem[i] * p / 1024
    print(f"  {p:>3} {t[i]:>8.0f} {s[i]:>6.0f} {Ew[i]:>5.2f} {mem[i]:>17.0f} {tot:>15.1f}")
    filasB1.append([p, f"{t[i]:.1f}", f"{s[i]:.1f}", n[i], f"{Ew[i]:.3f}",
                    f"{sEw[i]:.3f}", f"{mem[i]:.0f}", f"{tot:.2f}"])
guardar_tabla("B1_escalamiento_debil.csv",
              ["p", "t_medio_s", "t_desv_s", "n", "Ew", "Ew_desv",
               "mem_por_proceso_MB", "mem_total_estimada_GB"], filasB1)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
ax1.axhline(1, ls="--", color=GRIS, lw=1.2, label="Ideal")
ax1.errorbar(PB, Ew, yerr=sEw, fmt="o-", color=AZUL, ms=6, capsize=3, label="Medido (MPI, KPAR = p)")
ax1.set(xlabel="p (procesos MPI)", ylabel="Eficiencia débil Ew = t(1)/t(p)",
        title="Eficiencia débil", xticks=PB, ylim=(0, 1.15))
ax1.legend(fontsize=8)
ax2.bar([str(p) for p in PB], mem * PB / 1024, color=AZUL, width=0.6)
ax2.axhline(62600 / 1024, ls="--", color=GRIS, lw=1.2)
ax2.text(-0.4, 62600 / 1024 + 1, "Límite de la QOS (62 600 MB)", fontsize=8, color="#555555")
ax2.set(xlabel="p (procesos MPI)", ylabel="Memoria total estimada (GB)",
        title="Memoria: (máx. por proceso) × p")
fig.suptitle("Parte B.1 - Escalamiento débil (malla 4 × 4p × 1)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "B1_escalamiento_debil.png"))
plt.close(fig)

# ==========================================================================
# PARTE B.2 - Hibrido MPI x OpenMP con 24 CPUs (modulo V2)
# ==========================================================================
combos = ["24x1", "12x2", "8x3", "6x4", "4x6", "2x12", "1x24"]
print("\n" + "=" * 70)
print("PARTE B.2 - Hibrido, 24 CPUs")
print("=" * 70)
filasB2, tb, sb = [], [], []
for c in combos:
    m, sd, nn, reps = resumen("B2_V2", c)
    N = int(c.split("x")[0])
    memp = np.mean([r["mem"] for r in reps])
    tb.append(m)
    sb.append(sd)
    filasB2.append([c, f"{m:.1f}", f"{sd:.1f}", nn, f"{memp:.0f}", f"{memp * N / 1024:.2f}"])
    print(f"  {c:>5}  t = {m:7.1f} ± {sd:5.1f} s   mem/proceso = {memp:5.0f} MB   "
          f"mem total ≈ {memp * N / 1024:5.2f} GB")
mejor = combos[int(np.argmin(tb))]
print(f"  Combinacion mas rapida: {mejor}")
guardar_tabla("B2_hibrido.csv",
              ["MPIxOpenMP", "t_medio_s", "t_desv_s", "n", "mem_por_proceso_MB",
               "mem_total_estimada_GB"], filasB2)

fig, ax = plt.subplots(figsize=(7, 4))
colores = [AZUL if c != mejor else NARANJA for c in combos]
ax.bar(combos, tb, yerr=sb, color=colores, capsize=3, width=0.6)
for i, v in enumerate(tb):
    ax.text(i, v + sb[i] + 20, f"{v:.0f} s", ha="center", fontsize=8)
ax.set(xlabel="Procesos MPI × hilos OpenMP (24 CPUs)", ylabel="Tiempo de pared (s)",
       title="B.2 - Configuraciones híbridas (la más rápida en naranja)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "B2_hibrido.png"))
plt.close(fig)

# ==========================================================================
# PARTE C.1 - Reproducibilidad numerica respecto a p = 1
# ==========================================================================
print("\n" + "=" * 70)
print("PARTE C.1 - Reproducibilidad (energia total, MPI)")
print("=" * 70)
E1 = datos[("parteA_mpi", "p1")][0]["E"]
filasC1 = []
for p in P:
    r = datos[("parteA_mpi", f"p{p}")][0]
    dE = r["E"] - E1
    rel = abs(dE) / (abs(E1) * EPS)
    filasC1.append([p, f"{r['E']:.8f}", f"{dE:.2e}", f"{rel:.2e}", r["it"]])
    marca = "  <- pedido en C.1" if p in (1, 4, 16, 24) else ""
    print(f"  p={p:>2}  E = {r['E']:.8f} eV  dE = {dE:+.1e} eV  "
          f"|dE|/(|E1| eps) = {rel:8.2e}  iteraciones = {r['it']}{marca}")
resol = 1e-8 / (abs(E1) * EPS)
print(f"  Resolucion de salida de VASP (1e-8 eV) = {resol:.2e} eps_mach relativos")
# OpenMP: misma energia que p = 1 con cualquier numero de hilos?
eomp = {round(r["E"], 8) for (tarea, _), reps in datos.items() if tarea == "A2_V2" for r in reps}
print(f"  OpenMP (V2): valores distintos de energia entre todos los p = {len(eomp)}")
guardar_tabla("C1_reproducibilidad.csv",
              ["p_MPI", "E_eV", "dE_vs_p1_eV", "dE_rel_en_eps_mach", "n_iter_SCF"], filasC1)

# ==========================================================================
# PARTE C.2 - Precision vs costo (ENCUT y malla k, 1 nucleo)
# ==========================================================================
print("\n" + "=" * 70)
print("PARTE C.2 - Precision vs costo")
print("=" * 70)
enc = {}
for c in ["E350", "E400", "E450", "E550", "E600", "E700"]:
    r = datos[("C2_encut", c)][0]
    enc[int(c[1:])] = (r["E"], r["t"])
r500 = resumen("parteA_mpi", "p1")
enc[500] = (r500[3][0]["E"], r500[0])        # el caso base sale de la Parte A (p = 1)
Eref = enc[700][0]
filasC2 = []
print("  ENCUT (eV)  t (s)   |E - E(700)| (meV/atomo)")
for e in sorted(enc):
    E, tt = enc[e]
    err = abs(E - Eref) * 1000 / 5
    filasC2.append(["ENCUT", e, f"{tt:.1f}", f"{E:.8f}", f"{err:.3f}"])
    print(f"  {e:>9}  {tt:6.0f}   {err:8.3f}")
kk = {}
for c in ["k6", "k9", "k12"]:
    r = datos[("calibracion", c)][0]
    kk[int(c[1:])] = (r["E"], r["t"])
print("  Malla k     t (s)   |E - E(12x12)| (meV/atomo)")
for k in sorted(kk):
    E, tt = kk[k]
    err = abs(E - kk[12][0]) * 1000 / 5
    filasC2.append(["kmesh", f"{k}x{k}x1", f"{tt:.1f}", f"{E:.8f}", f"{err:.4f}"])
    print(f"  {k:>2}x{k:<2}x1    {tt:6.0f}   {err:8.4f}")
guardar_tabla("C2_precision_costo.csv",
              ["parametro", "valor", "t_s", "E_eV", "error_meV_por_atomo"], filasC2)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
es = [e for e in sorted(enc) if e != 700]
ax1.plot([enc[e][1] for e in es], [abs(enc[e][0] - Eref) * 1000 / 5 for e in es],
         "o", color=AZUL, ms=7)   # puntos sin unir: el tiempo no crece monotono con ENCUT
for e in es:
    ax1.annotate(f"{e} eV", (enc[e][1], abs(enc[e][0] - Eref) * 1000 / 5),
                 textcoords="offset points", xytext=(5, 5), fontsize=8)
ax1.axhline(1, ls=":", color=GRIS, lw=1)
ax1.text(ax1.get_xlim()[0], 1.1, " 1 meV/átomo", fontsize=8, color="#555555")
ax1.set(xlabel="Tiempo en 1 núcleo (s)", ylabel="|E − E(700 eV)| (meV/átomo)",
        title="ENCUT (malla 6×6×1)", yscale="log")
ks = [6, 9]
ax2.plot([kk[k][1] for k in ks], [abs(kk[k][0] - kk[12][0]) * 1000 / 5 for k in ks],
         "s-", color=NARANJA, ms=6)
for k in ks:
    ax2.annotate(f"{k}×{k}×1", (kk[k][1], abs(kk[k][0] - kk[12][0]) * 1000 / 5),
                 textcoords="offset points", xytext=(5, 5), fontsize=8)
ax2.set(xlabel="Tiempo en 1 núcleo (s)", ylabel="|E − E(12×12×1)| (meV/átomo)",
        title="Malla k (500 eV)", yscale="log")
fig.suptitle("Parte C.2 - Error frente a costo de cómputo", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "C2_precision_costo.png"))
plt.close(fig)

print("\nRepeticiones descartadas como atipicas (> 1.5 x mediana):")
for a in ATIPICOS:
    print(f"  {a[0]} {a[1]}: {a[2]:.1f} s")
print(f"\nFiguras en {FIG}\nTablas en {TAB}")

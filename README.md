# Examen final — Benchmarking de paralelismo de VASP en Granado-HPC

**Autora:** Nicole Espinel · Introducción a la Computación Científica · Universidad del Norte (nov. 2026)
**Ruta:** A (DFT con VASP) · **Sistema:** monocapa Fe₂Br₂O, AFM en damero, PBE+U

El reporte completo está en `reporte/informe.pdf` (fuente: `reporte/informe.tex`).

## Software y entorno

| Elemento | Versión / valor |
|---|---|
| VASP | 6.3.0 |
| Módulo MPI (A.1, B.1, C.2) | `vasp/6.3.0-gnu9-openmp` |
| Módulo OpenMP e híbrido (A.2, B.2) | `vasp/6.3.0-gnu9-openmpV2` (OpenBLAS recompilado) |
| Pila del módulo | gnu9/9.3.0, openmpi4/4.1.2, openblas 0.3.17, scalapack 2.1.0, fftw 3.3.8 (openmp), hdf5 1.10.6 |
| POTCAR (no incluido por licencia) | `PAW_PBE Fe 06Sep2000`, `PAW_PBE Br 06Sep2000`, `PAW_PBE O 08Apr2002`, concatenados en ese orden |
| Cluster | Granado-HPC, nodos granado-compute-16/17 (reserva de grupo `halzate_10`), particiones `phys_fast` y `phys_general` |
| Análisis | Python 3 con numpy y matplotlib |

## Estructura

```
entradas/   INCAR, POSCAR, KPOINTS del caso base (ENCUT 500 eV, malla 6x6x1, NBANDS 24)
slurm/      scripts sbatch, lanzadores y salidas .out de Slurm
  calibracion.sh       Tarea 0: mallas 6/9/12 en 1 CPU
  job_A.sh, lanzar_A.sh  Parte A (MPI y primer barrido OpenMP)
  test_omp.sh          diagnóstico de hilos anidados de OpenBLAS
  bind.sh              amarrador de afinidad: asigna a cada rango MPI un bloque de CPUs
                       dentro de Cpus_allowed_list (taskset + OMP_PLACES)
  job_BC.sh, lanzar_fila2.sh  B.1 (débil) y C.2 (ENCUT)
  job_V2.sh, lanzar_V2.sh     A.2 y B.2 con el módulo V2
datos/      una carpeta por corrida (INCAR, KPOINTS, OSZICAR, vasp.log, time.log, afinidad.log)
  resultados.csv           tiempos, energías, memoria e iteraciones de todas las corridas
  sacct_consumo.txt        registro de consumo (sacct)
  evidencia_bind_to_core.txt  prueba de --bind-to core (amarre fuera de las CPUs de Slurm)
analisis/   recolectar.sh (datos -> resultados.csv), analisis.py (figuras y tablas)
teoria/     parte1.py y su salida (Parte I)
reporte/    informe.tex e informe.pdf
```

Carpetas con datos que **no** forman parte del resultado final, conservadas como evidencia del diagnóstico:
- `datos/parteA/omp/`: primer barrido OpenMP con el módulo original. OpenBLAS creaba hilos anidados y no hubo aceleración.
- `datos/parteA/omp2/`: el mismo barrido con `OPENBLAS_NUM_THREADS=1`, antes de existir el módulo V2.
- `datos/B2_hibrido/`: prueba híbrida con el módulo original.

## Cómo reproducir

```bash
# 0. Entradas: copiar el POTCAR (Fe, Br, O) a entradas/
cd slurm
sbatch calibracion.sh          # Tarea 0 (3 jobs de 1 CPU)
bash lanzar_A.sh               # A.1 MPI (usar solo los jobs mpi)
bash lanzar_fila2.sh           # B.1 débil y C.2 ENCUT
bash lanzar_V2.sh              # A.2 OpenMP y B.2 híbrido con el módulo V2
cd ..
bash analisis/recolectar.sh    # -> datos/resultados.csv
python3 analisis/analisis.py   # -> analisis/figuras/*.png y analisis/tablas/*.csv
python3 teoria/parte1.py       # Parte I
```

Notas importantes para Granado:
- Lanzar con `mpirun -np $SLURM_NTASKS`: con `srun` el binario falla (OpenMPI sin soporte PMI de Slurm).
- Exportar `OPENBLAS_NUM_THREADS=1` en toda corrida con OpenMP.
- Slurm entrega `p` CPUs como `p/2` núcleos físicos (hyperthreading).
- Los trabajos corren de a uno por "fila" (`--job-name=examen --dependency=singleton`) para no ocupar la reserva del grupo.

## Consumo

151.2 h-núcleo de benchmarking (de 250). Las pruebas y el barrido OpenMP afectado por el módulo defectuoso suman 131.1 h-núcleo y, por indicación del docente, no cuentan. Detalle en la sección 6 del reporte.

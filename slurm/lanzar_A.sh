#!/bin/bash
for p in 1 2 4 8 12 16 24; do
  for r in 1 2 3; do
    sbatch --job-name=A_mpi_p${p}_r${r} --ntasks=$p --cpus-per-task=1 \
           --export=ALL,MODO=mpi,P=$p,R=$r job_A.sh
    sbatch --job-name=A_omp_p${p}_r${r} --ntasks=1 --cpus-per-task=$p \
           --export=ALL,MODO=omp,P=$p,R=$r job_A.sh
  done
done

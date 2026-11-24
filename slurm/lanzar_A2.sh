#!/bin/bash
for p in 1 2 4 8 12 16 24; do
  for r in 1 2; do
    sbatch --job-name=examen --dependency=singleton --ntasks=1 --cpus-per-task=$p \
           --export=ALL,MODO=omp2,P=$p,R=$r job_A.sh
  done
done

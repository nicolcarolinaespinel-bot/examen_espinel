#!/bin/bash
for r in 1 2; do
  if [ $r = 1 ]; then F=examen; else F=examen2; fi
  for c in "24 1" "12 2" "8 3" "6 4" "4 6" "2 12" "1 24"; do
    set -- $c
    sbatch --job-name=$F --dependency=singleton --ntasks=$1 --cpus-per-task=$2 \
           --export=ALL,TAREA=B2_V2,CASO=${1}x${2},R=$r job_V2.sh
  done
  for p in 1 2 4 8 12 16 24; do
    sbatch --job-name=$F --dependency=singleton --ntasks=1 --cpus-per-task=$p \
           --export=ALL,TAREA=A2_V2,CASO=p${p},R=$r job_V2.sh
  done
done

#!/bin/bash
# 1) Prueba B.2 hibrido: 4 procesos x 6 hilos
sbatch --job-name=examen2 --dependency=singleton --ntasks=4 --cpus-per-task=6 \
       --export=ALL,TAREA=B2_hibrido,CASO=4x6,R=1 job_BC.sh
# 2) Resto de B.1 debil (2 repeticiones; p4_r1 ya esta corriendo)
for c in "1 1" "1 2" "4 2" "12 1" "12 2" "24 1" "24 2"; do
  set -- $c; p=$1; r=$2
  sbatch --job-name=examen2 --dependency=singleton --ntasks=$p --cpus-per-task=1 \
         --export=ALL,TAREA=B1_debil,CASO=p${p},P=$p,R=$r job_BC.sh
done
# 3) C.2 barrido de ENCUT
for e in 350 400 450 550 600 700; do
  sbatch --job-name=examen2 --dependency=singleton --ntasks=1 --cpus-per-task=1 \
         --export=ALL,TAREA=C2_encut,CASO=E${e},E=$e,R=1 job_BC.sh
done

#!/bin/bash
# Asigna a cada proceso MPI su propio bloque de nucleos fisicos (afinidad B.2)
expandir() { local out=() r i; IFS=, read -ra partes <<< "$1"
  for r in "${partes[@]}"; do
    if [[ $r == *-* ]]; then for ((i=${r%-*}; i<=${r#*-}; i++)); do out+=($i); done
    else out+=($r); fi
  done; echo "${out[@]}"; }
TODAS=($(expandir $(awk '/Cpus_allowed_list/{print $2}' /proc/self/status)))
FISICOS=(); for c in "${TODAS[@]}"; do (( c < 36 )) && FISICOS+=($c); done
R=${OMPI_COMM_WORLD_LOCAL_RANK:-0}
T=${OMP_NUM_THREADS:-1}
MIOS=("${FISICOS[@]:$((R*T)):$T}")
LISTA=$(IFS=,; echo "${MIOS[*]}")
PL=$(printf "{%s}," "${MIOS[@]}"); export OMP_PLACES=${PL%,}
export OMP_PROC_BIND=close
echo "rango $R -> nucleos $LISTA" >> afinidad.log
exec taskset -c $LISTA "$@"

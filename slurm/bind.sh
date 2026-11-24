#!/bin/bash
# Asigna a cada proceso MPI un bloque propio de CPUs logicas, agrupadas por nucleo fisico
expandir() { local out=() r i; IFS=, read -ra partes <<< "$1"
  for r in "${partes[@]}"; do
    if [[ $r == *-* ]]; then for ((i=${r%-*}; i<=${r#*-}; i++)); do out+=($i); done
    else out+=($r); fi
  done; echo "${out[@]}"; }
TODAS=($(expandir $(awk '/Cpus_allowed_list/{print $2}' /proc/self/status)))
# Orden: nucleo primario seguido de su gemelo de hyperthreading (c y c+36)
ORDEN=()
for c in "${TODAS[@]}"; do
  if (( c < 36 )); then
    ORDEN+=($c)
    for g in "${TODAS[@]}"; do (( g == c+36 )) && ORDEN+=($g); done
  fi
done
R=${OMPI_COMM_WORLD_LOCAL_RANK:-0}
T=${OMP_NUM_THREADS:-1}
MIOS=("${ORDEN[@]:$((R*T)):$T}")
if [ ${#MIOS[@]} -eq 0 ]; then
  echo "rango $R: sin CPUs asignadas, corre sin amarre" >> afinidad.log
  exec "$@"
fi
LISTA=$(IFS=,; echo "${MIOS[*]}")
PL=$(printf "{%s}," "${MIOS[@]}"); export OMP_PLACES=${PL%,}
export OMP_PROC_BIND=close
echo "rango $R -> CPUs $LISTA" >> afinidad.log
exec taskset -c $LISTA "$@"

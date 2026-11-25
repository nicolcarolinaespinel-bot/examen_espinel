#!/bin/bash
# Recolecta tiempo, energia, memoria e iteraciones de todas las corridas -> datos/resultados.csv
cd "$(dirname "$0")/.."
SAL=datos/resultados.csv
echo "tarea,caso,rep,tiempo_s,energia_eV,mem_max_kb,n_iter" > $SAL
for d in datos/calibracion/* datos/parteA/*/* datos/A2_V2/* datos/B1_debil/* datos/B2_hibrido/* datos/B2_V2/* datos/C2_encut/*; do
  [ -f $d/time.log ] || continue
  t=$(dirname ${d#datos/} | tr / _)
  b=$(basename $d)
  if [[ $b == *_r* ]]; then caso=${b%_r*}; rep=${b##*_r}; else caso=$b; rep=1; fi
  tiempo=$(cat $d/time.log)
  energia=$(grep "free  energy   TOTEN" $d/OUTCAR 2>/dev/null | tail -1 | awk '{print $5}')
  mem=$(grep "Maximum memory used" $d/OUTCAR 2>/dev/null | awk '{print $5}')
  niter=$(grep -c "DAV:" $d/OSZICAR 2>/dev/null)
  echo "$t,$caso,$rep,$tiempo,$energia,$mem,$niter" >> $SAL
done
echo "Filas: $(($(wc -l < $SAL) - 1))"

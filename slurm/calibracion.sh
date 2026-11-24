#!/bin/bash
#SBATCH --job-name=calib
#SBATCH --partition=phys_fast
#SBATCH --reservation=halzate_10
#SBATCH --array=0-2
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=calib_%A_%a.out

module load vasp/6.3.0-gnu9-openmp
export OMP_NUM_THREADS=1

MALLAS=(6 9 12)
N=${MALLAS[$SLURM_ARRAY_TASK_ID]}
DIR=$SLURM_SUBMIT_DIR/../datos/calibracion/k${N}
mkdir -p $DIR
cp $SLURM_SUBMIT_DIR/../entradas/{INCAR,POSCAR,POTCAR} $DIR/
cat > $DIR/KPOINTS << EOF
Gamma-centered ${N}x${N}x1
0
Gamma
${N} ${N} 1
0 0 0
EOF

cd $DIR
echo "Nodo: $SLURM_NODELIST  Malla: ${N}x${N}x1  Inicio: $(date)"
grep Cpus_allowed_list /proc/self/status
TIMEFORMAT='%R'
{ time mpirun --bind-to none -np $SLURM_NTASKS vasp_std > vasp.log 2>&1 ; } 2> time.log
echo "Fin: $(date)"

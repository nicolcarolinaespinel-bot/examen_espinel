#!/bin/bash
#SBATCH --partition=phys_fast
#SBATCH --reservation=halzate_10
#SBATCH --nodes=1
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=A_%x_%j.out

module load vasp/6.3.0-gnu9-openmp
export OPENBLAS_NUM_THREADS=1
export OMP_STACKSIZE=512m

DIR=$SLURM_SUBMIT_DIR/../datos/parteA/${MODO}/p${P}_r${R}
mkdir -p $DIR
cp $SLURM_SUBMIT_DIR/../entradas/{INCAR,POSCAR,POTCAR,KPOINTS} $DIR/
cd $DIR

if [ "$MODO" = "mpi" ]; then
    export OMP_NUM_THREADS=1
    NP=$SLURM_NTASKS
else
    export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
    export OMP_PLACES=cores
    export OMP_PROC_BIND=close
    NP=1
fi

echo "Modo=$MODO p=$P rep=$R Nodo=$SLURM_NODELIST NP=$NP OMP=$OMP_NUM_THREADS Inicio=$(date)"
grep Cpus_allowed_list /proc/self/status
TIMEFORMAT='%R'
{ time mpirun --bind-to none -np $NP vasp_std > vasp.log 2>&1 ; } 2> time.log
echo "Fin=$(date)"

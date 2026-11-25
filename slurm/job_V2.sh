#!/bin/bash
#SBATCH --partition=phys_fast
#SBATCH --reservation=halzate_10
#SBATCH --nodes=1
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=V2_%x_%j.out

module load vasp/6.3.0-gnu9-openmpV2
DIR=$SLURM_SUBMIT_DIR/../datos/${TAREA}/${CASO}_r${R}
mkdir -p $DIR
cp $SLURM_SUBMIT_DIR/../entradas/{INCAR,POSCAR,POTCAR,KPOINTS} $DIR/
cd $DIR

#--------------------------------------------------------------
# OpenMP Configuration (correo del profesor, 24-nov-2026)
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
export OMP_STACKSIZE=512m
export OMP_PROC_BIND=close
export OMP_PLACES=cores
export OPENBLAS_NUM_THREADS=1
export OMP_NESTED=FALSE
ulimit -s unlimited
#--------------------------------------------------------------

echo "Tarea=$TAREA caso=$CASO rep=$R NP=$SLURM_NTASKS OMP=$OMP_NUM_THREADS Nodo=$SLURM_NODELIST Inicio=$(date)"
grep Cpus_allowed_list /proc/self/status
TIMEFORMAT='%R'
{ time mpirun -np $SLURM_NTASKS --bind-to none $SLURM_SUBMIT_DIR/bind.sh vasp_std > vasp.log 2>&1 ; } 2> time.log
echo "Fin=$(date)"

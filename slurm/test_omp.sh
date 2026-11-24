#!/bin/bash
#SBATCH --job-name=examen
#SBATCH --dependency=singleton
#SBATCH --partition=phys_fast
#SBATCH --reservation=halzate_10
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=test_omp_%j.out

module load vasp/6.3.0-gnu9-openmp
grep Cpus_allowed_list /proc/self/status
for V in v0_1hilo v1_actual v2_blas1; do
  D=$SLURM_SUBMIT_DIR/../datos/test_omp/$V; mkdir -p $D; cd $D
  cp $SLURM_SUBMIT_DIR/../entradas/{INCAR,POSCAR,POTCAR,KPOINTS} .
  sed -i "s/^NELM .*/NELM    = 6/" INCAR; echo "NELMIN  = 6" >> INCAR
  unset OMP_PLACES OMP_PROC_BIND OPENBLAS_NUM_THREADS OMP_STACKSIZE
  case $V in
    v0_1hilo)  export OMP_NUM_THREADS=1 ;;
    v1_actual) export OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close ;;
    v2_blas1)  export OMP_NUM_THREADS=4 OMP_PLACES=cores OMP_PROC_BIND=close \
                      OPENBLAS_NUM_THREADS=1 OMP_STACKSIZE=512m ;;
  esac
  TIMEFORMAT='%R'
  { time mpirun --bind-to none -np 1 vasp_std > vasp.log 2>&1 ; } 2> time.log
  echo "$V  $(cat time.log) s"
done

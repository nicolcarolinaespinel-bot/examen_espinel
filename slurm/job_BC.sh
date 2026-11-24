#!/bin/bash
#SBATCH --partition=phys_general
#SBATCH --reservation=halzate_10
#SBATCH --nodes=1
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --output=BC_%x_%j.out

module load vasp/6.3.0-gnu9-openmp
export OPENBLAS_NUM_THREADS=1
export OMP_STACKSIZE=512m
DIR=$SLURM_SUBMIT_DIR/../datos/${TAREA}/${CASO}_r${R}
mkdir -p $DIR
cp $SLURM_SUBMIT_DIR/../entradas/{INCAR,POSCAR,POTCAR,KPOINTS} $DIR/
cd $DIR
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}

if [ "$TAREA" = "B1_debil" ]; then
    printf "Debil p=$P\n0\nGamma\n4 $((4*P)) 1\n0 0 0\n" > KPOINTS
    sed -i "s/KPAR = 1/KPAR = $P/" INCAR
    echo "ISYM = 0" >> INCAR
elif [ "$TAREA" = "C2_encut" ]; then
    sed -i "s/^ENCUT.*/ENCUT   = $E/" INCAR
fi

echo "Tarea=$TAREA caso=$CASO rep=$R Nodo=$SLURM_NODELIST NP=$SLURM_NTASKS OMP=$OMP_NUM_THREADS Inicio=$(date)"
grep Cpus_allowed_list /proc/self/status
TIMEFORMAT='%R'
{ time mpirun --bind-to none -np $SLURM_NTASKS $SLURM_SUBMIT_DIR/bind.sh vasp_std > vasp.log 2>&1 ; } 2> time.log
echo "Fin=$(date)"

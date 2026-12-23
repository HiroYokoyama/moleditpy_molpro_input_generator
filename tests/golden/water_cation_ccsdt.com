***,Water cation CCSD(T)
memory,32,m
symmetry,nosym
angstrom
geometry={
3
Water cation CCSD(T)
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
{hf; wf,charge=1,spin=1}
{uccsd(t)}

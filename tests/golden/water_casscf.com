***,Water CASSCF
symmetry,nosym
angstrom
geometry={
3
Water CASSCF
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
{hf}
{casscf; closed,2; occ,7; wf,10,1,0}

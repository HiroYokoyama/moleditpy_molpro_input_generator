***,Water TS search
symmetry,nosym
angstrom
geometry={
3
Water TS search
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
{hf}
optg,root=2,method=qsd

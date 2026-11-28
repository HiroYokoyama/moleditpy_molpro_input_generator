***,Water COSMO
symmetry,nosym
angstrom
geometry={
3
Water COSMO
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
{ks,b3lyp; cosmo,epsilon=78.39}

***,Water analysis
symmetry,nosym
angstrom
geometry={
3
Water analysis
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
gprint,basis,orbitals
{hf}
pop
{property; orbital; density; dm; qm}

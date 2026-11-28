***,Water EOM-CCSD
symmetry,nosym
angstrom
geometry={
3
Water EOM-CCSD
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=cc-pVDZ
{hf}
{ccsd; eom,-4.1}

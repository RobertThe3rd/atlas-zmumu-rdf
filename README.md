# Reconstructing the Z boson in ATLAS Open Data

A reproducible study of the dimuon mass spectrum in 13 TeV proton collisions using PyROOT and RDataFrame. This independent educational analysis uses the [ATLAS 2020 two-lepton release](https://opendata.cern.ch/record/15003) (DOI 10.7483/OPENDATA.ATLAS.GQ1W.I9VI).

## Linux Mint setup

Run the installer only if Miniforge is missing. These commands assume the default installation directory.

```bash
curl -fL -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash "Miniforge3-$(uname)-$(uname -m).sh"
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda create -y -n atlas-root --override-channels -c conda-forge python=3.11 root pyyaml
conda activate atlas-root
python -c 'import ROOT, yaml; print(ROOT.gROOT.GetVersion(), ROOT.RDataFrame(1).Count().GetValue())'
```

The last number should be 1. This runs a real event loop over one empty row. In a fresh Bash session repeat the source and activation commands. Keeping ROOT and its C++ libraries together avoids conflicts with system Python.

## Obtain and inspect the two samples

From the repository root, download about 4.77 GB once. Check each file against CERN's Adler-32 before opening it. The Git ignore rules keep local datasets and intermediate files out of ordinary commits.

```bash
mkdir -p data plots
for f in data_A.2lep.root mc_361107.Zmumu.2lep.root; do
  curl -fL --retry 3 "https://opendata.cern.ch/record/15003/files/$f" -o "data/$f.part" && mv "data/$f.part" "data/$f"
done
python - <<'PY'
import zlib
for name, expected in [('data_A', 0xe20f6177), ('mc_361107.Zmumu', 0xa2573825)]:
    checksum = 1
    with open(f'data/{name}.2lep.root', 'rb') as stream:
        while block := stream.read(1048576):
            checksum = zlib.adler32(block, checksum)
    assert checksum == expected, name
    print(name, hex(checksum))
PY
rootls -t data/data_A.2lep.root
rootls -t data/mc_361107.Zmumu.2lep.root
python src/inspect_tree.py data/*.2lep.root
```

Look for the tree named `mini`. The first 1,000 collision events give a median lepton transverse momentum of 39,415 in raw units. The release stores energies and momenta in MeV, so this corresponds to 39.4 GeV. The median check catches gross scale mistakes but cannot establish units by itself.

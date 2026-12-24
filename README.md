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

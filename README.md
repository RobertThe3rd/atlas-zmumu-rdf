# Reconstructing the Z boson in ATLAS Open Data

A reproducible study of the dimuon mass spectrum in 13 TeV proton collisions using PyROOT and RDataFrame. This independent educational analysis uses the [ATLAS 2020 two-lepton release](https://opendata.cern.ch/record/15003) (DOI 10.7483/OPENDATA.ATLAS.GQ1W.I9VI).

## Reconstructed spectrum

The selection retains **245,484 collision events** and **19,271,862 simulated events**. Both spectra peak in the same bin at **90.75 GeV**. After normalization the integrated data/MC ratio is 0.997 from 85 to 95 GeV and 1.156 from 60 to 75 GeV. The excess in the lower sideband shows where the single simulated process falls short.

![Dimuon spectrum with the data fit and a data-to-simulation ratio](plots/zmumu.png)

[Vector PDF](plots/zmumu.pdf) · [Analysis configuration](config/cuts.yaml) · [Event selection](src/analyze.py) · [Fit and plot](src/fit_and_plot.py)

### Fit to collision data

The most populated 0.5 GeV bin contains 16,024 collision events and 15,995 weighted simulation events. The model fails the goodness-of-fit test, so the following values describe this reconstruction and fit range. They cannot support a precision mass, width or detector calibration claim.

| Parameter | Fit ± formal statistical error (GeV) | [PDG 2022](https://pdg.lbl.gov/2022/download/db2022.pdf#page=13) benchmark (GeV) | Fit − benchmark (GeV) |
|---|---:|---:|---:|
| Peak position | 90.735 ± 0.007 | 91.1876 | −0.452 |
| Lorentzian full width | 3.177 ± 0.037 | 2.4952 | +0.682 |
| Effective Gaussian resolution | 1.666 ± 0.020 | — | — |

The fit uses 60 bins from 75 to 105 GeV. A Voigt profile combines a Breit–Wigner line shape with Gaussian smearing. A positive exponential approximates the smooth continuum over this interval. ROOT averages the model across each bin and minimizes χ² using counting errors. The least populated fit bin contains 305 events.

**χ²/ndf = 606.83/54 = 11.24**, with p ≈ 1.6 × 10⁻⁹⁴. A valid model would give a reduced χ² near 1 with standard deviation √(2/54) ≈ 0.19. The minimizer converged, but its local errors omit model and detector systematics. The fitted width and resolution are strongly anticorrelated (ρ = −0.866). Photon radiation from muons can shift events to lower mass. The symmetric profile also neglects variations in detector resolution, acceptance, parton luminosities and photon–Z interference. A precision extraction would require a radiative line shape and a calibrated detector response.

### Cutflow

Each row gives cumulative event counts before weighting. The histograms use weighted simulation.

| Selection | Data | MC (unweighted) |
|---|---:|---:|
| Input | 668,152 | 22,122,816 |
| Muon trigger | 325,321 | 22,121,141 |
| Exactly two leptons | 323,818 | 22,011,894 |
| Complete vectors | 323,818 | 22,011,894 |
| Two muons | 306,600 | 21,960,503 |
| Opposite charge | 303,614 | 21,947,568 |
| Both pT > 25 GeV | 259,282 | 19,907,621 |
| Both abs(eta) < 2.5 | 254,087 | 19,580,222 |
| 60 to 120 GeV | 245,484 | 19,271,862 |

## Event selection

1. The muon trigger selects collisions recorded by a muon trigger path. It does not establish which reconstructed muon fired it.
2. Requiring exactly two leptons in the inclusive two-lepton skim gives an unambiguous pair. A length check protects against indexing incomplete vectors.
3. Particle type 13 selects muons. Opposite charge is required for a neutral parent.
4. Both muons must exceed 25 GeV transverse momentum to suppress soft backgrounds and reduce sensitivity to the trigger turn-on. The pseudorapidity cut keeps them inside the central tracking acceptance.
5. Add the two four-momenta and evaluate the invariant mass, √((E₁+E₂)² − |**p**₁+**p**₂|²), in natural units. The 60–120 GeV range includes the peak and sidebands.

### Simulation and normalization

The generator weight carries each event's contribution. Pileup, electron, muon and lepton trigger scale factors correct differences between simulation and data. The electron factor is normally unity here. Multiply by the cross section in pb and luminosity in pb⁻¹, then divide by the generated sum of weights before the skim. [ATLAS sample metadata](https://github.com/atlas-outreach-data-tools/atlas-outreach-PyROOT-framework-13tev/blob/master/Plotting/infofile.py) identifies sample 361107. The [ATLAS teaching notebook](https://github.com/atlas-outreach-data-tools/notebooks-collection-opendata/blob/0f22ce63a88ea56a1123bcc698e99fad39b74d66/13-TeV-examples/uproot_python/HZZAnalysis.ipynb) uses approximately 0.5 fb⁻¹ for period A.

By default the weighted MC integral is matched to data in 80 ≤ m < 100 GeV. The scale factor is 223,611 / 206,178.87 = 1.08455. Luminosity cancels, so this tests shape only. Set `shape_only: false` for an approximate rate comparison. The simulation includes a single dimuon sample and omits other backgrounds. Ratio errors propagate data counts and summed squared MC weights with the normalization held fixed. They omit the resulting bin correlations and systematic uncertainties.

## Reproduction

Tested on Linux Mint 22.3 with Python 3.11 and ROOT 6.42.02. The two input files require 4.77 GB in addition to the software environment. The published plot and table use the default configuration.

```bash
git clone https://github.com/RobertThe3rd/atlas-zmumu-rdf.git
cd atlas-zmumu-rdf
```

### Linux Mint setup

Run the installer only if Miniforge is missing. These commands assume the default installation directory.

```bash
curl -fL -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash "Miniforge3-$(uname)-$(uname -m).sh"
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda create -y -n atlas-root --override-channels -c conda-forge python=3.11 root=6.42.02 pyyaml
conda activate atlas-root
python -c 'import ROOT, yaml; print(ROOT.gROOT.GetVersion(), ROOT.RDataFrame(1).Count().GetValue())'
```

The last number should be 1. This runs a real event loop over one empty row. In a fresh Bash session repeat the source and activation commands. Keeping ROOT and its C++ libraries together avoids conflicts with system Python.

### Obtain and inspect the two samples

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

### Run the analysis

```bash
python src/analyze.py
python src/fit_and_plot.py
cat data/cutflow.md data/fit.json
```

Edit [cuts.yaml](config/cuts.yaml) to repeat the analysis with different thresholds. Rerun both scripts after every change. Two ROOT workers limit memory use on small laptops.

## Validation

An independent TTree::Draw calculation using the expanded invariant-mass formula reproduced both collision counts (245,484 selected and 223,611 in the normalization window). For the first 100 selected pairs, summing Cartesian four-momentum components agreed with the vector implementation to within 2 × 10⁻¹² GeV. The following regression checks apply to the default configuration. They test reproducibility separately from the statistical quality of the fit.

```bash
python - <<'PY'
import json, math, ROOT
from pathlib import Path

with ROOT.TFile.Open("data/histograms.root") as f:
    data, mc = f.Get("data"), f.Get("mc")
    assert data.Integral() == 245484
    for h in (data, mc):
        assert h.GetNbinsX() == 120 and h.GetSumw2N() > 0
        assert math.isclose(h.Integral(h.FindBin(80.), h.FindBin(100.)-1), 223611)
        print(h.GetName(), "peak bin center (GeV)", h.GetBinCenter(h.GetMaximumBin()))
        assert 89 < h.GetBinCenter(h.GetMaximumBin()) < 93
        for i in range(1, 121):
            assert h.GetBinContent(i) > 0 and math.isfinite(h.GetBinError(i))
fit = json.loads(Path("data/fit.json").read_text())
assert fit["ndf"] == 54 and 90 < fit["mass"][0] < 92
for suffix in ("png", "pdf"):
    assert Path(f"plots/zmumu.{suffix}").stat().st_size > 10000
print("Regression checks passed")
PY
```

Data credit goes to the ATLAS Collaboration. This project is independent of ATLAS and CERN.

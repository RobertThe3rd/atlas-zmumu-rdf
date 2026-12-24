"""Run from any directory using the repository's cuts.yaml."""

import json
import math
from pathlib import Path

import ROOT as R
import yaml

BASE = Path(__file__).resolve().parents[1]
C = yaml.safe_load((BASE / "config/cuts.yaml").read_text())
LO, HI = C["mass_GeV"]
STEP = C["bin_GeV"]
BINS = round((HI - LO) / STEP)


def setup():
    if C["n_leptons"] != 2 or not C["opposite_charge"]:
        raise ValueError("This analysis requires exactly two opposite-charge leptons")
    if C["lumi_pb_inv"] <= 0 or not math.isclose(BINS * STEP, HI - LO):
        raise ValueError("Check luminosity and histogram edges")
    for key in ["normalize_GeV", "fit_GeV"]:
        a, b = C[key]
        if not LO <= a < b <= HI or any(
            abs((x - LO) / STEP - round((x - LO) / STEP)) > 1e-8 for x in (a, b)
        ):
            raise ValueError(f"{key} must align with histogram bins")
    R.ROOT.EnableImplicitMT(C["threads"])
    R.TH1.SetDefaultSumw2(True)
    R.gInterpreter.Declare(r"""
    #include <Math/Vector4D.h>
    #include <ROOT/RVec.hxx>
    using Floats = ROOT::VecOps::RVec<float>;
    double dimuonMass(const Floats& pt, const Floats& eta,
                      const Floats& phi, const Floats& energy) {
        auto mu = [&](int i) {
            return ROOT::Math::PtEtaPhiEVector(pt[i]*0.001, eta[i],
                                               phi[i], energy[i]*0.001);
        };
        return (mu(0) + mu(1)).M();
    }
    """)


def sample(key):
    df = R.RDataFrame(C["tree"], str(BASE / C[key]))
    required = {
        C["trigger"],
        "lep_n",
        "lep_pt",
        "lep_eta",
        "lep_phi",
        "lep_E",
        "lep_type",
        "lep_charge",
    }
    factors = [
        "mcWeight",
        "scaleFactor_PILEUP",
        "scaleFactor_ELE",
        "scaleFactor_MUON",
        "scaleFactor_LepTRIGGER",
        "XSection",
    ]
    if key == "mc":
        required.update(factors + ["SumWeights", "channelNumber"])
    missing = required - set(map(str, df.GetColumnNames()))
    if missing:
        raise KeyError(missing)
    if key == "mc":
        with R.TFile.Open(str(BASE / C[key])) as source:
            tree = source.Get(C["tree"])
            tree.GetEntry(0)
            if (
                tree.channelNumber != 361107
                or not math.isfinite(tree.SumWeights)
                or tree.SumWeights <= 0
                or not tree.XSection > 0
            ):
                raise ValueError("Unexpected MC metadata")
            print(
                "DSID, cross section (pb), sum weights:",
                tree.channelNumber,
                tree.XSection,
                tree.SumWeights,
                flush=True,
            )
    total = df.Count()
    d = df.Filter(f"{C['trigger']} == 1", "Muon trigger")
    d = d.Filter(f"lep_n == {C['n_leptons']}", "Exactly two leptons")
    d = d.Filter(
        " && ".join(
            f"{v}.size() == 2"
            for v in sorted(required)
            if v.startswith("lep_") and v != "lep_n"
        ),
        "Complete vectors",
    )
    pid = C["abs_pdg_id"]
    d = d.Filter(f"lep_type[0] == {pid} && lep_type[1] == {pid}", "Two muons")
    d = d.Filter("lep_charge[0]*lep_charge[1] < 0", "Opposite charge")
    pt, eta = C["pt_min_GeV"], C["abs_eta_max"]
    d = d.Filter(
        f"lep_pt[0] > {pt * 1000} && lep_pt[1] > {pt * 1000}", f"Both pT > {pt} GeV"
    )
    d = d.Filter(
        f"abs(lep_eta[0]) < {eta} && abs(lep_eta[1]) < {eta}", f"Both abs(eta) < {eta}"
    )
    d = d.Define("mass", "dimuonMass(lep_pt, lep_eta, lep_phi, lep_E)")
    d = d.Filter(f"mass >= {LO} && mass < {HI}", f"{LO} to {HI} GeV")
    weight = "1.0"
    if key == "mc":
        weight = f"{C['lumi_pb_inv']:.12e} * " + " * ".join(factors) + " / SumWeights"
    d = d.Define("weight", weight)
    report = d.Report()
    action = d.Histo1D((key, "", BINS, LO, HI), "mass", "weight")
    hist = action.GetValue().Clone()
    hist.SetDirectory(0)
    print(key, total.GetValue(), flush=True)
    report.Print()
    rows = {
        "Input": int(total.GetValue()),
        **{cut.GetName(): int(cut.GetPass()) for cut in report},
    }
    if not math.isfinite(hist.Integral()) or hist.Integral() <= 0:
        raise ValueError(f"Invalid {key} integral")
    return hist, rows


def window(hist):
    a, b = C["normalize_GeV"]
    return hist.Integral(hist.FindBin(a), hist.FindBin(b) - 1)


def main():
    setup()
    data, dc = sample("data")
    mc, mc_counts = sample("mc")
    before = window(mc)
    if not all(math.isfinite(x) and x > 0 for x in (before, window(data))):
        raise ValueError("Invalid normalization window")
    scale = window(data) / before if C["shape_only"] else 1.0
    print(f"Window data {window(data)}, weighted MC {before}, scale {scale}")
    mc.Scale(scale)
    out = BASE / C["output"]
    with R.TFile.Open(str(out), "RECREATE") as f:
        data.Write("data")
        mc.Write("mc")
        f.WriteObject(R.TObjString(json.dumps(C, sort_keys=True)), "config")
    table = ["| Selection | Data | MC (unweighted) |", "|---|---:|---:|"]
    table += [f"| {name} | {n:,} | {mc_counts[name]:,} |" for name, n in dc.items()]
    out.with_name("cutflow.md").write_text("\n".join(table) + "\n")
    print("\n".join(table))


if __name__ == "__main__":
    main()

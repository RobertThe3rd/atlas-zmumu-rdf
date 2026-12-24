"""Discover trees and branch types, then check energy scales on actual leptons."""

import argparse
from statistics import median

import ROOT


def inspect(path):
    with ROOT.TFile.Open(path) as source:
        for key in source.GetListOfKeys():
            print(path, key.GetName(), key.GetClassName())
            if not ROOT.gROOT.GetClass(key.GetClassName()).InheritsFrom("TTree"):
                continue
            tree = source.Get(key.GetName())
            print(f"{tree.GetEntries():,} entries")
            names = set()
            for branch in tree.GetListOfBranches():
                name = branch.GetName()
                names.add(name)
                print(
                    name,
                    branch.GetClassName()
                    or branch.GetListOfLeaves().At(0).GetTypeName(),
                )
            for name in ("lep_pt", "lep_E"):
                if name not in names:
                    continue
                n = tree.Draw(name, "", "goff", 1000)
                if n <= 0:
                    raise ValueError(f"No values for {name}")
                typical = median(tree.GetV1()[i] for i in range(n))
                print(
                    f"{name} median {typical:.2f} raw, {typical / 1000:.3f} GeV if MeV"
                )
                if not 1000 < typical < 1e6:
                    raise ValueError("Check units before converting to GeV")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    for filename in parser.parse_args().files:
        inspect(filename)

"""Fit binned data and plot the simulation comparison using ROOT."""

import json
import math

import ROOT as R

from analyze import BASE, HI, LO, STEP, C, window

R.gROOT.SetBatch(True)
R.gStyle.SetOptStat(0)
R.gStyle.SetEndErrorSize(0)
R.gStyle.SetErrorX(0)


def fit(data):
    low, high = C["fit_GeV"]
    # The Gaussian parameter is sigma. The Lorentzian parameter is full width.
    f = R.TF1(
        "model", "[0]*TMath::Voigt(x-[1],[3],[2],5)+[4]*exp([5]*(x-90))", low, high
    )
    f.SetParNames("Area times bin width", "M", "Gamma", "sigma", "Continuum", "Slope")
    f.SetParameters(
        data.Integral() * STEP,
        C["pdg_GeV"]["mass"],
        C["pdg_GeV"]["width"],
        1.6,
        data.GetMaximum() * 0.006,
        -0.07,
    )
    for k, a, b in [
        (1, low, high),
        (2, 0.01, 10),
        (3, 0.01, 10),
        (4, 0, data.GetMaximum()),
        (5, -1, 1),
    ]:
        f.SetParLimits(k, a, b)
    f.SetNpx(1000)
    # I averages the prediction over each bin, R enforces the fit range.
    res = data.Fit(f, "SIRNQ")
    if int(res) or not res.IsValid() or res.CovMatrixStatus() != 3:
        raise RuntimeError(
            f"Fit status {int(res)}, covariance status {res.CovMatrixStatus()}"
        )
    values = {}
    for i, name in enumerate(("mass", "width", "sigma"), 1):
        x, dx = f.GetParameter(i), f.GetParError(i)
        ref = C["pdg_GeV"].get(name)
        values[name] = [x, dx]
        print(
            f"{name} = {x:.5f} +/- {dx:.5f} GeV",
            f"reference {ref:.4f}, difference {x - ref:+.5f} GeV" if ref else "",
        )
    chi, n = f.GetChisquare(), f.GetNDF()
    values.update(chi2=chi, ndf=n, p=f.GetProb(), correlation=res.Correlation(2, 3))
    print(f"chi2/ndf = {chi:.2f}/{n} = {chi / n:.3f}, p = {f.GetProb():.3g}")
    if f.GetProb() < 0.01:
        print(
            "WARNING: Poor goodness of fit. Interpret parameters as effective shape values only."
        )
    print(f"Expected spread of reduced chi2 under the model = {math.sqrt(2 / n):.3f}")
    print(f"Width-resolution correlation = {res.Correlation(2, 3):.3f}")
    print("Background:", f.GetParameter(4), f.GetParameter(5))
    (BASE / C["output"]).with_name("fit.json").write_text(json.dumps(values, indent=2))
    return f


def plot(data, mc, model):
    c = R.TCanvas("z", "", 960, 900)
    top = R.TPad("top", "", 0, 0.29, 1, 1)
    bottom = R.TPad("bottom", "", 0, 0, 1, 0.29)
    for pad in (top, bottom):
        pad.SetLeftMargin(0.145)
        pad.SetRightMargin(0.045)
        pad.SetTicks(1, 1)
        pad.Draw()
    top.SetTopMargin(0.06)
    top.SetBottomMargin(0.018)
    bottom.SetTopMargin(0.035)
    bottom.SetBottomMargin(0.34)
    top.cd()
    mc.SetFillColor(R.TColor.GetColor("#99cadd"))
    mc.SetLineColor(R.TColor.GetColor("#237792"))
    mc.SetLineWidth(2)
    mc.SetMaximum(1.28 * max(data.GetMaximum(), mc.GetMaximum()))
    mc.SetMinimum(0)
    mc.GetXaxis().SetLabelSize(0)
    mc.GetYaxis().SetTitle(f"Events / {STEP:g} GeV")
    mc.GetYaxis().SetTitleSize(0.053)
    mc.GetYaxis().SetLabelSize(0.043)
    mc.GetYaxis().SetTitleOffset(1.35)
    mc.Draw("HIST")
    model.SetLineColor(R.TColor.GetColor("#b83229"))
    model.SetLineWidth(3)
    model.Draw("SAME")
    data.SetMarkerStyle(20)
    data.SetMarkerSize(0.78)
    data.SetLineColor(R.kBlack)
    data.Draw("E1 SAME")
    label = R.TLatex()
    label.SetNDC()
    label.SetTextFont(42)
    label.SetTextSize(0.047)
    label.DrawLatex(0.18, 0.855, "#bf{#it{ATLAS}} Open Data")
    label.SetTextSize(0.036)
    label.DrawLatex(0.18, 0.79, "#sqrt{s} = 13 TeV, 2016 period A")
    label.DrawLatex(0.18, 0.734, "Z/#gamma* #rightarrow #mu^{+}#mu^{-}")
    legend = R.TLegend(0.675, 0.676, 0.939, 0.899)
    legend.SetBorderSize(0)
    legend.SetFillStyle(0)
    legend.SetTextSize(0.035)
    legend.AddEntry(data, "Collision data", "pe")
    legend.AddEntry(
        mc, "Z/#gamma* MC (scaled)" if C["shape_only"] else "Z/#gamma* MC", "f"
    )
    legend.AddEntry(model, "Voigt + exponential", "l")
    legend.Draw()
    top.RedrawAxis()
    bottom.cd()
    ratio = data.Clone("ratio")
    ratio.SetDirectory(0)
    ratio.Divide(mc)
    ratio.SetTitle(";m_{#mu#mu} [GeV];Data / MC")
    for ax in (ratio.GetXaxis(), ratio.GetYaxis()):
        ax.SetTitleSize(0.122)
        ax.SetLabelSize(0.10)
    ratio.GetXaxis().SetTitleOffset(1.1)
    ratio.GetYaxis().SetTitleOffset(0.58)
    ratio.GetYaxis().SetNdivisions(505)
    # Preserve the full uncertainties in sparsely populated sidebands.
    extent = max(
        abs(ratio.GetBinContent(i) - 1) + ratio.GetBinError(i)
        for i in range(1, ratio.GetNbinsX() + 1)
    )
    half_range = max(0.2, math.ceil(5.25 * extent) / 5)
    ratio.SetMinimum(1 - half_range)
    ratio.SetMaximum(1 + half_range)
    ratio.Draw("E1")
    line = R.TLine(LO, 1, HI, 1)
    line.SetLineStyle(2)
    line.SetLineColor(R.kGray + 2)
    line.Draw()
    ratio.Draw("E1 SAME")
    bottom.RedrawAxis()
    path = BASE / C["plots"]
    path.mkdir(exist_ok=True)
    for ext in ["png", "pdf"]:
        c.SaveAs(str(path / ("zmumu." + ext)))


def main():
    with R.TFile.Open(str(BASE / C["output"])) as source:
        if json.loads(str(source.Get("config").GetString())) != C:
            raise ValueError("Configuration changed. Run analyze.py again.")
        data, mc = source.Get("data"), source.Get("mc")
        if C["shape_only"] and not math.isclose(window(data), window(mc)):
            raise ValueError("Normalization mismatch")
        if any(mc.GetBinContent(i) <= 0 for i in range(1, mc.GetNbinsX() + 1)):
            raise ValueError("Undefined ratio. Use wider mass bins.")
        plot(data, mc, fit(data))


if __name__ == "__main__":
    main()

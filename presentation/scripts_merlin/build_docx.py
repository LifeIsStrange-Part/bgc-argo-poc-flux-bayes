"""Word document for Merlin: posterior tables, corner plots, posterior predictive checks, percentiles, p_B, WAIC/LOO, held-out, PIT, Bayes factors, BIC and K-S."""
import os
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])   # presentation/
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm, Pt

OUT = "for_merlin"
MODELS = ["log-normal", "Student-t", "skew-normal", "skew-t", "two log-normals"]
KEYS = {"log-normal": "5b_multi_lognormal", "Student-t": "5c_multi_student_t", "skew-normal": "5e_multi_skew_normal",
        "skew-t": "5f_multi_skew_t", "two log-normals": "5d_multi_mixture"}

doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = sec.page_height, sec.page_width
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Cm(1.8))
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)
WIDTH = sec.page_width - sec.left_margin - sec.right_margin


def para(text, italic=False, bold=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic, r.bold = italic, bold
    return p


def bullets(items):
    for t in items:
        doc.add_paragraph(t, style="List Bullet")


def table(df, index_name="", size=9):
    t = doc.add_table(rows=1, cols=len(df.columns) + 1)
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    hdr[0].text = index_name
    for j, c in enumerate(df.columns):
        hdr[j + 1].text = str(c)
    for idx, row in df.iterrows():
        cells = t.add_row().cells
        cells[0].text = str(idx)
        for j, v in enumerate(row):
            cells[j + 1].text = str(v)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
    doc.add_paragraph()


def figure(path, caption, width=1.0):
    doc.add_picture(path, width=int(WIDTH * width))
    para(caption, italic=True)


# ---------------------------------------------------------------- header
doc.add_heading("Results for the presentation: five likelihoods with depth", level=0)
para("For Merlin, from Yucan. Everything below uses all 651,590 bins (75,184 BGC-Argo profiles, 100 dbar bins between 100 and 1000 dbar) "
     "and all 4000 posterior draws (4 chains × 1000 after 1000 warm-up, NUTS, adapt_delta 0.9), unless a section says otherwise.")
bullets([
    "Models: ln F ~ D(μ, σ, shape), μ = x · β, ln σ = x · γ, x = (1, T, C, Z, T·C, T·Z, C·Z); T = ln(SST + 2), C = ln(Chl-a), Z = ln(pressure), "
    "each standardized over the 651,590 bins (mean T 2.786, SD 0.805; mean C −1.942, SD 0.793; mean Z 6.151, SD 0.581, i.e. 469 dbar).",
    "D: log-normal (normal on ln F), Student-t (ν), skew-normal (α), Jones–Faddy skew-t (a for the left tail, b for the right tail), "
    "two log-normals (mixture of two normals on ln F, each with its own β and γ; weight λ for component 1; intercepts ordered, μ1 < μ2).",
    "Priors: μ intercept N(1.5, 0.5), μ slopes N(0, 0.3); ln σ intercept N(−0.5, 0.3), ln σ slopes N(0, 0.1); ν ~ Gamma(2, 0.1); "
    "α ~ N(0, 5); a, b ~ Gamma(4, 0.5); λ ~ Beta(2, 2).",
    "Files: GitHub LifeIsStrange-Part/bgc-argo-poc-flux-bayes, folder presentation/result_collection (posterior draws in fits/, "
    "fitted_models.py to load and use them). The tables of this document are also in presentation/for_merlin/*.csv.",
])

# ---------------------------------------------------------------- 0 prediction against measurement
doc.add_heading("0. Prediction against measurement", level=1)
figure("figures/part-10_pred_vs_obs.png",
       "Figure 0. Observed ln F against predicted ln F (median of each bin's predictive distribution, posterior-mean parameters), "
       "log-scaled density of bins; red dashed: 1:1 line. Top left: log-normal fitted to the 200–300 dbar bin only (74,411 bins, no depth term); "
       "other panels: the five models with depth (651,590 bins). r² = squared correlation between observed and predicted ln F.", width=0.75)

# ---------------------------------------------------------------- 1 posterior table
doc.add_heading("1. Posterior mean ± SD of all parameters", level=1)
single = pd.read_csv(f"{OUT}/table_posterior_single_component.csv", index_col=0).fillna("")
table(single, "parameter", size=9)
para("Two log-normals, both components:", bold=True)
table(pd.read_csv(f"{OUT}/table_posterior_two_lognormals.csv", index_col=0), "parameter", size=9)
para("Two log-normals at mean predictors (T = C = Z = 0), ln F scale:", bold=True)
table(pd.read_csv(f"{OUT}/table_two_lognormals_at_mean_predictors.csv", index_col=0), "parameter", size=10)

conv = {}
for n in MODELS:
    s = pd.read_csv(f"fits/summary_{KEYS[n]}.csv", index_col=0)
    div = int(np.load(f"fits/draws_{KEYS[n]}.npz")["divergent"].sum())
    conv[n] = {"parameters": len(s), "max R-hat": f"{s['R_hat'].max():.4f}", "min bulk ESS": f"{s['ESS_bulk'].min():.0f}",
               "min tail ESS": f"{s['ESS_tail'].min():.0f}", "divergent transitions": div}
para("Convergence (all parameters):", bold=True)
table(pd.DataFrame(conv).T, "model", size=10)

# ---------------------------------------------------------------- 2 corner plots
doc.add_heading("2. Corner plots", level=1)
figure("figures/part-10_corner_skew_t.png",
       "Figure 1. Skew-t posterior: μ intercept, ln σ intercept, a (left tail) and b (right tail). Diagonal: histograms of the 4000 draws; "
       "lower panels: draws with contours enclosing about 39% and 86% of them, r = correlation.", width=0.55)
figure(f"{OUT}/corner_two_lognormals.png",
       "Figure 2. Two log-normals posterior at mean predictors: μ1, σ1 (component 1), μ2, σ2 (component 2) and λ (weight of component 1). "
       "Same layout as Figure 1.", width=0.6)

# ---------------------------------------------------------------- 3 posterior predictive histograms
doc.add_heading("3. Observed against posterior predictive histograms, three depth bins", level=1)
figure(f"{OUT}/ppc_hist_3depths.png",
       "Figure 3. Rows: depth bins 100–200 m (75,031 bins), 500–600 m (72,191) and 900–1000 m (69,853). Columns: the five models. "
       "Black: observed count per 0.1 of ln F. Shading: central 68% (dark) and 95% (light) of the counts in 4000 replicated data sets, "
       "one per posterior draw, each simulated on the same bins as the observations. Log y axis.")

# ---------------------------------------------------------------- 4 percentiles
doc.add_heading("4. Percentiles per depth bin", level=1)
para("Flux F in mmol C m⁻² d⁻¹. Observed: percentile of the bins in that depth range. Model: median over the 4000 replicated data sets "
     "of the same percentile; in brackets, model / observed. The 16–84% range over the replicates is in table_percentiles_per_depth.csv.")
pct = pd.read_csv(f"{OUT}/table_percentiles_per_depth.csv")
g = lambda v: f"{v:.3g}"
for qn in ["P0.1", "P1", "P50", "P99", "P99.9"]:
    sub = pct[pct["percentile"] == qn].set_index("depth")
    out = pd.DataFrame({"observed": sub["observed"].map(g)})
    for n in MODELS:
        out[n] = [f"{g(v)} ({r:.2f})" for v, r in zip(sub[n], sub[f"{n} / observed"])]
    para(qn, bold=True)
    table(out, "depth", size=9)
figure("figures/part-11_percentiles_all_bins.png",
       "Figure 4. Model / observed flux at each percentile, per 100 m depth bin, from the posterior-mean parameters (median of 20 simulated "
       "data sets). 1 = equal; grey band ±30%.", width=0.9)

# ---------------------------------------------------------------- 5 p_B
doc.add_heading("5. Tail test p_B (slide 19) for all five models", level=1)
para("For each of the 4000 posterior draws θ: simulate y_rep on all 651,590 bins and compare a test statistic T(y_rep, θ) with T(y, θ). "
     "p_B = share of draws with T(y_rep, θ) ≥ T(y, θ).")
bullets([
    "T1 = P99 − P50 of ln F over all bins (width of the upper tail); same as slide 19.",
    "T2 = share of bins outside the central 99.73% predictive interval of their own distribution under θ (PIT below 0.00135 or above 0.99865). "
    "For the log-normal this is exactly the share of |standardized residual| > 3 on slide 19; for the other models it uses each model's own "
    "predictive distribution, so that skewed and mixture models are tested the same way. Under the model it is 0.0027.",
])
pb = pd.read_csv(f"{OUT}/table_pB.csv", index_col=0)
show = pd.DataFrame({
    "T1 real": pb["P99 − P50 of ln F: real"].map(lambda v: f"{v:.3f}"),
    "T1 replicated (2.5–97.5%)": pb["P99 − P50 of ln F: replicated, 2.5-97.5%"].map(lambda s: "–".join(f"{float(v):.3f}" for v in s.split("–"))),
    "T1 p_B": pb["P99 − P50 of ln F: p_B"].map(lambda v: f"{v:.3f}"),
    "T2 real (median over θ)": pb["share outside the 99.73% interval: real"].map(lambda v: f"{v:.4f}"),
    "T2 replicated (2.5–97.5%)": pb["share outside the 99.73% interval: replicated, 2.5-97.5%"],
    "T2 p_B": pb["share outside the 99.73% interval: p_B"].map(lambda v: f"{v:.3f}"),
})
table(show, "model", size=9)
figure(f"{OUT}/pB_tail_5models.png",
       "Figure 5. One row per model. x: statistic of the replicated data, y: statistic of the real data, one point per posterior draw; "
       "dashed: y = x. Left T1, right T2.", width=0.5)

# ---------------------------------------------------------------- 6 WAIC, LOO, held-out
doc.add_heading("6. WAIC, LOO and held-out floats", level=1)
waic = pd.DataFrame({
    "elpd_WAIC": [-507836.0, -491728.1, -486423.3, -479698.5, -480407.1],
    "p_WAIC": [23.4, 14.8, 25.4, 16.6, 34.9],
    "parameters": [14, 15, 15, 16, 29],
    "difference to skew-t": [-28137.6, -12029.6, -6724.9, 0.0, -708.7],
    "SE of difference": [409.7, 149.2, 369.1, 0.0, 101.3]}, index=MODELS)
para("WAIC (100 evenly spaced posterior draws):", bold=True)
table(waic.map(lambda v: f"{v:,.1f}" if isinstance(v, float) else v), "model", size=10)
loo = pd.read_csv(f"{OUT}/table_loo.csv", index_col=0)
para("PSIS-LOO (1000 evenly spaced posterior draws; p_LOO = lppd − elpd_LOO from the same draws):", bold=True)
lt = pd.DataFrame({"elpd_LOO": loo["elpd_LOO"].map(lambda v: f"{v:,.1f}"), "p_LOO": loo["p_LOO"].map(lambda v: f"{v:.1f}"),
                   f"difference to {loo['elpd_LOO'].idxmax()}": loo["difference to best"].map(lambda v: f"{v:,.1f}"),
                   "SE of difference": loo["SE of difference"].map(lambda v: f"{v:,.1f}"),
                   "bins with Pareto k > 0.7": loo["Pareto k > 0.7"], "max Pareto k": loo["max Pareto k"].map(lambda v: f"{v:.2f}")})
table(lt, "model", size=10)
para("Both standard errors treat the 651,590 bins as independent; bins of one profile and one float are not independent, so these SEs are too small.")
para("Held-out floats (log-normal and Student-t only):", bold=True)
para("71 of 716 floats (67,958 bins) removed at random; both models refitted on the other 90% with the same priors and settings; score = log of the "
     "posterior-averaged predictive density of each held-out bin (200 posterior draws). SE of the difference taken across the 71 floats. "
     "The skew-normal, skew-t and two log-normals were not refitted (their full fits took 21, 273 and 352 min).")
table(pd.DataFrame({"held-out bins": ["67,958", "67,958"], "total log density": ["−51,587.6", "−48,936.2"], "per bin": ["−0.759", "−0.720"]},
                   index=["log-normal", "Student-t"]), "model", size=10)
para("Student-t − log-normal: 2,651 ± 1,010 (SE across floats); Student-t higher on 55 of the 71 floats.")

# ---------------------------------------------------------------- 7 PIT
doc.add_heading("7. PIT and coverage", level=1)
figure("figures/part-10_pit_coverage.png",
       "Figure 6. Left: histogram of the PIT (each bin's predictive CDF at its observation, posterior-mean parameters); dotted: uniform. "
       "Right: share of bins inside the central predictive interval against its nominal level; dotted: y = x.", width=0.8)
pit = pd.DataFrame({"PIT < 0.01": ["0.29%", "0.14%", "1.05%", "0.94%", "0.65%"], "PIT > 0.99": ["2.14%", "1.83%", "1.42%", "1.10%", "0.93%"],
                    "PIT 0.45–0.55": ["10.41%", "9.24%", "10.24%", "9.56%", "9.35%"]}, index=MODELS)
table(pit, "model (expected: 1%, 1%, 10%)", size=10)
para("Posterior draws (presentation/result_collection/fits) and the binned data (presentation/fits/bins_100dbar.parquet, 19.5 MB, not on GitHub) "
     "are available if you want to redo it.")

# ---------------------------------------------------------------- 8 Bayes factors
doc.add_heading("8. Bayes factors", level=1)
para("Yes. Evidence ln Z by the Laplace approximation: ln Z ≈ ln p(y | θ̂) + ln p(θ̂) + (d/2) ln 2π + ½ ln det Σ, with θ̂ the posterior mean "
     "and Σ the posterior covariance of the 4000 draws (two log-normals: 29 parameters, plus ln 2 for the ordered intercepts).")
bf = pd.DataFrame({"ln Z": ["−507,896.5", "−491,797.7", "−486,489.8", "−479,771.8", "−480,516.2"],
                   "ln BF against log-normal": ["0", "16,098.7", "21,406.7", "28,124.7", "27,380.3"]}, index=MODELS)
table(bf, "model", size=10)
figure("figures/part-10_evidence_prior_width.png",
       "Figure 7. Left: ln Z relative to the priors used, as the prior SDs of β and γ are multiplied by 1 to 100. "
       "Right: change of ln BF against the log-normal over the same range.", width=0.8)

# ---------------------------------------------------------------- 9 BIC and K-S
doc.add_heading("9. BIC and Kolmogorov–Smirnov statistic", level=1)
para("Both use all 651,590 bins and the posterior-mean parameters of each model.")
bullets([
    "BIC = k ln n − 2 ln L, with k the number of parameters, n = 651,590 (each parameter costs ln n ≈ 13.4) and ln L the log-likelihood "
    "at the posterior mean. Lower is better; only differences between models matter. ΔBIC = BIC of the model − lowest BIC of the five, "
    "so the best model has ΔBIC = 0. A ΔBIC above 10 is commonly read as very strong evidence (Kass and Raftery, 1995).",
    "K-S: for each bin, the PIT u = F(observed ln F | predictors) under the model's predictive distribution; if the model were exact, "
    "u would be uniform on 0–1. D = largest distance between the empirical CDF of u and the uniform CDF. Lower is better. "
    "With n = 651,590 the 5% critical value of D is 1.36 / √n ≈ 0.0017, so the p-value is close to 0 for every model and only D is compared.",
])
bk = pd.read_csv(f"{OUT}/table_bic_ks.csv", index_col=0).loc[MODELS]
bk_show = pd.DataFrame({"parameters k": bk["parameters k"].astype(int).astype(str),
                        "ln L": bk["ln L (posterior mean)"].map(lambda v: f"{v:,.1f}"),
                        "BIC": bk["BIC"].map(lambda v: f"{v:,.1f}"),
                        "ΔBIC": bk["ΔBIC to best"].map(lambda v: f"{v:,.1f}"),
                        "K-S D": bk["K-S D"].map(lambda v: f"{v:.4f}"),
                        "K-S p": bk["K-S p"].map(lambda v: "< 1e-300" if v < 1e-300 else f"{v:.1e}")}, index=MODELS)
para("Table 9a. BIC and K-S statistic, all depths together.", italic=True)
table(bk_show, "model", size=10)
kd = pd.read_csv(f"{OUT}/table_ks_per_depth.csv", index_col=0)[MODELS].map(lambda v: f"{v:.4f}")
para("Table 9b. K-S D of the PIT within each 100 dbar depth bin.", italic=True)
table(kd, "depth", size=10)

doc.save(f"{OUT}/results_for_merlin.docx")
print("saved", f"{OUT}/results_for_merlin.docx")

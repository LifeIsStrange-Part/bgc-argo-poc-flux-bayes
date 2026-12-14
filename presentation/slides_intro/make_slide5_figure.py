"""Slide 5: the model of Edwards et al. (2026) refitted to their sediment-trap data with Stan (NUTS); observed against
predicted distribution of POC flux. ln F ~ Normal(mu, sigma); mu and ln sigma linear in T = ln(SST + 1.79), C = ln(Chl-a),
Z = ln(depth) and their pairwise products, standardized; priors N(0, 5) on mu terms and N(0, 2) on ln sigma terms."""
import logging
import matplotlib
matplotlib.use("Agg")
import cmdstanpy
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

cmdstanpy.utils.get_logger().setLevel(logging.ERROR)
NAVY, BLUE, CORAL = "#0E1A2B", "#2E5F9E", "#E88A5A"
d = pd.read_csv("source/edwards/edwards_flux_v2026.csv", sep=";", encoding="latin-1")
d.columns = ["lat", "lon", "depth", "date", "unix", "F", "method", "sst", "chl", "chl_ug"]
for c in ["depth", "F", "sst", "chl"]:
    d[c] = pd.to_numeric(d[c], errors="coerce")       # 5 values with typos such as '20..1' become NaN
d = d[(d["F"] > 0) & d["sst"].notna() & (d["chl"] > 0) & d["depth"].notna()]
z = lambda a: (a - a.mean()) / a.std()
y = np.log(d["F"].values)
T, C, Z = z(np.log(d["sst"].values + 1.79)), z(np.log(d["chl"].values)), z(np.log(d["depth"].values))
x = np.column_stack([np.ones(len(y)), T, C, Z, T * C, T * Z, C * Z])
fit = cmdstanpy.CmdStanModel(stan_file="model/lognormal_prior_scales.stan").sample(
    data=dict(N=len(y), p=7, y=y, x=x, beta_sd=5.0, gamma_sd=2.0), chains=4, parallel_chains=4, seed=5,
    iter_warmup=1000, iter_sampling=1000, adapt_delta=0.9, show_progress=False)
s = fit.summary(); s = s[s.index.str.startswith(("beta", "gamma"))]
beta, gamma = fit.stan_variable("beta"), fit.stan_variable("gamma")
mu, sigma = x @ beta.mean(0), np.exp(x @ gamma.mean(0))
rng = np.random.default_rng(5)
y_rep = mu + sigma * rng.standard_normal(len(y))
depth_only = x[:, [0, 3]] @ np.linalg.lstsq(x[:, [0, 3]], y, rcond=None)[0]
print(f"n = {len(y)} | max R-hat {s['R_hat'].max():.4f} | min ESS {s['ESS_bulk'].min():.0f} | divergent {int(fit.method_variables()['divergent__'].sum())}")
print(f"K-S with sigma {stats.ks_2samp(y, y_rep).statistic:.3f} | sigma = 0 {stats.ks_2samp(y, mu).statistic:.3f} | r2 {np.corrcoef(y, mu)[0, 1]**2:.3f} | r2 depth only {np.corrcoef(y, depth_only)[0, 1]**2:.3f}")
print("effects on mu (SST, Chl-a, depth):", beta.mean(0)[1:4].round(3))

plt.rcParams.update({"font.size": 15, "axes.edgecolor": NAVY, "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY,
                     "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(7, 4.4))
l10 = y / np.log(10)
edges = np.linspace(-1, 3.5, 37)
ax.hist(l10, bins=edges, density=True, color=BLUE)
g = np.linspace(edges[0], edges[-1], 300)
dens = np.zeros_like(g)
for k in range(0, len(y), 2000):           # predicted distribution: average of every observation's own predictive density
    dens += stats.norm.pdf(g[:, None] * np.log(10), mu[None, k:k + 2000], sigma[None, k:k + 2000]).sum(axis=1)
ax.plot(g, dens / len(y) * np.log(10), color=CORAL, lw=2.5)
ax.set_xticks([-1, 0, 1, 2, 3], ["0.1", "1", "10", "100", "1000"])
ax.set(xlabel="POC flux (mg C m$^{-2}$ d$^{-1}$), log scale", ylabel="share of measurements"); ax.set_yticks([])
fig.tight_layout()
fig.savefig("presentation/slides_intro/fig_slide5_edwards.png", dpi=220, facecolor="white")

# 1:1 plot: observed flux against the model's median exp(mu), log axes, density of points as colour
fig, ax = plt.subplots(figsize=(4.6, 4.4))
obs, mod = y / np.log(10), mu / np.log(10)
lim = (-1.2, 3.4)
hb = ax.hexbin(obs, mod, gridsize=45, extent=lim + lim, bins="log", cmap="Blues", mincnt=1)
ax.plot(lim, lim, color=CORAL, lw=2)
ticks = [-1, 0, 1, 2, 3]; labels = ["0.1", "1", "10", "100", "1000"]
ax.set_xticks(ticks, labels); ax.set_yticks(ticks, labels)
ax.set(xlim=lim, ylim=lim, xlabel="observed flux", ylabel="modelled flux", aspect="equal")
fig.tight_layout()
fig.savefig("presentation/slides_intro/fig_slide5_one_to_one.png", dpi=220, facecolor="white")
print("r2 of modelled median against observed (log):", round(np.corrcoef(y, mu)[0, 1] ** 2, 3))

"""BIC and Kolmogorov-Smirnov statistic for the five models with depth, all 651,590 bins, posterior-mean parameters.

BIC = k ln n - 2 ln L, with ln L the log-likelihood at the posterior mean (n = 651,590, so the posterior mean is close to the maximum).
K-S: PIT u_i = F(y_i | x_i) of each bin under its own predictive distribution; D = max |empirical CDF of u - uniform CDF|.
"""
import os
from pathlib import Path
import sys
import warnings

os.chdir(Path(__file__).resolve().parents[2])   # repository root
sys.path.insert(0, "presentation")
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy import special, stats
from common import design

OUT = "presentation/for_merlin"
FILES = {"log-normal": "5b_multi_lognormal", "Student-t": "5c_multi_student_t", "skew-normal": "5e_multi_skew_normal",
         "skew-t": "5f_multi_skew_t", "two log-normals": "5d_multi_mixture"}
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
y, x = design(bins)
n = len(y)
depth = bins["bin"].values

rows, D_depth = {}, {}
for name, key in FILES.items():
    d = dict(np.load(f"presentation/fits/draws_{key}.npz"))
    m = {v: d[v].mean(0) for v in d if v != "divergent"}
    if name == "two log-normals":
        a, b, g, lam = m["alpha"], m["beta"], m["gamma"], float(m["lambda"])
        m1, m2 = a[0] + x[:, 1:] @ b[:, 0], a[1] + x[:, 1:] @ b[:, 1]
        s1, s2 = np.exp(x @ g[:, 0]), np.exp(x @ g[:, 1])
        ll = np.logaddexp(np.log(lam) + stats.norm.logpdf(y, m1, s1), np.log1p(-lam) + stats.norm.logpdf(y, m2, s2))
        u = lam * special.ndtr((y - m1) / s1) + (1 - lam) * special.ndtr((y - m2) / s2)
        k = a.size + b.size + g.size + 1
    else:
        mu, s = x @ m["beta"], np.exp(x @ m["gamma"])
        z = (y - mu) / s
        if name == "log-normal":
            base, u, extra = stats.norm.logpdf(z), special.ndtr(z), 0
        elif name == "Student-t":
            base, u, extra = stats.t.logpdf(z, m["nu"]), special.stdtr(m["nu"], z), 1
        elif name == "skew-normal":
            base, u, extra = stats.skewnorm.logpdf(z, m["alpha"]), special.ndtr(z) - 2 * special.owens_t(z, m["alpha"]), 1
        else:
            base, u, extra = stats.jf_skew_t.logpdf(z, m["a"], m["b"]), stats.jf_skew_t.cdf(z, m["a"], m["b"]), 2
        ll = base - np.log(s)
        k = m["beta"].size + m["gamma"].size + extra
    L = ll.sum()
    ks = stats.kstest(u, "uniform")
    rows[name] = {"parameters k": k, "ln L (posterior mean)": L, "BIC": k * np.log(n) - 2 * L, "K-S D": ks.statistic, "K-S p": ks.pvalue}
    D_depth[name] = [stats.kstest(u[depth == b_], "uniform").statistic for b_ in range(1, 10)]
    print(name, rows[name], flush=True)

t = pd.DataFrame(rows).T
t["ΔBIC to best"] = t["BIC"] - t["BIC"].min()
t.to_csv(f"{OUT}/table_bic_ks.csv")
dd = pd.DataFrame(D_depth, index=[f"{100 * b}–{100 * b + 100} m" for b in range(1, 10)])
dd.to_csv(f"{OUT}/table_ks_per_depth.csv")
print(t.to_string())
print(dd.round(4).to_string())

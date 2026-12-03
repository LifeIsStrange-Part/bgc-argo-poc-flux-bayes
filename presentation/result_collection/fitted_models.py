"""Use the fitted models: load the saved posterior draws and predict ln F (F in mmol C m-2 d-1) for new SST, Chl-a and pressure.

Models (posterior draws in fits/, next to this file):
    "log-normal, one bin"  Part 5a, 200-300 dbar only, no depth term
    "log-normal"           Part 5b
    "Student-t"            Part 5c
    "two log-normals"      Part 5d
    "skew-normal"          Part 5e
    "skew-t"               Part 5f (a, b ~ Gamma(4, 0.5))

Predictors are built exactly as in the fits: T = ln(SST + 2), C = ln(Chl-a), Z = ln(pressure), each standardized with the mean
and SD of the bins the model was fitted to (all 651,590 bins; for the one-bin model, the 74,411 bins of 200-300 dbar).

Main functions
    names()                                    list of model names
    draws(name)                                dict of posterior draws (4000 per parameter)
    sample(name, sst, chl, pres, n_draws)      posterior predictive draws of ln F, shape (n_draws, n_points)
    quantiles(name, sst, chl, pres, q)         predictive quantiles of ln F, shape (len(q), n_points)
    log_density(name, lnF, sst, chl, pres)     log posterior predictive density of observed ln F, one value per point
"""
import json
import os
import warnings

import numpy as np
from scipy import stats

warnings.filterwarnings("ignore", message=".*matmul.*")   # spurious on macOS (Accelerate); results are finite
HERE = os.path.dirname(os.path.abspath(__file__))
FITS = os.path.join(HERE, "fits")
FILES = {"log-normal, one bin": "draws_5a_single_layer.npz", "log-normal": "draws_5b_multi_lognormal.npz",
         "Student-t": "draws_5c_multi_student_t.npz", "two log-normals": "draws_5d_multi_mixture.npz",
         "skew-normal": "draws_5e_multi_skew_normal.npz", "skew-t": "draws_5f_multi_skew_t.npz"}
_DRAWS, _SCALE = {}, {}


def names():
    return list(FILES)


def draws(name):
    if name not in _DRAWS:
        d = np.load(os.path.join(FITS, FILES[name]))
        _DRAWS[name] = {k: d[k] for k in d.files if k != "divergent"}
    return _DRAWS[name]


def _scale(name):
    """Mean and SD of T, C, Z over the bins the model was fitted to (fits/standardization.json)."""
    if not _SCALE:
        _SCALE.update(json.load(open(os.path.join(FITS, "standardization.json"))))
    return {k: tuple(v) for k, v in _SCALE["one bin" if name == "log-normal, one bin" else "all"].items()}


def design(name, sst, chl, pres):
    """Design matrix x for new points (arrays of equal length, or scalars)."""
    sst, chl, pres = np.broadcast_arrays(np.atleast_1d(sst).astype(float), np.atleast_1d(chl).astype(float), np.atleast_1d(pres).astype(float))
    s = _scale(name)
    T = (np.log(sst + 2) - s["T"][0]) / s["T"][1]
    C = (np.log(chl) - s["C"][0]) / s["C"][1]
    one = np.ones_like(T)
    if name == "log-normal, one bin":
        return np.column_stack([one, T, C, T * C])
    Z = (np.log(pres) - s["Z"][0]) / s["Z"][1]
    return np.column_stack([one, T, C, Z, T * C, T * Z, C * Z])


def _pick(name, n_draws, rng):
    d = draws(name)
    n = len(next(iter(d.values())))
    idx = np.arange(n) if n_draws is None or n_draws >= n else rng.choice(n, n_draws, replace=False)
    return {k: v[idx] for k, v in d.items()}


def sample(name, sst, chl, pres, n_draws=1000, seed=0):
    """Posterior predictive draws of ln F: one simulated value per posterior draw and point. Shape (n_draws, n_points)."""
    rng = np.random.default_rng(seed)
    x = design(name, sst, chl, pres)
    d = _pick(name, n_draws, rng)
    S, N = len(d["gamma"]), len(x)
    if name == "two log-normals":
        m1 = d["alpha"][:, [0]] + d["beta"][:, :, 0] @ x[:, 1:].T
        m2 = d["alpha"][:, [1]] + d["beta"][:, :, 1] @ x[:, 1:].T
        s1, s2 = np.exp(d["gamma"][:, :, 0] @ x.T), np.exp(d["gamma"][:, :, 1] @ x.T)
        first = rng.random((S, N)) < d["lambda"][:, None]
        return np.where(first, rng.normal(m1, s1), rng.normal(m2, s2))
    mu, sigma = d["beta"] @ x.T, np.exp(d["gamma"] @ x.T)
    if name == "Student-t":
        z = rng.standard_t(d["nu"][:, None], (S, N))
    elif name == "skew-normal":
        z = stats.skewnorm.rvs(d["alpha"][:, None], size=(S, N), random_state=rng)
    elif name == "skew-t":
        z = stats.jf_skew_t.rvs(d["a"][:, None], d["b"][:, None], size=(S, N), random_state=rng)
    else:
        z = rng.standard_normal((S, N))
    return mu + sigma * z


def quantiles(name, sst, chl, pres, q=(0.05, 0.5, 0.95), n_draws=4000, seed=0):
    """Predictive quantiles of ln F (posterior and noise uncertainty together). Shape (len(q), n_points)."""
    return np.quantile(sample(name, sst, chl, pres, n_draws, seed), q, axis=0)


def log_density(name, lnF, sst, chl, pres, n_draws=None):
    """Log posterior predictive density of observed ln F at each point: log of the average density over posterior draws."""
    x = design(name, sst, chl, pres)
    y = np.broadcast_to(np.atleast_1d(lnF).astype(float), (len(x),))
    d = _pick(name, n_draws, np.random.default_rng(0))
    if name == "two log-normals":
        m1 = d["alpha"][:, [0]] + d["beta"][:, :, 0] @ x[:, 1:].T
        m2 = d["alpha"][:, [1]] + d["beta"][:, :, 1] @ x[:, 1:].T
        s1, s2 = np.exp(d["gamma"][:, :, 0] @ x.T), np.exp(d["gamma"][:, :, 1] @ x.T)
        lam = d["lambda"][:, None]
        lp = np.logaddexp(np.log(lam) + stats.norm.logpdf(y, m1, s1), np.log1p(-lam) + stats.norm.logpdf(y, m2, s2))
    else:
        mu, sigma = d["beta"] @ x.T, np.exp(d["gamma"] @ x.T)
        z = (y - mu) / sigma
        base = {"Student-t": lambda: stats.t.logpdf(z, d["nu"][:, None]) if name == "Student-t" else None,
                "skew-normal": lambda: stats.skewnorm.logpdf(z, d["alpha"][:, None]),
                "skew-t": lambda: stats.jf_skew_t.logpdf(z, d["a"][:, None], d["b"][:, None])}
        lp = (base[name]() if name in base else stats.norm.logpdf(z)) - np.log(sigma)
    return np.logaddexp.reduce(lp, axis=0) - np.log(len(lp))

"""Shared helpers for the presentation notebooks: design matrix, NUTS settings, scores."""
import logging

import cmdstanpy
import numpy as np

cmdstanpy.utils.get_logger().setLevel(logging.ERROR)
TERMS_DEPTH = ["intercept", "T", "C", "Z", "T x C", "T x Z", "C x Z"]
TERMS_FLAT = ["intercept", "T", "C", "T x C"]


def standardize(a):
    return (a - a.mean()) / a.std()


def design(bins, depth=True):
    """y = ln F; x = [1, T, C, (Z), T*C, (T*Z, C*Z)] with T = ln(SST+2), C = ln(Chl-a), Z = ln(pres), standardized."""
    y = np.log(bins["F"].values)
    T, C = standardize(np.log(bins["sst"].values + 2)), standardize(np.log(bins["chl"].values))
    one = np.ones(len(y))
    if not depth:
        return y, np.column_stack([one, T, C, T * C])
    Z = standardize(np.log(bins["pres"].values))
    return y, np.column_stack([one, T, C, Z, T * C, T * Z, C * Z])


def sample(stan_file, y, x, seed, prior_only=0, iter_sampling=1000, inits=None):
    model = cmdstanpy.CmdStanModel(stan_file=stan_file)
    return model.sample(data=dict(N=len(y), p=x.shape[1], y=y, x=x, prior_only=prior_only), chains=4, parallel_chains=4,
                        seed=seed, iter_warmup=1000, iter_sampling=iter_sampling, adapt_delta=0.9, show_progress=False, inits=inits)


def save_draws(fit, path):
    """Draws in chain order: 4 chains x 1000 draws, stacked."""
    out = {name: fit.stan_variable(name) for name in ["beta", "gamma", "nu"] if name in fit.stan_variables()}
    out["divergent"] = fit.method_variables()["divergent__"]
    np.savez(path, **out)


def summary(fit, terms):
    s = fit.summary()
    keep = s.index.str.startswith(("beta", "gamma", "nu"))
    s = s[keep][["Mean", "StdDev", "R_hat", "ESS_bulk", "ESS_tail"]]
    s.index = [f"mu: {t}" for t in terms] + [f"ln sigma: {t}" for t in terms] + (["nu"] if len(s) > 2 * len(terms) else [])
    return s


def r2(y, prediction):
    return np.corrcoef(y, prediction)[0, 1] ** 2


def within_30(y, prediction):
    return np.mean(np.abs(np.exp(prediction - y) - 1) <= .3)

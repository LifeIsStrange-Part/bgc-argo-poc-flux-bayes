// skew_t_narrow_v2.stan     Last modified: 2026-12-02 (a, b ~ Gamma(4, 0.5) instead of Gamma(2, 0.1): the old prior put a and b near 0.5 often enough to give near-Cauchy tails in the prior predictive)
// ln F ~ Jones-Faddy skew-t(mu = x beta, sigma = exp(x gamma), a, b), as model/alldepth_skewt_v1.stan of
// github.com/merlinzgraggen/bgc-argo-poc-flux-bayes-merlin, with the narrow priors of lognormal_narrow.stan.
// The right tail falls like z^-(2b+1), the left like |z|^-(2a+1): a > b means a heavier right tail. a = b is a Student-t with nu = 2a.
// Same parametrization as scipy.stats.jf_skew_t(a, b, loc, scale).
functions {
  real jf_skew_t_lpdf(vector y, vector mu, vector sigma, real a, real b) {
    vector[num_elements(y)] t = (y - mu) ./ sigma;
    vector[num_elements(y)] r = sqrt(a + b + square(t));
    real log_norm = (a + b - 1) * log2() + lbeta(a, b) + 0.5 * log(a + b);
    return sum((a + 0.5) * log1p(t ./ r) + (b + 0.5) * log1m(t ./ r) - log(sigma)) - num_elements(y) * log_norm;
  }
}
data {
  int<lower=1> N;
  int<lower=1> p;
  vector[N] y;
  matrix[N, p] x;
  int<lower=0, upper=1> prior_only;
}
parameters {
  vector[p] beta;
  vector[p] gamma;
  real<lower=0.5> a;
  real<lower=0.5> b;
}
model {
  beta[1] ~ normal(1.5, 0.5);
  beta[2:p] ~ normal(0, 0.3);
  gamma[1] ~ normal(-0.5, 0.3);
  gamma[2:p] ~ normal(0, 0.1);
  a ~ gamma(4, 0.5);
  b ~ gamma(4, 0.5);
  if (!prior_only) y ~ jf_skew_t(x * beta, exp(x * gamma), a, b);
}

// skew_normal_narrow.stan     Last modified: 2026-12-02
// ln F ~ skew-normal(xi = x beta, omega = exp(x gamma), alpha). alpha > 0 stretches the right tail; alpha = 0 is the Normal.
// Narrow priors as in lognormal_narrow.stan; alpha ~ Normal(0, 5).
data {
  int<lower=1> N;
  int<lower=1> p;
  vector[N] y;      // ln flux
  matrix[N, p] x;   // first column 1, predictors standardized
  int<lower=0, upper=1> prior_only;
}
parameters {
  vector[p] beta;
  vector[p] gamma;
  real alpha;
}
model {
  beta[1] ~ normal(1.5, 0.5);
  beta[2:p] ~ normal(0, 0.3);
  gamma[1] ~ normal(-0.5, 0.3);
  gamma[2:p] ~ normal(0, 0.1);
  alpha ~ normal(0, 5);
  if (!prior_only) y ~ skew_normal(x * beta, exp(x * gamma), alpha);
}

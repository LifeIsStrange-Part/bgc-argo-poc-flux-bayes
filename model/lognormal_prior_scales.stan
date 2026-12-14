// lognormal_prior_scales.stan     Last modified: 2026-11-26
// Same model as perdepth_lognormal_v3_1103.stan, with the prior SDs passed in as data (prior sensitivity test).
data {
  int<lower=1> N;
  int<lower=1> p;
  vector[N] y;      // ln flux
  matrix[N, p] x;   // first column 1, predictors standardized
  real<lower=0> beta_sd;
  real<lower=0> gamma_sd;
}
parameters {
  vector[p] beta;
  vector[p] gamma;
}
model {
  beta ~ normal(0, beta_sd);
  gamma ~ normal(0, gamma_sd);
  y ~ normal(x * beta, exp(x * gamma));
}

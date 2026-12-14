// student_t_narrow.stan     Last modified: 2026-12-02
// ln F ~ Student-t(nu, x beta, exp(x gamma)), narrow priors (beta: N(1.5, 0.5) intercept, N(0, 0.3) slopes; gamma: N(-0.5, 0.3) intercept, N(0, 0.1) slopes). prior_only = 1 drops the likelihood (prior predictive).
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
  real<lower=0> nu;
}
model {
  beta[1] ~ normal(1.5, 0.5);       // intercept: typical flux of a few mmol C m-2 d-1
  beta[2:p] ~ normal(0, 0.3);
  gamma[1] ~ normal(-0.5, 0.3);     // typical sigma of ln F about 0.6
  gamma[2:p] ~ normal(0, 0.1);
  nu ~ gamma(2, 0.1);
  if (!prior_only) y ~ student_t(nu, x * beta, exp(x * gamma));
}

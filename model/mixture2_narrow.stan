// mixture2_narrow.stan     Last modified: 2026-12-02
// ln F from a mixture of two normals: with weight lambda from Normal(mu_1, sigma_1), else from Normal(mu_2, sigma_2).
// mu_k = alpha_k + x_s beta_k, ln sigma_k = x gamma_k. alpha is ordered (alpha_1 < alpha_2) so the components keep their labels.
data {
  int<lower=1> N;
  int<lower=2> p;
  vector[N] y;      // ln flux
  matrix[N, p] x;   // first column 1, predictors standardized
  int<lower=0, upper=1> prior_only;
}
transformed data {
  matrix[N, p - 1] xs = x[, 2:p];
}
parameters {
  ordered[2] alpha;
  matrix[p - 1, 2] beta;
  matrix[p, 2] gamma;
  real<lower=0, upper=1> lambda;
}
model {
  alpha ~ normal(1.5, 0.5);
  to_vector(beta) ~ normal(0, 0.3);
  to_vector(gamma[1]) ~ normal(-0.5, 0.3);
  to_vector(gamma[2:p]) ~ normal(0, 0.1);
  lambda ~ beta(2, 2);
  if (!prior_only) {
    vector[N] ls1 = x * gamma[, 1];
    vector[N] ls2 = x * gamma[, 2];
    vector[N] lp1 = log(lambda) - ls1 - 0.5 * square((y - alpha[1] - xs * beta[, 1]) ./ exp(ls1));
    vector[N] lp2 = log1m(lambda) - ls2 - 0.5 * square((y - alpha[2] - xs * beta[, 2]) ./ exp(ls2));
    target += sum(fmax(lp1, lp2) + log1p_exp(-abs(lp1 - lp2)));
  }
}

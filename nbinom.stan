data { int<lower=1> N; array[N] int<lower=0> y; }
parameters { real eta; real<lower=0> phi; }
model { eta ~ normal(0, 5); phi ~ gamma(0.01, 0.01); y ~ neg_binomial_2_log(eta, phi); }
generated quantities { vector[N] log_lik; for (i in 1:N) log_lik[i] = neg_binomial_2_log_lpmf(y[i] | eta, phi); }

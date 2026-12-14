data { int<lower=1> N; array[N] int<lower=0> y; }
parameters { real eta;  }
model { eta ~ normal(0, 5);  y ~ poisson_log(eta); }
generated quantities { vector[N] log_lik; for (i in 1:N) log_lik[i] = poisson_log_lpmf(y[i] | eta); }

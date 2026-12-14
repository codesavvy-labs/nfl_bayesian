
data {
  int<lower=1> N;                       // Number of games
  int<lower=1> T;                       // Number of teams
  array[N] int home_team;                     // Home team index
  array[N] int away_team;                     // Away team index

  array[N] int home_rush_td;                  // Rush TD home team
  array[N] int away_rush_td;                  // Rush TD away team
  array[N] int home_pass_td;                  // Pass TD home team
  array[N] int away_pass_td;                  // Pass TD away team
  array[N] int home_safeties;                 // Safeties home team
  array[N] int away_safeties;                 // Safeties away team
  array[N] int home_two_pointConv;            // 2PT conversions home team
  array[N] int away_two_pointConv;            // 2PT conversions away team
  array[N] int home_extra_points;             // XP home team
  array[N] int away_extra_points;             // XP away team
  array[N] int home_field_goals;              // Field goals home team
  array[N] int away_field_goals;              // Field goals away team
  array[N] int home_touchdowns;               // Total TDs home team
  array[N] int away_touchdowns;               // Total TDs away team
}

parameters {
  real<lower=0> home_advantage;         // home advantage effect
  real<lower=0> int_td_pass;            // intercept for Pass TD
  real<lower=0> int_td_rush;            // intercept for Rush TD
  real<lower=0> int_safety;             // intercept for Safeties
  real<lower=0> int_two_pointConv;      // intercept for 2PT conversions
  real<lower=0> int_extra_point;        // intercept for XP
  real<lower=0> int_field_goal;         // intercept for Field goals

  simplex[2] p_attempts;                // probabilities for attempting an XP or a 2PT conversion

  vector[T] att_rush_td_raw;            // Raw OFF abilities for Rush TD
  vector[T] def_rush_td_raw;            // Raw DEF abilities for Rush TD
  vector[T] att_pass_td_raw;            // Raw OFF abilities for Pass TD
  vector[T] def_pass_td_raw;            // Raw DEF abilities for Pass TD
  vector[T] att_safeties_raw;           // Raw OFF abilities for Safety
  vector[T] def_safeties_raw;           // Raw DEF abilities for Safety
  vector[T] att_two_pointConv_raw;      // Raw OFF abilities for 2PT conversion
  vector[T] def_two_pointConv_raw;      // Raw DEF abilities for 2PT conversion
  vector[T] att_extra_points_raw;       // Raw OFF abilities for XP
  vector[T] def_extra_points_raw;       // Raw DEF abilities for XP
  vector[T] att_field_goals_raw;        // Raw OFF abilities for Field goal
  vector[T] def_field_goals_raw;        // Raw OFF abilities for Field goal
}

transformed parameters {
  vector[T] att_rush_td = att_rush_td_raw - mean(att_rush_td_raw);                   // centered OFF Rush TD
  vector[T] def_rush_td = def_rush_td_raw - mean(def_rush_td_raw);                   // centered DEF Rush TD
  vector[T] att_pass_td = att_pass_td_raw - mean(att_pass_td_raw);                   // centered OFF Pass TD
  vector[T] def_pass_td = def_pass_td_raw - mean(def_pass_td_raw);                   // centered DEF Pass TD
  vector[T] att_safeties = att_safeties_raw - mean(att_safeties_raw);                // centered OFF Safety
  vector[T] def_safeties = def_safeties_raw - mean(def_safeties_raw);                // centered DEF Safety
  vector[T] att_two_pointConv = att_two_pointConv_raw - mean(att_two_pointConv_raw); // centered OFF 2PT conversion
  vector[T] def_two_pointConv = def_two_pointConv_raw - mean(def_two_pointConv_raw); // centered DEF 2PT conversion
  vector[T] att_extra_points = att_extra_points_raw - mean(att_extra_points_raw);    // centered OFF XP
  vector[T] def_extra_points = def_extra_points_raw - mean(def_extra_points_raw);    // centered DEF XP
  vector[T] att_field_goals = att_field_goals_raw - mean(att_field_goals_raw);       // centered OFF Field goal
  vector[T] def_field_goals = def_field_goals_raw - mean(def_field_goals_raw);       // centered DEF Field goal

  real p_extra_point = p_attempts[1];               // probability of going for XP
  real p_two_pointConv = p_attempts[2];             // probability of going for 2PT conversion
}

model {
  // Priors
  home_advantage ~ normal(0, 0.2);                  // Home advantage prior
  int_td_pass ~ normal(0, 0.2);                     // Pass TD intercept prior
  int_td_rush ~ normal(0, 0.2);                     // Rush TD intercept prior
  int_safety ~ normal(0, 0.2);                      // Safety intercept prior
  int_two_pointConv ~ normal(0, 0.2);               // 2PT conversion intercept prior
  int_extra_point ~ normal(0, 0.2);                 // XP intercept prior
  int_field_goal ~ normal(0, 0.2);                  // Field goal intercept prior

  p_attempts ~ dirichlet([9.0, 1.0]');                   // Post TD score attempt prior (90% XP) & (10% 2PT conversion)

  att_rush_td_raw ~ normal(0, 1);                   // OFF Rush TD pripr
  def_rush_td_raw ~ normal(0, 1);                   // DEF Rush TD prior
  att_pass_td_raw ~ normal(0, 1);                   // OFF Pass TD prior
  def_pass_td_raw ~ normal(0, 1);                   // DEF Pass TD prior
  att_safeties_raw ~ normal(0, 1);                  // OFF Safety prior
  def_safeties_raw ~ normal(0, 1);                  // DEF Safety prior
  att_two_pointConv_raw ~ normal(0, 1);             // OFF 2PT conversion prior
  def_two_pointConv_raw ~ normal(0, 1);             // DEF 2PT conversion prior
  att_extra_points_raw ~ normal(0, 1);              // OFF XP prior
  def_extra_points_raw ~ normal(0, 1);              // DEF XP prior
  att_field_goals_raw ~ normal(0, 1);               // OFF Field goal prior
  def_field_goals_raw ~ normal(0, 1);               // DEF Field goal prior

  // Likelihoods

  // Rush TD
  home_rush_td ~ poisson_log(att_rush_td[home_team] + def_rush_td[away_team] + home_advantage + int_td_rush);
  away_rush_td ~ poisson_log(att_rush_td[away_team] + def_rush_td[home_team] + int_td_rush);

  // Pass TD
  home_pass_td ~ poisson_log(att_pass_td[home_team] + def_pass_td[away_team] + home_advantage + int_td_pass);
  away_pass_td ~ poisson_log(att_pass_td[away_team] + def_pass_td[home_team] + int_td_pass);

  // Safety
  home_safeties ~ poisson_log(att_safeties[home_team] + def_safeties[away_team] + int_safety);
  away_safeties ~ poisson_log(att_safeties[away_team] + def_safeties[home_team] + int_safety);

  // XP & 2PT conversion
  for (i in 1:N) {
    real home_td_real = home_touchdowns[i];
    real away_td_real = away_touchdowns[i];
    home_two_pointConv[i] ~ poisson_log((att_two_pointConv[home_team[i]] + def_two_pointConv[away_team[i]] + int_two_pointConv) + log(p_two_pointConv) + log(home_td_real + 1e-10));
    home_extra_points[i] ~ poisson_log((att_extra_points[home_team[i]] + def_extra_points[away_team[i]] + int_extra_point) + log(p_extra_point) + log(home_td_real + 1e-10));
    away_two_pointConv[i] ~ poisson_log((att_two_pointConv[away_team[i]] + def_two_pointConv[home_team[i]] + int_two_pointConv) + log(p_two_pointConv) + log(away_td_real + 1e-10));
    away_extra_points[i] ~ poisson_log((att_extra_points[away_team[i]] + def_extra_points[home_team[i]] + int_extra_point) + log(p_extra_point) + log(away_td_real + 1e-10));
  }

  // Field goal
  home_field_goals ~ poisson_log(att_field_goals[home_team] + def_field_goals[away_team] + home_advantage + int_field_goal);
  away_field_goals ~ poisson_log(att_field_goals[away_team] + def_field_goals[home_team] + int_field_goal);
}
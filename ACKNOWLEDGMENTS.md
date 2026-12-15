# Acknowledgments

## Andrew Mack

The foundational Bayesian NFL model implemented in this project is based on the methodology and example implementation presented in Andrew Mack's *Bayesian Sports Models in R: A Bayesian Primer* (2024), Chapter 17 — NFL Log-Linear Poisson Model.

- Author: Andrew Mack
- ISBN: 9798333125392
- [Book information](https://books.google.com/books/about/Bayesian_Sports_Models_in_R.html?id=2FPq0AEACAAJ)

Mack's published numerical results serve as reference benchmarks for validating the Python implementation.

This project extends that foundation through:

- Python implementation using CmdStanPy.
- Automated unit and integration testing.
- Independent model fitting and simulation.
- Persistent posterior storage.
- Reproducible historical data acquisition and validation.
- Historical backtesting and investigation of additional predictive variables (planned).

Andrew Mack's contribution to the foundation of this project is gratefully acknowledged.

## Publication Permission

On December 14, 2026, Andrew Mack granted Thomas Haley permission via email to share his implementation and associated work on GitHub.

The original correspondence is retained privately.

This permission is not interpreted as a blanket license to redistribute the original reference dataset, book contents, or separately copyrighted materials, or to grant unrestricted sublicensing rights.

## Historical Data

Historical NFL data is acquired independently through the nflverse project.

- [nflverse](https://github.com/nflverse)
- [nflreadpy](https://github.com/nflverse/nflreadpy)

The original reference dataset supplied with Andrew Mack's book is not distributed with this repository.
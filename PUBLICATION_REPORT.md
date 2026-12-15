# Specification 003 implementation report

December 14, 2026 · Local review against baseline `556726c`

All 15 acceptance criteria passed. No implementation deviations or outstanding
verification blockers. Public release still requires human review and approval.

## Changes

- Modified `README.md` to credit Andrew Mack, document permission and restrictions,
  and show the public workflow, full fit and optional private regressions.
- Modified `test_model.py` to supply a deterministic temporary CSV with 32
  synthetic teams, a tie and a rematch at the cutoff.
- Added `reference_regression.py`. It imports the same tests and posterior
  fixture and overrides the input fixture to exercise the original defaults.
  This preserves every assertion in `test_data` and both `test_fit_workflow`
  variants without duplicating them.
- Added this report, `PUBLICATION_REPORT.md`.
- Retained the pre-existing working-tree update to `ACKNOWLEDGMENTS.md`
  and addition of `specs/003_publication_readiness.md` unchanged.

## Verification

A fresh temporary directory received tracked working files and non-ignored
additions, without Git metadata, the private CSV, outputs, compiled models or
posterior archives. Installed requirements into a new Python 3.12.3 venv.
Used the host's existing CmdStan 2.40.0 toolchain and compiled `nfl.stan`
from scratch. Installation and nflverse acquisition succeeded with network
access after sandbox DNS failures. No private data entered this directory.

| Check | Result |
| --- | --- |
| Default `python -m pytest -q` in isolation | 63 passed offline, no MCMC |
| Explicit `python -m pytest -q reference_regression.py` in original workspace only | 3 passed with private CSV, mocked sampling |
| Generated 2023 and 2024 via nflreadpy | Each had 272 games, 544 matched team records, 544 score matches in each format |
| `python -m pytest -q historical_integration.py` | 3 passed, covering manifest hashes, complete schedules, 32 teams × 17 games, scoring, Stan inputs and 14 scoring cases |
| 2024 preparation with `--regular-season-input` | 272 games and 32 ranked teams |
| Separate fit and simulation per README | Two chains, 100 warmup and 100 retained draws each. Reloaded smoke posterior for Dallas at home against Carolina. Wrote 1,000 simulations, metrics and plot. |

### Historical SHA-256 comparison

All regenerated files matched the pre-run local `output/historical` baseline.
The integration suite also checked the new manifest. Upstream revisions may
change future hashes.

| File | SHA-256 |
| --- | --- |
| canonical_2023.csv | `70ef0fff1d1a0127377df34d902c3e7e098e588ab00616de7da2843c88e19a32` |
| canonical_2024.csv | `4d65acf5e04f9654bbd2227864d3fa29ced0fcdedc2a431c79f828efb1b28e6e` |
| model_2023.csv | `f053e771ec57d6dbeeae7575f2b60da368d6f8bb4a87aeb6f643c5f1c553b209` |
| model_2024.csv | `c8dcdb21f4738242a6dbaa269a467a071642ed8c6490d93170828d3c9a35302d` |

## Content and provenance review

Reviewed 21 tracked paths and all three reachable commits (29 distinct blobs)
using Git object inventories, sizes, UTF-8 and binary checks, content searches
and review of matches, commit messages and identity metadata. Largest blob
was 13,193 bytes. No original or generated dataset files, archives, compiled
executables, unexpected binaries, credentials or private correspondence were
identified. Pattern searches cannot guarantee absence of secrets. The local
CSV, executable, environment and outputs are ignored. The private CSV's
SHA-256 was identical before and after testing. One non-noreply address
appears in Git identity metadata. No additional unnecessary personal details
were identified in file contents. The permission summary names the parties
without including their email exchange.

| Component | Evidence and attribution |
| --- | --- |
| Original methodology, R example and published benchmarks | Andrew Mack, Chapter 17, as credited in [Acknowledgments](ACKNOWLEDGMENTS.md) and [Validation](VALIDATION.md). No R source or book dataset tracked. |
| `model.py` | Python translation of the supplied R workflow with project changes including vectorization, plotting, CLI modes, archive validation and posterior reuse. |
| `nfl.stan` | Treat as adapted source associated with the Chapter 17 model. Baseline documents modernized arrays and Dirichlet literal syntax. History starts after adaptation and cannot establish original authorship or terms. |
| `poisson.stan`, `nbinom.stan` | Comparison implementations with explicit priors in the baseline. Exact origin and any derivation from generated or supplied code remain unverified. |
| Historical pipeline, research scripts, tests and documentation | Project engineering and validation work. Historical data sourced independently via nflverse. Dependencies are referenced in requirements, with no vendored package tree found. |

Existing Mack credits, source references and redistribution cautions remain.
No explicit copyright headers, SPDX declarations or repository license found
in reachable files. No license added or rights inferred.

### Human review before release

1. Check the private December 14 permission against each Stan file and the
   translated implementation. Establish original authors, source versions,
   required notices and any third-party terms. Clarify downstream reuse and
   sublicensing separately from GitHub sharing.
2. Review book-derived benchmark tables and research comparisons for permissible
   scope. Check applicable nflverse attribution and data terms before sharing
   outputs. Keep the original CSV and correspondence private.
3. Confirm that exposing the Git identity address is acceptable. Review the
   final file list and obtain explicit release approval. No history was rewritten.

## Limitations

The reduced run reported some split R-hat values above 1.01 and no divergent
transitions. It verifies execution only. No full refit or backtest was performed.
Existing scoring, conversion, overtime and prior limitations remain documented
in the README. Predictive improvements and additional variables remain future work.

## Acceptance matrix

| ID | Status | Evidence |
| --- | --- | --- |
| AC-001 | Pass | README opens with author and linked book title |
| AC-002 | Pass | Dated permission and scope in README and acknowledgments |
| AC-003 | Pass | Public commands use independently generated 2024 data |
| AC-004 | Pass | 63 offline tests without private data |
| AC-005 | Pass | All three original regression cases passed explicitly |
| AC-006 | Pass | Three unchanged integration tests passed |
| AC-007 | Pass | Four identical historical hashes above |
| AC-008 | Pass | All three Stan sources unchanged |
| AC-009 | Pass | No runtime or pipeline edits, regression and smoke checks passed |
| AC-010 | Pass | Reachable history and content reviewed above |
| AC-011 | Pass | Provenance and unresolved questions recorded |
| AC-012 | Pass | Fresh environment through saved-posterior simulation |
| AC-013 | Pass | Reference checksum unchanged, ignored and absent from Git |
| AC-014 | Pass | Specifications 001–002, validation and research retained |
| AC-015 | Pass | No commit, remote change, push or publication |

## Final publication-readiness addendum — December 15, 2026

This update supersedes the earlier licensing and Git identity review items.
The original verification results and model limitations remain in effect.

### Permission and licensing

On December 14, Andrew Mack authorized Thomas Haley to publish the Python
implementation and associated work on GitHub. In a second email on December
14, 2026, Mack expressly included the Chapter 17 Stan source and authorized
Haley to select an open-source license. Both emails remain private.

The project selected the [MIT License](LICENSE) for the software, including
the Chapter 17 adaptation in `nfl.stan`. Separate notices credit Mack's
incorporated code and Haley's project contributions. No copyright years
were inferred. Dependencies retain their own licenses. The MIT grant does
not cover the book, reference CSV or historical datasets. Review applicable
nflverse and upstream terms before redistributing data or derived outputs.

### Comparison model provenance

**Verified evidence.** The local Chapter 17 R script matches the copy in
`BSMR_full_code.zip`. Section 4 fits intercept-only Poisson and negative
binomial models with `brms` and compares them using LOO. Section 5 embeds
the main NFL Stan model. The book code archive contains no standalone Stan
files. Both `poisson.stan` and `nbinom.stan` match the downloaded
`nfl_bayesian_python.zip`, initial commit `8db005b` and current files byte
for byte. The translation's `compare_distributions()` uses CmdStanPy and
ArviZ for the comparison. Its README documents explicit priors that may
differ from the brms defaults.

**Assessment.** The evidence favors project-specific replacements written
during translation. No evidence of copying from a separate source surfaced.
Git begins after translation, and the accessible local session records start
after the initial commit. Without the generation transcript, independent
authorship cannot be confirmed or third-party adaptation ruled out.

### Independent verification and release review

A fresh local run against the existing datasets passed all **69 tests**.

| Suite | Result |
| --- | ---: |
| `python -m pytest -q` | 63 passed |
| `python -m pytest -q reference_regression.py` | 3 passed |
| `python -m pytest -q historical_integration.py` | 3 passed |

Independent SHA-256 calculations for both canonical and both model CSVs
(2023 and 2024) matched all four values recorded above and in the local
manifest. These checks used existing files and did not repeat MCMC fitting.

The project owner approved public visibility of the existing Git author
and committer identity, including the email address. Review of the release
files and reachable Git history found no original reference CSV, generated
datasets, posterior archives or private correspondence. Keep those materials
out of the release. This review records local preparation only.

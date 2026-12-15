# Specification 003 — Publication Readiness

## 1. Objective

Prepare the NFL Bayesian Python implementation for public distribution on GitHub while preserving existing model behavior, reproducibility, validation results, and intellectual property attribution.

## 2. Background

Andrew Mack granted Thomas Haley permission on December 14, 2026, to share his implementation and associated work on GitHub.

The repository must provide prominent attribution to Andrew Mack and a link to his book.

The original reference dataset must not be distributed.

## 3. Functional Requirements

### FR-001 — Attribution

- Update the README introduction to acknowledge Andrew Mack's foundational work.
- Use the book title and link documented in ACKNOWLEDGMENTS.md.
- Reference ACKNOWLEDGMENTS.md from the README.
- Remove outdated statements suggesting that permission to publish the implementation has not been obtained.
- Preserve restrictions concerning redistribution of the original dataset.

### FR-002 — Public Quick Start

Provide a complete documented workflow that allows a new user to:

1. Create a Python virtual environment.
2. Install required dependencies.
3. Install CmdStan.
4. Generate historical NFL data using nflverse.
5. Run automated unit tests.
6. Run historical integration tests.
7. Prepare model input.
8. Fit the model using independently acquired historical data.
9. Simulate an NFL matchup using the saved posterior.

Include a reduced-sampling smoke test and distinguish it from a full statistical fit.

The workflow must not require the original reference dataset.

### FR-003 — Self-Contained Unit Tests

- Identify existing tests that depend on NFL_dataRaw.csv.
- Refactor general-purpose unit tests to use deterministic synthetic fixtures where appropriate.
- Preserve the original reference-data regression assertions in a separate, explicitly invoked test suite.
- Document how users possessing the original dataset can execute those regression tests.
- The default unit test suite must pass without the original reference dataset.
- Default unit tests must not require network access or Stan sampling.
- Do not silently remove or weaken existing assertions.

### FR-004 — Historical Integration Tests

Preserve the historical integration tests established by Specification 002.

The tests must continue to validate:

- Dataset integrity.
- Schedule completeness.
- Scoring reconciliation.
- Model compatibility.
- Documented scoring-category regression cases.

### FR-005 — Repository Content Review

Review all committed files and reachable Git history for:

- Original reference datasets.
- Generated datasets.
- Posterior archives.
- Compiled executables.
- Credentials or secrets.
- Private correspondence.
- Unnecessary personal information.
- Third-party source code and its provenance.
- Large or unintended binary artifacts.

Report findings without exposing any discovered credentials.

Do not rewrite Git history or delete questionable third-party materials without authorization.

### FR-006 — Licensing and Provenance

- Identify original, translated, modified, and independently developed source components.
- Identify existing copyright notices and license declarations.
- Preserve all existing copyright and attribution notices.
- Identify unresolved licensing questions, particularly concerning the original Stan source files.
- Do not introduce an MIT, GPL, Apache, or other repository-wide license.
- Do not make legal conclusions about redistribution or sublicensing rights.

### FR-007 — Documentation Preservation

Retain:

- ACKNOWLEDGMENTS.md
- VALIDATION.md
- Specification 001
- Specification 002
- Historical data validation research
- Existing model limitations

Clearly distinguish completed work from planned statistical research.

### FR-008 — Clean Environment Verification

Verify the proposed publication contents in an isolated temporary directory or clean local clone.

Include the proposed uncommitted changes in the verification environment.

Confirm that:

- NFL_dataRaw.csv is absent.
- Generated artifacts are initially absent.
- Dependencies can be installed.
- Default unit tests pass.
- Historical data can be generated.
- Historical integration tests pass.
- The documented model preparation workflow succeeds.
- A reduced-sampling fit and subsequent simulation succeed.

Do not copy the original reference dataset into this environment.

## 4. Non-Functional Requirements

- Preserve statistical model behavior.
- Preserve existing command-line compatibility.
- Maintain deterministic tests.
- Maintain historical dataset reproducibility.
- Minimize unnecessary code changes.
- Maintain clear and actionable error messages.

## 5. Out of Scope

- Statistical model corrections.
- Changes to Stan likelihoods or priors.
- Historical backtesting.
- Predictive accuracy improvements.
- Additional seasons.
- New predictive variables.
- Repository-wide licensing decisions.
- GitHub repository creation or publication.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | README contains prominent attribution and book link. |
| AC-002 | Publication permission is accurately documented. |
| AC-003 | Public quick-start workflow requires no original reference dataset. |
| AC-004 | Default unit tests pass without the original dataset. |
| AC-005 | Original reference regression assertions are preserved and pass when explicitly invoked with the reference dataset. |
| AC-006 | Historical integration tests pass. |
| AC-007 | All four historical dataset SHA-256 hashes remain unchanged using the same upstream data. |
| AC-008 | No Stan source changes. |
| AC-009 | No unintended statistical behavior changes. |
| AC-010 | Repository content and history review completed. |
| AC-011 | Third-party provenance and unresolved licensing questions documented. |
| AC-012 | Isolated-environment verification completed successfully. |
| AC-013 | Original reference dataset remains unchanged and excluded from Git. |
| AC-014 | Existing specifications and validation documentation preserved. |
| AC-015 | No commits, remote configuration changes, or pushes performed. |

## 7. Required Implementation Report

Provide:

- Summary of changes.
- Files added and modified.
- Acceptance criteria compliance matrix.
- Unit and integration test results.
- Original reference regression test results.
- Historical dataset checksum verification.
- Clean environment verification results.
- Repository content review findings.
- Third-party source provenance findings.
- Unresolved licensing questions.
- Known limitations.
- Recommended actions before public release.

Report any unmet acceptance criteria explicitly.

Do not commit or push changes.

Public release requires subsequent human review and approval.
# Validation

Local verification: Python 3.12 — **19/19** unit/static tests and **13/13** deterministic evaluation checks passed. See [baseline](evals/baseline.json) and [CI workflow](.github/workflows/ci.yml).

The APIM XML was parsed and order/identity controls tested; it was not deployed. The optional Entra verifier was not exercised against live keys.

Synthetic data only; no live Azure deployment, live load testing or production assurance.

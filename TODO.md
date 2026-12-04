# TODO — Track 1 Bond Pricing Workbench

## Implemented and checked in the current prototype

- [x] **Bond inputs and validation:** Accept face value, annual coupon rate, valuation date, maturity date, yield, coupon frequency (annual, semiannual, quarterly, monthly), and `ACT/ACT ICMA`, `ACT/ACT ISDA`, `ACT/365F`, `ACT/360`, or `30E/360`. Validate face/coupon/yield bounds, maturity, and paired optional issue/first-coupon dates.
- [x] **Regular and short-stub schedules:** Generate regular coupon periods and support explicitly dated short first and short final stubs. Stub rows are flagged, ICMA reference periods are used, valuation within a stub accrues interest, and long first stubs are rejected.
- [x] **Flat-yield and curve pricing:** Calculate clean/dirty values, accrued interest, clean price per 100, sensitivity, and inspectable per-flow values. Curve imports retain user-declared source/as-of metadata, use linear zero-rate interpolation, and remain in process memory. No live provider is integrated.
- [x] **Batch, benchmark, and elasticity:** Provide bounded batch pricing, local single-process timing, log-log demand elasticity for user observations, and a labeled synthetic demo. No empirical demand data is bundled.
- [x] **UI, examples, and API:** React/TypeScript workbench, FastAPI API, synthetic teaching examples, curve import/selection, stub-date entry, batch/benchmark controls, and elasticity demo.
- [x] **Assignment repository layout:** Root contains `README.md`, `SUBMISSION.md`, `Dockerfile`, `src/`, and `tests/`; backend service code/dependencies are separated under `backend/`.
- [x] **One-command execution:** `python run.py` installs exact locked frontend/Python dependencies, builds the frontend, starts API plus static UI, and performs frontend-root/health/examples/sample-pricing smoke checks. Clean virtualenv to smoke test completed in 15.0 seconds on this Sandbox with package caches warm; cold registry download time can vary.
- [x] **Dependency pinning and Docker validation:** Frontend dependency graph is locked in `pnpm-lock.yaml`; Python runtime and required transitive packages are exact-pinned in `backend/requirements.txt`; Dockerfile pins Node and Python image tags. Docker image built successfully and container UI/API health, examples, and sample-pricing checks passed in this Sandbox. Build required host networking because nested Docker bridge networking lacks iptables raw-table support here.
- [x] **Regression tests and frontend build:** 26 backend tests passed; `pnpm build` passed. Tests cover day counts, schedule and stub edge cases, pricing identities/direction, curve interpolation/provenance, and elasticity.
- [x] **Submission report:** `SUBMISSION.md` follows the assignment's 8-section template and is under 800 words. Candidate name, college, and roll number are supplied; technical content, Docker evidence, and an implementation flaw/fix are documented.

## Still needed for a completed candidate-specific submission or broader production scope

- [ ] **Repository URL:** Candidate identity and target commit SHA are filled. Supply the public/reviewer-accessible GitHub repository URL; it must not be fabricated.
- [x] **Benchmark evidence:** `SUBMISSION.md` records three sequential 20,000-price runs, workload assumptions, schedule length, hardware/runtime, median throughput, checksum consistency, and the lack of a separate warm-up. Re-run if the evaluation hardware differs; this single-process microbenchmark is not an SLA or out-of-sample proof.
- [ ] **Institutional conventions:** Add settlement date/lag, holiday/business-day calendars, ex-coupon rules, long stubs, and instrument-specific conventions if required by the target market.
- [ ] **Live market data and persistence:** CCIL ZCYC is the best-fit candidate for INR sovereign zero rates, subject to confirming data-use and automated-access rights with CCIL. No provider authorization, credential, or persistence layer has been supplied; see the README source-backed integration plan. Add a provider adapter plus freshness/currency/instrument validation only after approval.
- [ ] **Empirical demand calibration:** Obtain a documented price/quantity dataset and validate the elasticity estimate. The included demonstration is synthetic only.
- [x] **Frozen target revision:** Target SHA is recorded in `SUBMISSION.md`. Do not push further commits to the submitted branch after the assignment deadline.

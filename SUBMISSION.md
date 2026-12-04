# Problem 1 — High-Precision Bond Pricing Engine

**Candidate Name:** Manesh Ram
**Institution & Roll Identifier:** College of Engineering, Anna University | 2023103037
**GitHub Repository Link:** https://github.com/manesh-06/manesh-06-yubi-track1-bond-pricing
**Target Commit Hash:** UPDATE AFTER COPYING THIS ZIP AND PUSHING THE FINAL COMMIT (`git rev-parse HEAD`)

## 1. Problem Definition

The task is to calculate deterministic bond values from market and contractual inputs, including yield-curve information, coupon schedules, day-count conventions, and price-demand elasticity, while keeping calculations inspectable and repeatable.

## 2. Solution Approach with use case

A user enters fixed-rate bond terms and either a flat yield or selects an imported zero curve. The engine builds the future coupon schedule, computes coupon and principal cash flows, accrues interest, discounts each flow, and returns clean/dirty price and sensitivities. Short first/final stubs can be entered explicitly. Separate controls import curve snapshots, compare two dated CCIL ZCYC snapshots from a manually uploaded workbook, batch-price bonds, time a bounded benchmark, or estimate price-demand elasticity from observations. The CCIL comparison reports observed changes and ordinary all-else-equal discounting implications; it makes no causal or forecast claim and does not automatically fetch market data.

The trade-off is deterministic, transparent cash-flow math over opaque predictive modeling. It is reproducible for the supported fixed-rate scope. Imported/demo curves and bundled examples are not live market data; elasticity is empirically useful only when the user supplies appropriate observations.

## 3. User Interface Design

A React/TypeScript workbench exposes bond terms, optional stub dates, curve selection/import, output summaries, cash-flow rows, sensitivity, batch/benchmark tools, an elasticity demonstration, and manual CCIL workbook comparison. Synthetic inputs are labeled as synthetic.

## 4. System Architecture & Technical Approach

The frontend is React 19 and TypeScript, built with Vite. FastAPI/Pydantic validates requests and returns JSON. Python date arithmetic generates schedules and day-count fractions; standard-library arithmetic discounts cash flows. The flat-yield formula is `dirty = Σ CFᵢ/(1+y/f)ᵈⁱ`, with `clean = dirty − accrued`. Curve mode linearly interpolates user-provided zero rates by tenor. The elasticity module estimates the OLS slope of `ln(quantity)` on `ln(price)`. Imported curves are process-local; no live provider, database, NLP model, or metaheuristic is configured.

## 5. Invariants, Concurrency & Edge Conditions

The implementation validates positive face value and valid dates/yields, excludes a coupon payment on the valuation date from future flows, preserves clean/dirty reconciliation, and labels stub flows. The 29-test automated suite covers day-count and leap-year cases, month-end anchoring, pricing identities/direction, stub reference periods and validation, curve interpolation, CCIL workbook parsing/date ordering, and elasticity. The production frontend build also passes. The current service is a single-process prototype; no production latency SLA is claimed.

## 6. Empirical Benchmarks & Performance Metrics

Three sequential API benchmark runs each priced the synthetic 5Y semiannual case 20,000 times (face 1,000; 4.25% coupon; 4.00% flat yield; ACT/ACT ICMA; 10 future flows) on Linux 6.18.38, AArch64, Neoverse-N1, 6 reported CPUs, Python 3.12.3. Elapsed loop times were 1,942.88, 1,939.08, and 1,932.75 ms; median throughput was 10,314 prices/second. No separate warm-up was performed; checksums matched. Timing covers the pricing loop, not HTTP/network overhead. A clean local virtualenv setup-to-smoke run took 15.0 seconds with package caches warm. The Docker image also built and served the UI, health endpoint, examples, and sample price in this Sandbox; the build required host networking because nested Docker bridge networking is unavailable here. These environment-specific checks are not production SLAs or out-of-sample tests. Demo curve and demand data are synthetic, not empirical market evidence.

## 7. Trade-Off Analysis & Scalability Limits

The current calculation walks cash flows per bond, using O(k) time and O(k) memory for k future payments. For larger workloads, bounded batches and result streaming can reduce memory pressure; parallel workers or vectorized kernels can be evaluated after profiling. Curve storage is process-local, so durable multi-worker service requires shared persistence/cache and consistent point-in-time market snapshots. Calendar, settlement, ex-coupon, long-stub, credit/liquidity, and instrument-specific conventions remain out of scope.

## 8. AI Assistance Audit Log (Mandatory)

Manus AI was used as a coding and research assistant for implementation, debugging, test design, documentation, and source discovery. Python, Git, Docker, and the project build/test tools were used to run and verify the code. No separate model-training or inference component was added to the application. During development, an early schedule draft incorrectly marked every first coupon period as a stub, including periods aligned to a regular coupon anchor. Date-based review identified the defect; stub classification was corrected and regression tests were added for regular and short-stub schedules. The candidate should review this account and add any other AI tools used independently before submission.

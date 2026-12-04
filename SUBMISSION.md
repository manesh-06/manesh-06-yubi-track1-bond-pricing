# Problem 1 — High-Precision Bond Pricing Engine

**Candidate Name:** Manesh Ram  
**Institution & Roll Number:** College of Engineering, Anna University | 2023103037  
**GitHub Repository Link:** https://github.com/manesh-06/manesh-06-yubi-track1-bond-pricing  
**Target Commit Hash:** 32ae9992ea3b7a4b152e5b79454fa9638595e045

## 1. Problem Definition

The goal is to calculate deterministic bond values from market data and contractual inputs.

The engine accounts for yield curves, coupon schedules, day-count conventions, cash flows, and price-demand elasticity.

Its calculations are designed to be inspectable and repeatable.

## 2. Solution Approach with use case

The user enters fixed-rate bond terms and chooses either a flat yield or an imported zero curve. The engine builds the future coupon schedule, calculates coupon and principal cash flows, accrues interest, and discounts each payment. It returns clean and dirty prices, accrued interest, cash-flow details, and price sensitivity. Short first or final coupon stubs can also be entered explicitly. The application can import curve snapshots, compare two dated CCIL ZCYC curves from a manually uploaded workbook, run batch pricing and benchmarks, and estimate price-demand elasticity from user-provided observations. The CCIL comparison describes observed rate changes and their ordinary, all-else-equal discounting implications. It does not claim to explain why rates moved or predict future rates. The workbook is uploaded manually; the application does not fetch CCIL data automatically. The main trade-off is transparent, deterministic cash-flow math rather than opaque predictive modeling. The engine is repeatable within its supported fixed-rate scope. Imported and demo curves are not represented as live market data. Elasticity estimates are meaningful only when based on suitable user-provided observations.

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

## 8. AI Assistance Audit Log 

Manus AI was used as a coding and research assistant for implementation, debugging, test design, documentation, and source discovery. Python, Git, Docker, and the project build/test tools were used to run and verify the code. No separate model-training or inference component was added to the application. During development, an early schedule draft incorrectly marked every first coupon period as a stub, including periods aligned to a regular coupon anchor. Date-based review identified the defect; stub classification was corrected and regression tests were added for regular and short-stub schedules. The candidate should review this account and add any other AI tools used independently before submission.


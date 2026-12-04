# Yubi Track 1 — High-Precision Bond Pricing Engine

A deterministic, inspectable bond-pricing prototype built for Problem Statement 1. The application prices user-entered fixed-rate bond terms, supports user-imported zero curves and selected coupon conventions, and separates demand-elasticity analysis from valuation. It is an educational prototype, not a live quote service or investment advice.

## Architecture and repository layout

```text
README.md                 Architecture, assumptions, run instructions, and data-source plan
SUBMISSION.md             Assignment write-up (candidate filled; repository/SHA pending)
Dockerfile                Pinned multi-stage production build
src/                      React + TypeScript frontend
backend/app/              FastAPI API, pricing, schedules, day count, curves, elasticity
backend/requirements.txt  Exact pins for Python runtime dependencies
tests/                    Root-level unit, edge-case, and invariant suite
run.py                    Single-command setup/build/sample smoke-test launcher
pnpm-lock.yaml            Exact frontend dependency lock
TODO.md                   Delivered scope and remaining limitations
```

The React UI is built with React 19, TypeScript and Vite. FastAPI and Pydantic validate and serve the API. Python date arithmetic and standard-library calculations implement schedule, day-count and cash-flow valuation. In development, Vite runs on port 3000 and proxies `/api` to FastAPI on port 8000. The one-command release runner builds the UI, serves its static build from FastAPI, and keeps API calls same-origin.

## One-command execution

Prerequisites: Python 3.12+, Node.js, and pnpm 11.25.0. From the repository root, run:

```bash
python run.py
```

This command installs frontend dependencies from `pnpm-lock.yaml` using frozen-lockfile mode, creates/updates a local Python virtual environment from fully version-pinned `backend/requirements.txt`, builds the frontend, starts FastAPI, and runs frontend-root, health, examples, and sample-price smoke checks. On success, open `http://127.0.0.1:8000`. Press Ctrl+C to stop. Set `PORT` to choose a different local API port. The measured clean-venv setup-to-smoke path completed in 15.0 seconds on this Sandbox with package caches warm; initial registry download time varies by network. Docker is not required for this command.

The repository also includes a pinned multi-stage Dockerfile. Where Docker is installed, build and run with:

```bash
docker build -t yubi-bondlab . && docker run --rm -p 8000:8000 yubi-bondlab
```

The same-origin app is then available at `http://localhost:8000`. Docker was installed and the image build plus container UI/API health, examples, and sample-pricing checks were verified in the project Sandbox. The build required `--network=host` because that nested Docker environment could not configure bridge networking (missing iptables raw-table support); this is a Sandbox limitation, not an application requirement. On that Sandbox, the verified commands were `sudo docker build --network=host -t yubi-bondlab:submission .` and a container run with host networking. On a normal Docker host, try the standard commands above first.

## Pricing features

The app prices fixed coupons at annual, semiannual, quarterly, or monthly frequency, using `ACT/ACT ICMA`, `ACT/ACT ISDA`, `ACT/365F`, `ACT/360`, or `30E/360`. It supports regular schedules and explicitly entered short first/short final coupon stubs; long first stubs are rejected. Results include clean and dirty price, accrued interest, clean price per 100 face, sensitivity, and a dated cash-flow breakdown. Stub flows are labeled and ICMA uses coupon reference periods.

Flat-yield mode discounts future cash flows using the entered nominal annual yield compounded at coupon frequency. Curve mode linearly interpolates an imported zero curve by tenor and compounds at coupon frequency. The curve response includes its source and as-of date. A separate batch endpoint prices bounded batches, a benchmark endpoint reports local timing, and an elasticity module estimates an OLS log-log demand slope from positive price/quantity observations. A CCIL ZCYC comparison panel accepts a manually downloaded workbook, compares two dated zero curves, summarizes rate moves, explains the ordinary discounting implication, and lets the user price from either snapshot.

## Data, assumptions, and limitations

Bundled 2Y/5Y/10Y bond examples, the built-in demo curve, and synthetic demand observations are pedagogical data only. They are not real instruments, observed quotes, or empirical demand. Imported curve source and date metadata are provided by the user and are not independently verified. Imported curves are held in process memory and are lost when the API restarts. No live provider, credentials, empirical demand dataset, database, NLP/FinBERT, or HHO/metaheuristic optimizer is configured.

### CCIL ZCYC comparison demo

Upload a CCIL `ZeroRatesComparison.xlsx` workbook downloaded manually to view its two dated zero-rate curves, compare tenor changes in basis points, and load either curve for pricing. The app parses the uploaded workbook in memory for this request; it does not fetch CCIL data, keep a copy of the workbook, or bundle a fixed rate dataset. An uploaded curve remains available only in the API process memory until restart. This is a dated market-data import and comparison feature, not an automatic live feed or documented CCIL API integration.

In the supplied workbook for **3 Dec 2026 vs 4 Dec 2026**, there are 101 maturities from 0 to 50 years. From 3 Dec to 4 Dec, rates rose at 70 maturities, were unchanged at 28, and fell at three. The median change was **+1 bp** and the average was **+1.50 bp** across the displayed tenors. The largest increase was **+3 bp, tied at 34 maturities from 2 to 20.5 years**; the largest falls were **−1 bp** at 41, 43.5, and 44 years. As examples, the 5-year zero rate moved from 7.04% to 7.07%, while the 10-year rate moved from 7.32% to 7.35%. The move is a modest upward shift across most of the curve, with no change at the displayed 50-year point. This describes the two snapshots only; it does not establish why rates moved or predict future rates. All else equal, higher discount rates lower the present value of fixed cash flows, but the exact bond price response depends on the bond's payment dates and discounting conventions.

CCIL's [operational details](https://www.ccilindia.com/operational-aspects) state that the zero-curve Excel file is released daily, expected around 7 p.m., and can be used only on its download date. CCIL's [Data Sharing Policy](https://www.ccilindia.com/documents/d/ccil/CCIL_DATASHARING_POLICY_OCT24) allows public website-data use for non-commercial purposes, but says non-commercial data requestors may need approval and an undertaking and that data obtained under a non-commercial request must not be redistributed. Its [Terms of Use](https://www.ccilindia.com/documents/d/ccil/terms-of-use) prohibit systematic or automated collection and commercial content use without express written consent. Use this as a manually downloaded, non-commercial academic demonstration, cite CCIL, do not automate downloads or redistribute the raw workbook, and ask CCIL whether an undertaking is required for the intended use.

For a future automatic market feed, obtain explicit provider authorization and define freshness, currency, and market-calendar checks before adding a scheduler or API adapter. No live provider is currently configured. A U.S. Treasury alternative also requires care: its [official daily XML feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) exposes daily Treasury **par yields**, not zero rates. Bootstrap discount/zero rates before using it in this engine. [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) require an API key and a selected series must be checked for type, units, geography, and update schedule.

Not implemented: holiday/business-day calendars, settlement lag/date conventions, ex-coupon rules, long stubs, floating-rate bonds, amortizing principal, calls/puts, credit/liquidity spread construction, and exchange-specific conventions. CCIL curve workbook parsing accepts the documented comparison-table shape only and does not validate the values against CCIL independently. The benchmark is a single-process observation, not a hardware-independent SLA. The current model is not represented as a complete institutional pricing engine.

## Tests and build

From the repository root:

```bash
python -m unittest discover -s tests -v
pnpm install --frozen-lockfile
pnpm build
```

The suite currently has 29 tests across day counts, schedules, stub edge cases and validation, clean/dirty identity, yield-price direction, curve interpolation/provenance, CCIL workbook parsing, and elasticity. `pnpm-lock.yaml` pins the frontend dependency graph; `backend/requirements.txt` pins direct and transitive Python runtime packages. The pinned Dockerfile is the reproducible container build route.

## Submission readiness

`SUBMISSION.md` follows the assignment’s required eight-part template and is under the 800-word limit. Candidate name, institution/roll ID, and the supplied GitHub repository URL are filled. After copying this ZIP into that repository and pushing the final commit, replace the target-SHA placeholder in `SUBMISSION.md` with the SHA shown by `git rev-parse HEAD`; then observe the assignment's deadline freeze. Re-run the benchmark if evaluation hardware differs and add any other AI tools used to the audit log. All 29 backend tests and the frontend production build pass in this Sandbox. Docker image build and container smoke test were verified earlier in this Sandbox with the host-network workaround described above. The app supports manual CCIL workbook uploads, not an automatic live feed, and does not implement every complex institutional bond convention.

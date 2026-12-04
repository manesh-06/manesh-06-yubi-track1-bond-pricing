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

Flat-yield mode discounts future cash flows using the entered nominal annual yield compounded at coupon frequency. Curve mode linearly interpolates an imported zero curve by tenor and compounds at coupon frequency. The curve response includes its user-declared source and as-of date. A separate batch endpoint prices bounded batches, a benchmark endpoint reports local timing, and an elasticity module estimates an OLS log-log demand slope from positive price/quantity observations.

## Data, assumptions, and limitations

Bundled 2Y/5Y/10Y bond examples, the built-in demo curve, and synthetic demand observations are pedagogical data only. They are not real instruments, observed quotes, or empirical demand. Imported curve source and date metadata are provided by the user and are not independently verified. Imported curves are held in process memory and are lost when the API restarts. No live provider, credentials, empirical demand dataset, database, NLP/FinBERT, or HHO/metaheuristic optimizer is configured.

### Live market-data recommendation (not yet integrated)

For the application's INR sovereign zero-curve use case, investigate the [CCIL Zero Coupon Yield Curve (ZCYC)](https://www.ccilindia.com/zero-rates) first: it is the closest fit to the zero-rate points the app already accepts. CCIL documents the curve methodology and parameters [here](https://www.ccilindia.com/zcyc-parameters), while its [data-services page](https://www.ccilindia.com/otherservice-data-services) says subscribed data services are governed by a Data Sharing Policy and commercial terms. Confirm the applicable permission and automated-access/redistribution rights with CCIL before production use; do not scrape or redistribute on an assumption of permission. After authorization, implement a provider adapter that reads an approved Excel/API export, maps units and tenor conventions to the app's zero-rate schema, retains the as-of/source metadata, validates INR and freshness, and fails closed rather than silently pricing from stale data. The current application has no such adapter or explicit currency enforcement.

For a U.S. Treasury alternative, the [Treasury official daily XML feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) is documented for direct requests and exposes daily Treasury **par yields**, not zero rates. Do not import those yields as zero rates; first bootstrap discount/zero rates under stated assumptions and test the conversion. [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) are another keyed API option; requests require a FRED API key, and a chosen series must be checked for rate type, units, geography, and update cadence. Neither option supplies an INR sovereign curve by itself.

Not implemented: holiday/business-day calendars, settlement lag/date conventions, ex-coupon rules, long stubs, floating-rate bonds, amortizing principal, calls/puts, credit/liquidity spread construction, and exchange-specific conventions. The benchmark is a single-process observation, not a hardware-independent SLA. The current model is not represented as a complete institutional pricing engine.

## Tests and build

From the repository root:

```bash
python -m unittest discover -s tests -v
pnpm install --frozen-lockfile
pnpm build
```

The suite currently has 26 tests across day counts, schedules, stub edge cases and validation, clean/dirty identity, yield-price direction, curve interpolation/provenance, and elasticity. `pnpm-lock.yaml` pins the frontend dependency graph; `backend/requirements.txt` pins direct and transitive Python runtime packages. The pinned Dockerfile is the reproducible container build route.

## Submission readiness

`SUBMISSION.md` follows the assignment’s required eight-part template and is under the 800-word limit. Candidate name and institution/roll ID are filled. The public or reviewer-accessible repository URL is still needed; record the exact frozen target commit SHA for the submitted revision, then respect the assignment's deadline freeze. Re-run the benchmark if evaluation hardware differs and add any other AI tools used to the audit log. Docker image build and container smoke test have been verified in this Sandbox with the host-network workaround described above. The repository still does not provide live market data or every complex institutional bond convention.

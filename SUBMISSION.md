# Problem 1 — High-Precision Bond Pricing Engine

**Candidate Name:** Manesh Ram  
**Institution & Roll Identifier:** College of Engineering, Anna University | 2023103037  
**GitHub Repository Link:** https://github.com/manesh-06/manesh-06-yubi-track1-bond-pricing  
**Target Commit Hash:** 32ae9992ea3b7a4b152e5b79454fa9638595e045

## 1. Problem Definition

The goal is to calculate deterministic bond values from market data and contractual inputs.

The engine accounts for yield curves, coupon schedules, day-count conventions, cash flows, and price-demand elasticity.

Its calculations are designed to be inspectable and repeatable.

## 2. Solution Approach with use case

The user enters fixed-rate bond terms and chooses either a flat yield or an imported zero curve.

The engine builds the future coupon schedule, calculates coupon and principal cash flows, accrues interest, and discounts each payment.

It returns clean and dirty prices, accrued interest, cash-flow details, and price sensitivity. Short first or final coupon stubs can also be entered explicitly.

The application can import curve snapshots, compare two dated CCIL ZCYC curves from a manually uploaded workbook, run batch pricing and benchmarks, and estimate price-demand elasticity from user-provided observations.

The CCIL comparison describes observed rate changes and their ordinary, all-else-equal discounting implications. It does not claim to explain why rates moved or predict future rates. The workbook is uploaded manually; the application does not fetch CCIL data automatically.

The main trade-off is transparent, deterministic cash-flow math rather than opaque predictive modeling. The engine is repeatable within its supported fixed-rate scope.

Imported and demo curves are not represented as live market data. Elasticity estimates are meaningful only when based on suitable user-provided observations.

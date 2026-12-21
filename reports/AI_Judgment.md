# Responsible AI Usage and Analytical Judgment

**Author:** Sattar Baig  
**Project:** Zippto Night Owl Analytics

## 1. Where AI Assisted

Generative AI was used as a coding and analytical assistant throughout the project.

| Area | AI Assistance | Verification |
|---|---|---|
| Data cleaning | Pandas cleaning logic | Before-and-after row counts |
| Feature engineering | Timezone and hour-band logic | Timestamp samples and boundary checks |
| SQL analysis | Business question queries | Comparison with calculated outputs |
| Unit economics | Cost allocation methodology | Cost-sheet reconciliation |
| A/B testing | Statistical method selection | Customer-level tests and confidence intervals |
| Dashboard | Streamlit implementation | Manual KPI and filter testing |
| Forecasting | Model selection suggestions | Chronological holdout validation |
| Ask-the-Data | Question matching logic | Testing against known SQL answers |

## 2. Where AI Was Wrong

An initial AI-assisted timestamp conversion attempted to assign timezone-aware timestamps to a timezone-naive Pandas column, resulting in a datatype compatibility warning.

This was important because Zippto defines night orders using Indian Standard Time. Incorrect timestamp conversion could distort night order classification, launch-period filtering and contribution margin calculations.

## 3. Correction and Verification

The implementation was corrected by explicitly initialising a timezone-aware Asia/Kolkata column, converting UTC timestamps to IST and localising existing IST timestamps without applying an additional time shift.

The corrected implementation was validated using timestamp samples, missing-value assertions and reconciliation of 102,224 raw UTC rows.

## 4. Analytical Judgment

Statistical significance was distinguished from commercial significance. Although free delivery increased night order frequency, it reduced contribution margin.

All assigned customers, including customers with zero orders, were retained in the experiment analysis to avoid selection bias.

Observational customer behaviour comparisons were not interpreted as proof of causation. The experiment measures the effect of free delivery rather than the causal effect of introducing night delivery.

## 5. Responsible AI in the Dashboard

The Ask-the-Data assistant retrieves previously calculated business answers and supporting SQL queries instead of generating unsupported numerical results.

The assistant is a restricted question-matching system and does not support unrestricted natural-language SQL generation.

## 6. Conclusion

AI accelerated coding, debugging, analysis and documentation. Its outputs were not treated as authoritative without verification. Responsibility for data validation, business interpretation and the final recommendation remained with the analyst.

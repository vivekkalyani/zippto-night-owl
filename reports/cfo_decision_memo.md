# ZIPPTO | CONFIDENTIAL DECISION MEMO

**To:** Chief Financial Officer & Executive Leadership  
**From:** Vivek Kalyani | Data Analyst  
**Date:** 24 December 2026  
**Subject:** Night Owl Delivery — Expansion and Profitability Decision

### Executive recommendation

Do not expand Night Owl delivery under its current operating model. Discontinue blanket free delivery and conduct a targeted profitability pilot in Bengaluru and Mumbai. Review store coverage and operating costs in Gurugram and Hyderabad before committing further capital.

### Three evidence-backed findings

**1. Night operations are structurally loss-making.**

Across eight post-launch weeks, Night Owl generated 29,343 delivered orders and ₹1.36 crore in net GMV but incurred a contribution loss of ₹6.32 lakh. Night contribution margin was −₹21.52 per order compared with +₹97.17 during daytime operations. At unchanged unit economics, night demand must increase by approximately 44.18% to reach break-even.

**2. Free delivery increases frequency but weakens profitability.**

The randomised experiment across 42,000 assigned customers found a statistically significant 14.85% increase in night orders per user. However, variable contribution declined by ₹12.48 per assigned user (95% CI: −₹14.16 to −₹10.80). No statistically significant improvement in conversion, AOV or daytime spillover was detected. Promotional lift declined from 36.57% in week one to approximately zero in week eight.

**3. Forecasted demand remains below break-even.**

The selected Random Forest model achieved a mean validation WAPE of 3.07% across three seven-day backtests. Its subsequent 28-day forecast projects approximately 14,318 night orders and a contribution loss of ₹3.33 lakh under unchanged economics. Average projected daily demand of 511 orders remains substantially below the 756-order daily break-even threshold.

### Recommended action plan

| Priority | Management action |
|---|---|
| Immediate | Stop expansion and replace blanket free delivery with a controlled pricing experiment. |
| Next 14 days | Pilot minimum basket thresholds and targeted incentives in Bengaluru and Mumbai. |
| Next 30 days | Evaluate store consolidation and reduced operating coverage in Gurugram and Hyderabad. |
| Decision gate | Expand only after sustained positive contribution margin and acceptable customer service performance. |

### Risks and limitations

Removing incentives may reduce demand and customer engagement. Store consolidation could increase delivery times. The forecast uses only 56 historical days and assumes unchanged operating economics. The observed 85.72% night repeat rate demonstrates repeat purchasing but does not establish durable customer habits after incentives are removed.

**Final decision:** Optimise before scaling. Prioritise profitable incremental demand over subsidised order volume.

*Source: Zippto Night Owl v1.1 dataset; validated SQL analysis, customer-level randomised experiment and time-series forecasting.*
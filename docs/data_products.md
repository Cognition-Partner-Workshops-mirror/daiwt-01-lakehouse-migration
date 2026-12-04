# Nordvik Bank Performance

This dashboard and its Unity Catalog metric views report on Nordvik Sparebank,
a fictional Norwegian retail bank. Amounts are in NOK. The D0 ledger spans
January 2024–June 2025; customer and branch snapshots were taken on June 30, 2025.

| View / dashboard page | Sources | Dimensions and measures |
| --- | --- | --- |
| `mv_bank_kpis_monthly` / Executive KPIs | `gold.mart_monthly_balance`, `gold.mart_customer_segment`, `silver.dim_account`, `silver.dim_customer`, `silver.fct_transaction`, `bronze.dim_branch` | Month, branch region, customer segment. Total month-end balance, mean daily balance per account, signed net payments and six-month dormant-account ratio. |
| `mv_customer_health` / Customer Health | `gold.mart_customer_segment` | Customer segment. Customer count, average debit spend, average payment count per customer over the trailing year, and share of customers classified dormant by the mart's 90-day rule. |
| `mv_digital_engagement` / Digital & Card Engagement | `gold.mart_channel_daily`, `gold.mart_card_spend_category` | Day, month and channel for channel records; merchant category for card records. Payment count, signed net payment amount, digital-channel share and card debit spend. |
| `mv_branch_league` / Branch League | `gold.mart_branch_performance`, `gold.mart_product_profitability`, `gold.mart_monthly_balance`, `silver.dim_account`, `silver.dim_customer`, `bronze.dim_branch` | Branch ID, name and region. Customer count, signed net payments, bank-wide rank and indicative annual product income. |

- **Executive KPIs:** Keep month in balance queries; adding closing balances
  across months does not give a bank balance. The mean daily balance averages
  the account-level monthly averages. Region and customer segment use the
  current snapshot, not historical assignments. Dormancy is blank before July
  2024 because there is insufficient history for a six-month lookback.
- **Digital & Card Engagement:** Online and mobile count as digital banking.
  The share is digital payments divided by all payments in the selected
  channels. The card mart has no time or channel detail to join to those daily
  results, so card category spend covers the whole latest mart batch and is
  unaffected by the ledger month and channel filters.
- **Branch League:** The product mart does not contain branch P&L. The view
  allocates each product's annual income estimate by the branch's share of
  positive account balance exposure (weighted by days per month). Rank is the
  published bank-wide rank and does not change when the dashboard is filtered.

The ledger month filter applies to Executive KPIs and the channel charts.
Region applies to Executive KPIs and Branch League; customer segment applies
to Executive KPIs and Customer Health. The D0 region list contains only
`NORGE`. On Customer Health and Branch League, click a bar to cross-filter the
other widgets that share that dataset; click again or clear the selection to reset.

## Redeploy

Run from the repository root with a Databricks CLI v1.25+ profile authorized to
read the marts, manage metric views in the chosen target schema, access
warehouse `6dc4b80538621b7b` (from `estate.yml`), and manage the dashboard.
The metrics and dashboard deploy separately from the migration jobs.

```sh
export DATABRICKS_CONFIG_PROFILE=DEFAULT
databricks current-user me
python src/data_products/deploy_metric_views.py \
  --source-catalog daiwt_01_mig_dev --schema gold
(cd src/data_products && databricks bundle validate --strict -t dev)
(cd src/data_products && databricks bundle deploy -t dev)
(cd src/data_products && databricks bundle summary -t dev)
databricks lakeview publish <dashboard-id> --warehouse-id 6dc4b80538621b7b
```

The bundle grants the workspace `users` group view access (`CAN_READ` in the
Lakeview Permissions API). With individual
viewer credentials, grant authorized viewers `USE CATALOG`, `USE SCHEMA` and
`SELECT` on the metric views, plus warehouse access. Reuse the same bundle
target and deployment identity to preserve the dashboard ID and republish
after updating the draft.

If the deployment identity may only write to `devin_dev`, use the isolated
`validation` target, not the estate's dev or prod target. Create
`devin_dev.nordvik_metric_validation` if needed, then pass
`--target-catalog devin_dev --schema nordvik_metric_validation` to the metric
view script, and run the dashboard commands with `-t validation`. This validates
against the estate's real dev marts without writing to its catalog.
For the synthetic validation dashboard, publish with `--embed-credentials` if
reviewers do not have Unity Catalog or warehouse access.

For production, use the approved production deployment identity and promotion
process, change the script's source catalog to `daiwt_01_mig_prod` and use the
bundle's `prod` target. No production deployment is required for dev testing.

## Query the semantic layer

```sql
SELECT month, branch_region, customer_segment,
       MEASURE(total_month_end_balance) AS month_end_balance_nok,
       MEASURE(dormant_account_ratio) AS dormant_share
FROM daiwt_01_mig_dev.gold.mv_bank_kpis_monthly
GROUP BY ALL
ORDER BY month, branch_region, customer_segment;
```

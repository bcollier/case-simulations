# Kestrel Bank card portfolio: data dictionary

Three files from three different teams. They were never designed to be used
together. Column meanings and units are as the source teams describe them.

![How the files connect](data_files.png)

| File | Source | Grain | Rows (approx.) |
|---|---|---|---|
| `kestrel_accounts_2026.csv` | Kestrel card platform | one row per card **account** | 12,240 |
| `parallax/parallax_2026-01.csv` ... `parallax_2026-12.csv` | Parallax Merchant Insights (merchant feed vendor) | one row per account per statement month, only accounts with spend that month | ~11,000 per file |
| `kestrel_c360_snapshots.csv` | Kestrel Customer 360 (CRM) + Wrenfield Data Partners (bureau and lifestage append) | one row per **person** per snapshot (January and December 2026) | ~19,000 |

Period covered: January to December 2026.

## A. `kestrel_accounts_2026.csv` (Kestrel card platform)

| Column | Meaning |
|---|---|
| `acct_id` | Card account number, `KB-` followed by 8 digits |
| `cust_id` | Customer (person) number, 7 digits |
| `customer_age` | Age in years at 31 Dec 2026 |
| `gender` | F / M / X (self-reported) |
| `education_raw` | Highest education, as typed at application |
| `income_band` | Annual household income band at application (see codebook below) |
| `dependents` | Number of dependents reported at application |
| `card_tier` | Spark (starter), Core, Summit, Apex |
| `months_on_book` | Months since the account was opened |
| `relationship_count` | Number of Kestrel products held |
| `credit_limit` | Credit limit, USD |
| `avg_revolving_bal` | Average balance carried month to month in 2026, USD |
| `avg_open_to_buy` | Average available credit in 2026, USD |
| `avg_utilization` | Average balance / limit in 2026 (ratio) |
| `months_revolved_12m` | Months in 2026 where a balance was carried past the due date |
| `total_trans_amt_12m` | Total purchase amount in 2026, USD |
| `total_trans_ct_12m` | Number of purchases in 2026 |
| `amt_chng_q4_q1` | Purchase amount in Q4 2026 divided by Q1 2026 (blank if no Q1 spend) |
| `ct_chng_q4_q1` | Purchase count in Q4 2026 divided by Q1 2026 (blank if no Q1 purchases) |
| `months_inactive_12m` | Months in 2026 with no purchases |
| `contacts_12m` | Customer contacts with the call center in 2026 |
| `cash_advance_amt_12m` | Cash advances in 2026, USD |
| `min_pay_only_months_12m` | Months in 2026 where only the minimum payment was made |
| `late_payments_12m` | Late payments in 2026 |
| `autopay` | Y / N |
| `fico_score` | FICO score at December 2026 |
| `fico_band` | FICO band at December 2026 |
| `home_state` | Billing state |
| `attrited_flag` | 1 = account closed by 31 Dec 2026 |

**Income band codebook.** Accounts opened on the old platform carry numeric codes.

| Code | Band |
|---|---|
| 1 | <$40K |
| 2 | $40K-$60K |
| 3 | $60K-$80K |
| 4 | $80K-$120K |
| 5 | $120K+ |

## B. Parallax merchant feed (`parallax/parallax_2026-MM.csv`)

| Column | Meaning |
|---|---|
| `acct_ref` | Kestrel account number (8 digits, without the `KB-` prefix) |
| `stmt_month` | Statement month |
| `spend_cents_<group>` | Purchase amount in the merchant group that month, **in cents** (18 groups below) |
| `txn_ct` | Number of purchases that month, all groups |
| `foreign_spend_cents` | Purchases with a merchant outside the US, cents |
| `out_of_state_spend_cents` | Purchases with a merchant outside the account's home state, cents |
| `top_merchant_state` | State with the most purchase amount that month |
| `round_amt_txn_ct` | Purchases that were an exact multiple of $50 |
| `recurring_txn_ct` | Purchases at the same merchant within 5% of the prior month's amount |
| `weekday_daytime_share` | Share of the month's purchase amount made Monday-Friday, 9am-5pm |

**Merchant groups** (Parallax groups merchant category codes into 18 groups):

| Group | Includes |
|---|---|
| airline | airlines |
| lodging | hotels, motels, resorts, short-term rentals |
| travel_other | car rental, travel agencies, cruise lines |
| dining | restaurants, fast food, bars, coffee |
| entertainment | movies, events, recreation, streaming events |
| grocery | supermarkets, convenience stores |
| wholesale_club | warehouse clubs |
| fuel | gas stations, EV charging |
| auto_service | repair, parts, car wash, tolls, parking |
| rideshare_transit | rideshare, taxis, transit, parking apps |
| home | home improvement, furniture, appliances, contractors |
| bills | utilities, telecom, insurance |
| digital | app stores, streaming, software subscriptions |
| education | tuition, books, school supplies |
| baby_kids | baby and children's stores, childcare |
| health | pharmacy, doctors, dentists, home health |
| business_services | office supply, B2B software, advertising, shipping |
| retail_other | department stores, clothing, general merchandise, online retail |

## C. Customer 360 extract (`kestrel_c360_snapshots.csv`)

| Column | Meaning |
|---|---|
| `person_key` | `C` followed by the 7-digit Kestrel customer number |
| `snapshot_date` | Date the snapshot was taken |
| `home_zip3` | First 3 digits of home ZIP code |
| `address_change_date` | Date of the most recent address change on file |
| `household_size_est` | Estimated household size (vendor model) |
| `homeowner` | Y / N / U (unknown) |
| `mortgage_open` | Any open mortgage on the credit file, Y / N |
| `mortgage_open_date` | Open date of the most recent mortgage on file |
| `auto_loan_open`, `student_loan_open` | Y / N |
| `tradelines_open` | Open credit accounts at all lenders |
| `oldest_tradeline_months` | Age of the oldest credit account, months |
| `inquiries_6m` | Credit inquiries in the last 6 months |
| `revolving_util_all_issuers` | Revolving balance / limit across all card issuers, percent |
| `est_income_k` | Modeled annual income, USD thousands |
| `business_entity_flag` | Y = an LLC or DBA registration matched by name and address |
| `checking_with_kestrel` | Y / N |
| `deposit_cadence` | How often deposits arrive in the Kestrel checking account (December snapshot) |
| `deposit_amount_cv` | Variation in deposit amounts (standard deviation / mean, December snapshot) |
| `gov_benefit_deposit` | Y = a government benefit deposit (e.g. Social Security) arrives each month |

Not every Kestrel customer has a Customer 360 record.

# Intentional synthetic quality issues

Source: static inspection of the team-supplied `scripts/generate_dirty_ecommerce.py`. The script was not executed. These are configured selection rates, not claims that exactly that percentage remains observable after all later overwrites and duplicate copying.

## Null and placeholder injection

| Column | True-null selection | Additional placeholder selection |
|---|---:|---:|
| customer_email | 4.5% | 0.6% |
| phone_number | 3.5% | 0.8% |
| customer_age | 3.0% | — |
| unit_price_usd | 1.8% | — |
| discount_pct | 1.2% | — |
| payment_method | 2.5% | 0.9% |
| product_category | 1.4% | 0.7% |
| postal_code | 2.2% | — |
| ship_date | 1.6% | — |
| shipping_cost_usd | 1.0% | — |
| warehouse_id | 1.8% | 0.7% |
| order_total_usd | 1.1% | — |
| state | — | 0.6% |

Shipping dates are also initially absent for Processing/Cancelled orders. Missing-like tokens include N/A, Unknown, NULL, a question mark and whitespace. Other corruption choices can introduce further missing-like values.

## Other intentional mechanisms

| Field / mechanism | Configured selection | Introduced issue |
|---|---:|---|
| Product category | 5.0% | Case, whitespace, spelling and synonym replacements; can change true category |
| Payment method | 6.5% | Case, spelling and abbreviation replacements |
| Order status | 4.0% | Case, spelling, synonyms; can also change status meaning |
| Sales channel | 3.5% | Case, punctuation and aliases; can change channel meaning |
| City | 3.0% | Case/spelling changes; arbitrary city choices can conflict with state/postal code |
| State | 1.2% | Case, full names, invalid/unknown state choices |
| Postal code | 1.5% | Wrong lengths/formats, alphabetic values, blanks and placeholders |
| Order date | 5.2% | Selected rows split into four groups: three alternative formats, one invalid-date group |
| Ship date | 4.5% of currently nonnull values | Same four-group format/invalid-date mechanism |
| Quantity | 1.1% | Negative/zero quantities, numeric word and unparseable token |
| Unit price | 1.6% | Negative/zero values, extreme positive value, currency strings and nonnumeric token |
| Discount | 1.8% | Negative/above-100 values, percent string, numeric word and 0.5 |
| Shipping cost | 0.6% | Negative values, currency string and unknown token |
| Customer age | 1.4% | Negative, zero, above-base-range values, numeric word and unparseable token |
| Delivery days | 1.3% | Negative/zero/extreme values, numeric word and missing token |
| Customer email | 1.3% | Malformed synthetic strings; actual examples omitted from public documentation |
| Phone number | 2.4% | Short/long, zero, alphabetic and inconsistent synthetic formats; examples omitted |
| Payment status | 2.5% | Case, whitespace and synonym replacements |
| Recorded total | 2.4% | Replace with a two-decimal uniform draw from -250 to 9500 |
| Entire row duplication | 0.8% default | Replace final selected row block with exact earlier row copies; does not increase total row count |

Every injection samples its positions independently. Multiple mechanisms can affect the same row/column; a later operation can overwrite an earlier null or corruption. Duplicate copying happens last. Therefore rates cannot be added and need not equal final detected quality counts. The supplied CSV has exactly **2,000 exact duplicates**; all actual cleaning counts are exported in `outputs/data_quality/cleaning_rules.csv`.

Initial totals are calculated before component corruption; changing quantity, price, discount or shipping does not automatically recalculate the target. Thus total inconsistencies are not confined to the 2.4% direct-total injection. The existing cleaner does not repair or impute the target and retains positive outliers with flags.

Payment status and fulfillment status are independent draws. Delivery duration is also independent of the shipping lag; disagreement between those durations is a review flag, not proof of a faulty record. An age of zero is outside the generator's base 18–78 range, although the existing cleaner's accepted 0–120 interval retains it; that cleaning policy was not changed during documentation work.

The team confirms academic/educational use for CDS 4003, simulated records with no real customer information, and no external third-party dataset licence. A formal public distribution licence has not been selected. Written instructor approval for synthetic dataset use in CDS 4003 is **confirmed by the team**; the approval date/evidence reference is not supplied. Public release of code, the synthetic sample and trained model on GitHub and Streamlit Community Cloud is **authorized by the user**; private information, credentials and unnecessary raw data remain excluded. This technical inventory does not substitute for student-written academic explanations or instructor approval.

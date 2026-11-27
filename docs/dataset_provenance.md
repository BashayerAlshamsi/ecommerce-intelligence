# Synthetic dataset provenance and technical verification

## Confirmed by the team

- The existing dataset is synthetic and was generated using ChatGPT-assisted Python code.
- The team supplied `scripts/generate_dirty_ecommerce.py` as the original generation script.
- There is no external dataset source URL. The existing CSV is obtained from the team and remains excluded from Git.
- The dataset contains simulated e-commerce records and uses no real customer information, as confirmed by the team.
- Intended use: **academic and educational**, for the CDS 4003 project.
- External third-party dataset licence: **none**; no external dataset is used.
- Formal public distribution licence: **not yet selected**.
- Public release: **authorized by the user** for project code, the synthetic dataset sample and the trained model on GitHub and Streamlit Community Cloud. This excludes private information, credentials and unnecessary raw data. No formal public distribution licence has been selected or assigned.
- Written instructor approval to use the synthetic dataset for CDS 4003: **confirmed by the team**. The approval document, date and evidence reference have not been supplied for independent review; timing relative to dataset generation is not yet confirmed.
- This confirmation does not establish approval of every project milestone or permission for public distribution.
- Historical generation date, exact command, seed and dependency versions: **not yet confirmed**. Script defaults are not proof of the historical invocation.

## Supplied generator inspected without execution

The script builds records in memory with NumPy/Pandas. It does not read a customer database or external dataset. Its category/product catalogue contains seven categories and four products per category. Initial prices vary uniformly within category-specific ranges; quantity, discount and shipping are sampled separately. The initial recorded total is rounded to two decimals using quantity × unit price × (1 − discount/100) + shipping. Later issue injections deliberately break this relationship.

Customer identifiers, ages and contact strings are generated. Random phone digits are not drawn from a protected fictional numbering allocation, so accidental coincidence with an actual number is possible. Identifier/contact-like fields remain excluded from public sample records. Payment and order statuses are sampled independently; shipping lag is 0–4 days, while estimated delivery days are independently sampled from 2–15. These are synthetic construction rules, not observations of actual customers or proof of real-world business relationships.

Defaults in the source are 250,000 rows, seed 42 and duplicate fraction 0.008. The CLI writes `dirty_ecommerce_250k.csv` in its working directory by default and also writes a JSON quality report. **Do not run that CLI against the retained dataset.** The script is included for provenance/review, not as the deployment acquisition method. No generation or replacement was performed during this review.

## Read-only consistency results

See [machine-readable checks](../outputs/data_quality/generator_consistency.json).

| Check | Existing CSV evidence |
|---|---|
| Ordered schema | All 24 columns match the generator's DataFrame definition |
| Dimensions | 250,000 rows × 24 columns, matching default row count |
| Exact duplicates | 2,000; matches 0.8% of 250,000 |
| Duplicate construction | Final 2,000 rows exactly copy earlier rows, including all fields |
| Original order IDs | First 248,000 rows retain the generator's sequential identifiers |
| Product catalogue | All 28 product-ID/name pairs agree; zero unknown/mismatching product IDs |
| App dropdown mapping | All 28 current product/category choices agree with the generator catalogue |
| Valid order dates | 2024-01-01 through 2026-10-31, matching the source offset range |
| Quantity / age values | Observed value sets fit the base draws and declared corruptions |
| Preservation | CSV and generator hashes unchanged during inspection |

CSV SHA-256: `0a8fdf5aabab5187c4e1f481ef708f3cec78f8af2b7f835c001b0a9d2a7611ef`.

The report records the exact inspected generator hash. These checks establish **structural consistency**, not independent proof that the exact script bytes, default seed and current dependency environment produced every byte of the historical CSV. No byte-identical reproduction was attempted because the team requested no regeneration.

To repeat only the read-only checks:

```bash
python scripts/verify_synthetic_dataset.py --data data/raw/dirty_ecommerce_250k.csv
```

This checker parses the script with Python's AST, never imports/calls it, and writes only its separate verification report. It needs the privately retained existing CSV. It does not train a model or modify input records. The public app and ordinary regression tests do not require that CSV.

## Dataset dictionary and quality evidence

- [Data dictionary](data_dictionary.csv): all original fields, generator base rules, synthetic origin, deliberate issues, units, model roles and deployment exclusions.
- [Machine-readable field specifications](synthetic_field_spec.json).
- [Intentional quality issues](intentional_quality_issues.md): nominal injection rates and construction caveats.
- [Actual quality counts](../outputs/data_quality/quality_report.json) and [affected cleaning-rule counts](../outputs/data_quality/cleaning_rules.csv).

The generator confirms month/day/year slash dates and day/month/year hyphen dates. Category, city, status and channel "label" replacements are selected independently of the original label and may change meaning. Source categories can therefore contradict unchanged product names/IDs; the CSV has not been silently relabeled from the catalogue. Corrupted totals are retained/flagged under the existing project policy, even though the generator comments mention possible recomputation.

## Remaining student-owned evidence

Written instructor approval for synthetic dataset use is confirmed by the team. Public release is now authorized for the stated scope; other milestone approvals remain pending. The approval date/reference and whether approval preceded generation remain unconfirmed. No formal public distribution licence has been selected; the confirmed intended use is academic and educational. The rubric also requires genuine evidence of the real-dataset search preceding synthetic selection. Complete [the search evidence template](dataset_search_evidence_template.md) using actual records; no searches, rejected candidates, approval dates or signatures have been invented. Academic justifications and interpretations remain for students to write.

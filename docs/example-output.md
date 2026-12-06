# Example output rows

**Example data.** The names, contacts, and URLs below are invented (`example.com` and `+501-000-0000`) so the column layout is visible. Grok did not produce these rows, and they are not Tap Lab leads. A real run replaces every factual field. Blank sheet cells are how nulls usually appear in Google Sheets; the table writes `null` so the empty fields stay visible.

`verification_date` below is a sample date. On a real run the code writes the UTC date of that run.

`dedupe_key` is the normalized name, a `|`, and the normalized location.

## Row A — status `existing`

Illustrative only. The pitch was written for this table so the column is not empty. Grok did not write it.

| Field | Value |
| --- | --- |
| `dedupe_key` | `example cafe` + vertical bar + `orange walk town` |
| `business_name` | Example Cafe |
| `location` | Orange Walk Town |
| `category` | Restaurant |
| `phone` | +501-000-0000 |
| `email` | owner@example.com |
| `website` | https://example.com/example-cafe |
| `facebook_url` | https://example.com/example-cafe-page |
| `address` | 1 Example Street, Orange Walk Town |
| `google_maps_url` | https://maps.google.com/?q=example-cafe |
| `google_profile_status` | existing |
| `classification` | Existing Google profile - sell NFC review cards |
| `rating` | 4.2 |
| `review_count` | 18 |
| `review_url` | https://maps.google.com/?q=example-cafe |
| `source_urls` | https://example.com/example-cafe |
| `verification_date` | 2026-01-15 |
| `evidence_notes` | Example note for this column. Not from a web search. |
| `score` | 72 |
| `score_rationale` | Example rationale for this column. Not a model score. |
| `sales_pitch` | Example Cafe in Orange Walk Town is a restaurant with a Google listing, a 4.2 rating, and 18 reviews. TAPLAB makes NFC cards that open a Google review with one tap. I can show you a card at the cafe. |
| `est_cards` | 10 |
| `revenue_low_bzd` | 500 |
| `revenue_high_bzd` | 800 |
| `revenue_mid_bzd` | 650 |
| `est_card_cost_bzd` | 10 |
| `est_gross_profit_mid_bzd` | 640 |
| `approval_status` | Pending human approval |

The money columns are `10 * 50`, `10 * 80`, `10 * 65`, `10 * 1`, and `10 * 64`.

## Row B — status `none_found`

Same warning: fake row, used to show nulls and the smaller estimate.

| Field | Value |
| --- | --- |
| `dedupe_key` | `example riverside inn` + vertical bar + `corozal town` |
| `business_name` | Example Riverside Inn |
| `location` | Corozal Town |
| `category` | Hotel |
| `phone` | null |
| `email` | null |
| `website` | null |
| `facebook_url` | null |
| `address` | null |
| `google_maps_url` | null |
| `google_profile_status` | none_found |
| `classification` | No profile found - investigate and offer Google Business Profile setup |
| `rating` | null |
| `review_count` | null |
| `review_url` | null |
| `source_urls` | https://example.com/example-riverside-inn |
| `verification_date` | 2026-01-15 |
| `evidence_notes` | Example note for this column. Not from a web search. |
| `score` | 55 |
| `score_rationale` | Example rationale for this column. Not a model score. |
| `sales_pitch` | Example Riverside Inn in Corozal Town is a hotel, and this sample has no Google Maps URL. TAPLAB can walk through Google Business Profile setup in person. I would confirm the business is open before that visit. |
| `est_cards` | 5 |
| `revenue_low_bzd` | 250 |
| `revenue_high_bzd` | 400 |
| `revenue_mid_bzd` | 325 |
| `est_card_cost_bzd` | 5 |
| `est_gross_profit_mid_bzd` | 320 |
| `approval_status` | Pending human approval |

The money columns are `5 * 50`, `5 * 80`, `5 * 65`, `5 * 1`, and `5 * 64`.

`none_found` may have a null Maps URL without the code forcing `uncertain`. That override happens for `existing` and `incomplete` when the Maps URL is missing, and for any status when no source URL remains. See [prompt-and-validation.md](prompt-and-validation.md).

## Header row

Paste into row 1 of the `Leads` tab:

```text
dedupe_key	business_name	location	category	phone	email	website	facebook_url	address	google_maps_url	google_profile_status	classification	rating	review_count	review_url	source_urls	verification_date	evidence_notes	score	score_rationale	sales_pitch	est_cards	revenue_low_bzd	revenue_high_bzd	revenue_mid_bzd	est_card_cost_bzd	est_gross_profit_mid_bzd	approval_status
```

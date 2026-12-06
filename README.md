# Grok Lead Generation Engine

An n8n workflow that asks Grok to research currently operating local businesses across Belize, checks the answer, estimates a first product order in Belize dollars (BZ$), and saves one row per business to Google Sheets.

The default search covers all six districts: Belize, Cayo, Orange Walk, Corozal, Stann Creek, and Toledo. The product name, prices, and order size are assumptions you edit in the workflow. A person reviews every row before anyone is contacted. The sheet column `approval_status` is set to `Pending human approval` on every row. Nothing in this workflow sends email, SMS, or a pitch.

This repository publishes the workflow and a screenshot of one successful n8n run. It does not include the raw API response or a spreadsheet of leads. The workflow name inside the JSON file is **Lead Generation Engine**.

## Example run

![n8n canvas after a successful run](docs/images/n8n-run.png)

A real run: Grok returned 20 Belize businesses, validated and saved to Google Sheets (contact details blurred).

## Flow

```mermaid
flowchart LR
  startNode["Start Lead Engine"] --> grokNode["Grok Discover Businesses"]
  grokNode --> codeNode["Validate, Classify and Price"]
  codeNode --> dedupeNode["Remove Duplicate Businesses"]
  dedupeNode --> sheetNode["Save Leads to Google Sheets"]
```

1. **Start Lead Engine.** Manual trigger. The workflow runs when you execute it in n8n.
2. **Grok Discover Businesses.** HTTP POST to `https://api.x.ai/v1/responses` with the n8n xAI credential. The body asks `grok-4` to use the `web_search` tool and return strict JSON. The shipped user message asks for 20 businesses spread across the six districts, preferring customer-facing places (restaurants, hotels, salons, tour operators, shops, clinics, gyms). The node waits up to 300000 ms and is set to try twice, with 5 seconds between attempts.
3. **Validate, Classify and Price.** Reads the model text, checks a few structural rules, labels the Google profile gap, and calculates the order estimate from the constants at the top of the node. Details are in [docs/prompt-and-validation.md](docs/prompt-and-validation.md).
4. **Remove Duplicate Businesses.** Drops later items in this run that share the same `dedupe_key`.
5. **Save Leads to Google Sheets.** Append or update on the `Leads` tab, matching `dedupe_key`.

The workflow file groups steps 3 and 4 under the name **Clean and score**.

## Requirements

- n8n, Cloud or self-hosted, current enough to import these node versions from the file: Manual Trigger 1, HTTP Request 4.5, Code 2, Remove Duplicates 2, Google Sheets 4.7. This repo does not pin a minimum n8n release number.
- An xAI API key that can call `POST /v1/responses` with model `grok-4` and the `web_search` tool. Create the key on the [xAI console API keys page](https://console.x.ai/team/default/api-keys). Keep the key in n8n's credential store. n8n's xAI credential sends it as `Authorization: Bearer <API key>` ([n8n xAI credential docs](https://docs.n8n.io/integrations/builtin/credentials/xai/)).
- A Google account and a spreadsheet you control. Connect it with n8n's [Google credentials](https://docs.n8n.io/integrations/builtin/credentials/google/). Self-hosted n8n needs your own Google OAuth client; n8n Cloud has its own connection flow. Follow the guide for the edition you run.
- No paid service is bundled here. xAI and Google bill their own accounts.

## Setup

1. Create a Google Sheet. Add a tab named `Leads`. Put this header in row 1 (tab-separated so it pastes into columns):

   ```text
   dedupe_key	business_name	location	category	phone	email	website	facebook_url	address	google_maps_url	google_profile_status	classification	rating	review_count	review_url	source_urls	verification_date	evidence_notes	score	score_rationale	sales_pitch	product_name	est_units	revenue_low_bzd	revenue_high_bzd	revenue_mid_bzd	est_order_cost_bzd	est_gross_profit_mid_bzd	approval_status
   ```

   The Sheets node matches on `dedupe_key`. Its mapping mode is **Map Automatically** (`autoMapInputData`). The node schema stored in the file lists only that match column. Other fields are the Code node's output. The node option for extra fields is **Insert in New Column(s)**, so an input field with no header can be added as a new column. Creating the full header first keeps names and order stable. See [Append or Update Row](https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets/sheet-operations.md).

2. In n8n, create a credential of type **xAi** and paste your API key. Create a **Google Sheets OAuth2** credential and complete its sign-in.

3. Import [workflows/lead-generation-engine.json](workflows/lead-generation-engine.json). In the workflow list or editor, use **Import from File** and select that JSON file.

4. Open **Grok Discover Businesses**. The credential id in the file is `REPLACE_ME`, and the label is `xAI API`. Choose the xAI credential you created. Leave the URL as `https://api.x.ai/v1/responses`.

5. Open **Save Leads to Google Sheets**. Choose your Google Sheets credential (`REPLACE_ME` in the file, label `Google Sheets account`). Replace `YOUR_SHEET_ID` in `https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit` with your spreadsheet id, or pick the document in the node. The sheet name must stay `Leads` unless you rename the tab and the node together.

6. Edit the product name, prices, and region if the shipped defaults are not your offer. The section **Customize** below lists each place to change.

7. Save the workflow and execute it from **Start Lead Engine**. The HTTP step can take several minutes because web search is on and the timeout is 5 minutes. When it finishes, read the `Leads` tab. Every new or updated row should show `Pending human approval`.

8. Read the row, open `source_urls`, and decide whether to contact the business. The workflow stops at the sheet.

Credential ids in n8n belong to one n8n instance. After import you always re-select credentials. Do not commit a workflow export that contains a real credential id, API key, or spreadsheet id.

## What the model is asked to return

The system prompt tells Grok to search the public web for real, currently operating businesses, to avoid inventing businesses, phone numbers, emails, URLs, ratings, review counts, or review URLs, and to use null when a value was not on a page it visited. Each business needs at least one source URL. The model may name the offer from the user message. It is told not to invent a price, a package size, or claims about what the offer does. The prompt defines `google_profile_status` as:

| Status | Meaning in the prompt |
| --- | --- |
| `existing` | A Google Maps listing was found, with a rating and reviews |
| `incomplete` | A listing was found but key info is missing (hours, phone, photos, website, few or no reviews) |
| `none_found` | The model searched and found no Google listing |
| `uncertain` | The model cannot tell |

`score` is a 0–100 sales-potential figure based on evidence the prompt names (customer-facing business, review-volume gap, missing profile, reachable contact), and the prompt says to lower it when evidence is thin. `sales_pitch` is a short in-person pitch of 3–4 sentences in plain English that mentions only facts the model found.

Those are instructions to the model. They are not a guarantee. The Code node does not open the source pages. Read [docs/prompt-and-validation.md](docs/prompt-and-validation.md) for the exact prompt text and the checks that follow it.

## Output columns

Names below are the fields the Code node emits. [docs/example-output.md](docs/example-output.md) shows two full rows marked as example data.

| Column | What it contains |
| --- | --- |
| `dedupe_key` | Lowercased business name and location, accents removed, joined by a vertical bar |
| `business_name` | Trimmed name. Rows with no name are dropped |
| `location` | Trimmed location string from the model |
| `category` | Trimmed category string from the model |
| `phone` | Trimmed text, or null. Not checked as a phone number |
| `email` | Trimmed text, or null. Not checked as an email address |
| `website` | Kept only when it starts with `http://` or `https://` |
| `facebook_url` | Kept only when it starts with `http://` or `https://` |
| `address` | Trimmed text, or null |
| `google_maps_url` | Kept only when it starts with `http://` or `https://` |
| `google_profile_status` | One of the four statuses. The code can change this to `uncertain` |
| `classification` | A fixed label for that status, from the Code node |
| `rating` | A number, or null |
| `review_count` | A number, or null |
| `review_url` | Kept only for an `http(s)` URL that matches `google.com`, `g.page`, `goo.gl/maps`, or `maps.app.goo.gl` |
| `source_urls` | Kept `http(s)` URLs joined by a space, a vertical bar, and a space. Empty string when none remain |
| `verification_date` | UTC date the Code node ran, `YYYY-MM-DD` |
| `evidence_notes` | The model's notes, plus any notes the code added |
| `score` | Integer 0–100. `uncertain` rows are capped at 40 |
| `score_rationale` | The model's rationale, trimmed |
| `sales_pitch` | The model's pitch, or a one-line fallback that names `PRODUCT_NAME` if the pitch is blank |
| `product_name` | The `PRODUCT_NAME` constant. The same label on every row of that run |
| `est_units` | 10 for `existing` and `incomplete`; 5 for `none_found` and `uncertain`, unless you edit `ORDER_QTY` |
| `revenue_low_bzd` | `est_units * PRICE_LOW` |
| `revenue_high_bzd` | `est_units * PRICE_HIGH` |
| `revenue_mid_bzd` | `est_units * (PRICE_LOW + PRICE_HIGH) / 2` |
| `est_order_cost_bzd` | `est_units * UNIT_COST` |
| `est_gross_profit_mid_bzd` | `est_units * ((PRICE_LOW + PRICE_HIGH) / 2 - UNIT_COST)` |
| `approval_status` | Always `Pending human approval` |

With the constants shipped in the workflow (`PRICE_LOW` 50, `PRICE_HIGH` 80, `UNIT_COST` 1, and the quantities below), the estimate is:

| Status after the code checks | Units | Low BZ$ | High BZ$ | Mid BZ$ | Order cost BZ$ | Mid gross profit BZ$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `existing` | 10 | 500 | 800 | 650 | 10 | 640 |
| `incomplete` | 10 | 500 | 800 | 650 | 10 | 640 |
| `none_found` | 5 | 250 | 400 | 325 | 5 | 320 |
| `uncertain` | 5 | 250 | 400 | 325 | 5 | 320 |

These figures are the shipped constants multiplied out. Treat them as a worksheet estimate. Replace the constants with your own product and prices before you rely on the columns.

Classification text the code writes:

- `existing`: `Existing Google profile`
- `incomplete`: `Incomplete Google profile`
- `none_found`: `No Google profile found`
- `uncertain`: `Uncertain - manual verification required`

A later run updates a sheet row when `dedupe_key` matches. It does not keep a history of earlier pitches or scores.

## Customize

Edit the imported workflow in n8n, then export again only if you mean to publish the change. Keep `REPLACE_ME` and `YOUR_SHEET_ID` in any file you commit. If you change the count, the offer name, or the price constants in a published copy, update this README and `docs/` so they still match.

**Product and price.** At the top of **Validate, Classify and Price**:

```javascript
const PRODUCT_NAME = 'Local business offer';
const PRICE_LOW = 50, PRICE_HIGH = 80, UNIT_COST = 1;
const ORDER_QTY = { existing: 10, incomplete: 10, none_found: 5, uncertain: 5 };
const REQUESTED_COUNT = 20;
```

`PRODUCT_NAME` is copied onto every row. `PRICE_LOW` and `PRICE_HIGH` are the low and high unit price in BZ$. `UNIT_COST` is the assumed cost of one unit in BZ$. `ORDER_QTY` is the first-order size for each profile status after the checks. Low, high, mid, order cost, and mid gross profit are all calculated from these numbers. `UNIT_COST` is an assumption in the code, not a measured unit cost.

The user message in **Grok Discover Businesses** has a separate sentence, `The offer you may mention by name only is "Local business offer".` Change that sentence when you change `PRODUCT_NAME`, if the pitch should use the same words. The code does not read the user message. The two places can drift if you edit only one.

**How many businesses.** The user message says `Find 20`. The code constant `REQUESTED_COUNT` is 20. The node inspects at most `REQUESTED_COUNT + 5` businesses from the answer and returns at most `REQUESTED_COUNT`. Change the number in the user message and `REQUESTED_COUNT` together.

**City, region, or country.** The user message lists the six Belize districts. The schema hint on `location` repeats those district names. Change both when you point the search somewhere else. `location` is a free string. The code does not test that the town is inside the region you named.

**Business categories.** The same user message lists the preferred categories. `category` is a free string, not a closed list. Replace that sentence to prefer a different set of businesses.

**Model.** The JSON body sets `"model": "grok-4"`. This repository is written for that value.

**Sheet.** The document URL and the sheet name `Leads` are on **Save Leads to Google Sheets**. The match column is `dedupe_key`.

## Limitations and responsible use

Treat the sheet as a queue a person works through before any contact.

- Verify the business, the Google listing, and any phone, email, or URL before you rely on them. The prompt forbids inventing those fields. The code only checks shape: status values, score range, whether a string looks like an `http(s)` URL, and whether a review URL looks like a Google link.
- The code does not download `source_urls`. A URL can be well-formed and still be the wrong page, or a page about a business that has closed.
- `verification_date` is the date the node ran. It is not the date the web page was published.
- `score` is a heuristic. After rounding and clamping, an `uncertain` row is capped at 40. It is not a probability of a sale.
- The money columns are the constants in the Code node. They are not a price the model found and not a quote.
- Duplicate detection in this run is the normalized name plus the normalized location. "Café" and "Cafe" in the same location collapse to one key. Two different businesses that normalize the same way do too. A later run updates the matching sheet row.
- The pitch in the prompt is for an in-person conversation. This workflow does not send it.
- Collecting public business details still calls for care. Limit who can open the spreadsheet. Do not republish contact details. Follow the privacy and anti-spam rules that apply where you and the business are, and get consent before any bulk or electronic message.
- `approval_status` is a label the code writes. The workflow does not wait for someone to change it before writing the row.

## Built with Grok

The research step calls Grok through the xAI Responses API: `POST https://api.x.ai/v1/responses`, model `grok-4`, tool `web_search`, and a strict JSON schema named `leads`. The request shape is the one documented for [create a response](https://docs.x.ai/docs/api-reference). n8n's HTTP Request node sends it with the xAI credential. A Code node then checks the text and applies the order estimate. There is no separate agent framework in this repo.

This is an open-source workflow for people building with Grok, including applicants to [Grok for Builders](https://grok.com/builders), xAI's program for developers and open-source maintainers building with Grok.

## Repository layout

| Path | Purpose |
| --- | --- |
| `workflows/lead-generation-engine.json` | Workflow to import into n8n |
| `docs/prompt-and-validation.md` | Prompt text and what the Code node does |
| `docs/images/n8n-run.png` | Screenshot of one successful n8n run, with contact columns blurred |
| `docs/example-output.md` | Example rows, labeled as fake data |
| `scripts/validate_workflow.py` | Parses the workflow, scans it for secrets, and rejects the old product wording |
| `.github/workflows/validate.yml` | Runs that script on push and pull request |
| `.env.example` | Reminder of values you type into n8n. The workflow does not load this file |

## Before you share the repo link

- Add GitHub topics if they are still empty. A fitting set is `n8n`, `grok`, `xai`, `lead-generation`, `google-sheets`, `belize`.
- A description that matches this workflow: "n8n workflow that uses Grok to research local businesses across Belize, then checks the answer, estimates a first order in Belize dollars, and saves lead rows to Google Sheets for a person to approve."
- The screenshot in `docs/images/n8n-run.png` is the canvas after one run, with contact columns blurred. Do not commit an unblurred sheet of contacts.
- Keep API keys, OAuth tokens, and the real spreadsheet id out of git. `.gitignore` ignores `.env` and `n8n/.env`.

## License

MIT. Copyright 2026 JayMontii. See [LICENSE](LICENSE).

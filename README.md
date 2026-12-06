# TAPLAB Lead Engine

An n8n workflow that asks Grok to research local businesses in Orange Walk and Corozal, Belize, then checks the answer, estimates a first NFC-card order in Belize dollars, and saves one row per business to Google Sheets.

Tap Lab Belize sells NFC Google review cards, review stands, and Google Business Profile setup to local businesses. The workflow is a research step for that sales work. A person reviews every row before anyone is contacted. The sheet column `approval_status` is set to `Pending human approval` on every row. Nothing in this workflow sends email, SMS, or a pitch.

The default search area is Orange Walk Town/District and Corozal Town/District. Prices in the code are assumptions: BZ$50–80 per card, a BZ$1 card cost, and a first-order size of 10 or 5 cards depending on the Google profile status.

This repository publishes the workflow. It does not include a live API response or a list of real leads.

## Flow

```mermaid
flowchart LR
  startNode["Start Lead Engine"] --> grokNode["Grok Discover Businesses"]
  grokNode --> codeNode["Validate, Classify and Price"]
  codeNode --> dedupeNode["Remove Duplicate Businesses"]
  dedupeNode --> sheetNode["Save Leads to Google Sheets"]
```

1. **Start Lead Engine.** Manual trigger. The workflow runs when you execute it in n8n.
2. **Grok Discover Businesses.** HTTP POST to `https://api.x.ai/v1/responses` with the n8n xAI credential. The body asks `grok-4` to use the `web_search` tool and return strict JSON: 20 currently operating businesses, split roughly evenly between the two districts, preferring customer-facing places (restaurants, hotels, salons, tour operators, shops, clinics, gyms). The node waits up to 300000 ms and is set to try twice, with 5 seconds between attempts.
3. **Validate, Classify and Price.** Reads the model text, checks a few structural rules, classifies the Google profile gap, and calculates the estimate. Details are in [docs/prompt-and-validation.md](docs/prompt-and-validation.md).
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
   dedupe_key	business_name	location	category	phone	email	website	facebook_url	address	google_maps_url	google_profile_status	classification	rating	review_count	review_url	source_urls	verification_date	evidence_notes	score	score_rationale	sales_pitch	est_cards	revenue_low_bzd	revenue_high_bzd	revenue_mid_bzd	est_card_cost_bzd	est_gross_profit_mid_bzd	approval_status
   ```

   The Sheets node matches on `dedupe_key`. Its mapping mode is **Map Automatically** (`autoMapInputData`). The node schema stored in the file lists only that match column. Other fields are the Code node's output. The node option for extra fields is **Insert in New Column(s)**, so an input field with no header can be added as a new column. Creating the full header first keeps names and order stable. See [Append or Update Row](https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets/sheet-operations.md).

2. In n8n, create a credential of type **xAi** and paste your API key. Create a **Google Sheets OAuth2** credential and complete its sign-in.

3. Import [workflows/taplab-lead-engine.json](workflows/taplab-lead-engine.json). In the workflow list or editor, use **Import from File** and select that JSON file.

4. Open **Grok Discover Businesses**. The credential id in the file is `REPLACE_ME`, and the label is `xAI API`. Choose the xAI credential you created. Leave the URL as `https://api.x.ai/v1/responses`.

5. Open **Save Leads to Google Sheets**. Choose your Google Sheets credential (`REPLACE_ME` in the file, label `Google Sheets account`). Replace `YOUR_SHEET_ID` in `https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit` with your spreadsheet id, or pick the document in the node. The sheet name must stay `Leads` unless you rename the tab and the node together.

6. Save the workflow and execute it from **Start Lead Engine**. The HTTP step can take several minutes because web search is on and the timeout is 5 minutes. When it finishes, read the `Leads` tab. Every new or updated row should show `Pending human approval`.

7. Read the row, open `source_urls`, and decide whether to contact the business. The workflow stops at the sheet.

Credential ids in n8n belong to one n8n instance. After import you always re-select credentials. Do not commit a workflow export that contains a real credential id, API key, or spreadsheet id.

## What the model is asked to return

The system prompt tells Grok to search the public web for real, currently operating businesses, to avoid inventing businesses, phone numbers, emails, URLs, ratings, review counts, or review URLs, and to use null when a value was not on a page it visited. Each business needs at least one source URL. The prompt defines `google_profile_status` as:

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
| `classification` | A fixed sentence for that status, from the Code node |
| `rating` | A number, or null |
| `review_count` | A number, or null |
| `review_url` | Kept only for an `http(s)` URL that matches `google.com`, `g.page`, `goo.gl/maps`, or `maps.app.goo.gl` |
| `source_urls` | Kept `http(s)` URLs joined by a space, a vertical bar, and a space. Empty string when none remain |
| `verification_date` | UTC date the Code node ran, `YYYY-MM-DD` |
| `evidence_notes` | The model's notes, plus any notes the code added |
| `score` | Integer 0–100. `uncertain` rows are capped at 40 |
| `score_rationale` | The model's rationale, trimmed |
| `sales_pitch` | The model's pitch, or a one-line TAPLAB fallback if the pitch is blank |
| `est_cards` | 10 for `existing` and `incomplete`; 5 for `none_found` and `uncertain` |
| `revenue_low_bzd` | `est_cards * 50` |
| `revenue_high_bzd` | `est_cards * 80` |
| `revenue_mid_bzd` | `est_cards * 65` |
| `est_card_cost_bzd` | `est_cards * 1` |
| `est_gross_profit_mid_bzd` | `est_cards * 64` |
| `approval_status` | Always `Pending human approval` |

With the constants shipped in the workflow, the estimate is:

| Status after the code checks | Cards | Low BZD | High BZD | Mid BZD | Card cost BZD | Mid gross profit BZD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `existing` | 10 | 500 | 800 | 650 | 10 | 640 |
| `incomplete` | 10 | 500 | 800 | 650 | 10 | 640 |
| `none_found` | 5 | 250 | 400 | 325 | 5 | 320 |
| `uncertain` | 5 | 250 | 400 | 325 | 5 | 320 |

These figures are the shipped constants multiplied out. Treat them as a worksheet estimate.

Classification text the code writes:

- `existing`: `Existing Google profile - sell NFC review cards`
- `incomplete`: `Incomplete Google profile - offer profile optimization`
- `none_found`: `No profile found - investigate and offer Google Business Profile setup`
- `uncertain`: `Uncertain - manual verification required`

A later run updates a sheet row when `dedupe_key` matches. It does not keep a history of earlier pitches or scores.

## Customize

Edit the imported workflow in n8n, then export again only if you mean to publish the change. Keep `REPLACE_ME` and `YOUR_SHEET_ID` in any file you commit.

**City or region.** The user message in **Grok Discover Businesses** asks for Orange Walk Town/District and Corozal Town/District. The schema hint on `location` says `Orange Walk or Corozal (town/village)`. Change both when you point the search somewhere else. `location` is a free string. The code does not test that the town is inside the region you named.

**Business categories.** The same user message lists the preferred categories. `category` is a free string, not a closed list.

**How many businesses.** The user message asks for 20. The code inspects at most the first 25 returned businesses and outputs at most 20. Change the message and both limits together if you want a different cap.

**Pricing.** At the top of **Validate, Classify and Price**:

```javascript
const PRICE_LOW = 50, PRICE_HIGH = 80, CARD_COST = 1;
const CARDS = { existing: 10, incomplete: 10, none_found: 5, uncertain: 5 };
```

Low, high, mid, cost, and mid gross profit are all calculated from these numbers. `CARD_COST` is an assumption in the code, not a measured unit cost.

**Model.** The JSON body sets `"model": "grok-4"`. This repository is written for that value.

**Sheet.** The document URL and the sheet name `Leads` are on **Save Leads to Google Sheets**. The match column is `dedupe_key`.

## Limitations and responsible use

Treat the sheet as a queue a person works through before any contact.

- Verify the business, the Google listing, and any phone, email, or URL before you rely on them. The prompt forbids inventing those fields. The code only checks shape: status values, score range, whether a string looks like an `http(s)` URL, and whether a review URL looks like a Google link.
- The code does not download `source_urls`. A URL can be well-formed and still be the wrong page, or a page about a business that has closed.
- `verification_date` is the date the node ran. It is not the date the web page was published.
- `score` is a heuristic. After rounding and clamping, an `uncertain` row is capped at 40. It is not a probability of a sale.
- Duplicate detection in this run is the normalized name plus the normalized location. "Café" and "Cafe" in the same location collapse to one key. Two different businesses that normalize the same way do too. A later run updates the matching sheet row.
- The pitch in the prompt is for an in-person conversation. This workflow does not send it.
- Collecting public business details still calls for care. Limit who can open the spreadsheet. Do not republish contact details. Follow the privacy and anti-spam rules that apply where you and the business are, and get consent before any bulk or electronic message.
- `approval_status` is a label the code writes. The workflow does not wait for someone to change it before writing the row.

## Built with Grok

The research step calls Grok through the xAI Responses API: `POST https://api.x.ai/v1/responses`, model `grok-4`, tool `web_search`, and a strict JSON schema named `leads`. The request shape is the one documented for [create a response](https://docs.x.ai/docs/api-reference). n8n's HTTP Request node sends it with the xAI credential. A Code node then checks and prices the text. There is no separate agent framework in this repo.

This is the open-source project for an application to [Grok for Builders](https://grok.com/builders), xAI's program for developers and open-source maintainers building with Grok.

## Repository layout

| Path | Purpose |
| --- | --- |
| `workflows/taplab-lead-engine.json` | Workflow to import into n8n |
| `docs/prompt-and-validation.md` | Prompt text and what the Code node does |
| `docs/example-output.md` | Example rows, labeled as fake data |
| `scripts/validate_workflow.py` | Parses the workflow and scans it for secrets |
| `.github/workflows/validate.yml` | Runs that script on push and pull request |
| `.env.example` | Reminder of values you type into n8n. The workflow does not load this file |

## Before you share the repo link

- Add a GitHub description and topics once the project is public. A description that matches the workflow: "n8n workflow that uses Grok to research local businesses in Orange Walk and Corozal, Belize, then checks, prices, and saves lead rows to Google Sheets for a person to approve."
- Topics that fit: `n8n`, `grok`, `xai`, `lead-generation`, `google-sheets`, `belize`.
- Add a screenshot only after you have run the workflow yourself. This repo does not include one, and it should not include a sheet full of real contacts.
- Keep API keys, OAuth tokens, and the real spreadsheet id out of git. `.gitignore` ignores `.env` and `n8n/.env`.

## License

MIT. Copyright 2026 JayMontii. See [LICENSE](LICENSE).

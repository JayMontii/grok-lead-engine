# Prompt and validation

This page describes the **Grok Discover Businesses** and **Validate, Classify and Price** nodes in [workflows/lead-generation-engine.json](../workflows/lead-generation-engine.json). Quotations are the text in that file.

## Request

The HTTP Request node sends:

| Setting | Value in the workflow |
| --- | --- |
| Method and URL | `POST https://api.x.ai/v1/responses` |
| Authentication | Predefined credential type `xAiApi` (id `REPLACE_ME`, label `xAI API`) |
| Model | `grok-4` |
| Tools | One tool, `{ "type": "web_search" }` |
| Response format | JSON schema named `leads`, `strict: true`, `additionalProperties: false` on the object and on each business |
| Timeout | 300000 ms |
| Retry | `retryOnFail` true, `maxTries` 2, `waitBetweenTries` 5000 |

The node does not put an API key in the JSON body. n8n attaches the xAI credential.

### System message

> You are a careful local-business researcher. Use web search to find real, currently operating businesses. NEVER invent businesses, phone numbers, emails, URLs, ratings, review counts or review URLs. If a value was not found on a public page you actually saw, use null. Every business must have at least one source URL you actually visited. google_profile_status: existing = Google Maps listing found with rating and reviews; incomplete = listing found but missing key info (hours, phone, photos, website, few/no reviews); none_found = searched and no Google listing found; uncertain = cannot tell. score = 0-100 sales potential based on evidence (customer-facing business, review volume gap, missing profile, reachable contact). Lower it when evidence is thin. sales_pitch = a short personalized in-person pitch (3-4 sentences, friendly, plain English) that mentions only facts you found. You may name the offer given in the user message. Do not invent a price, a package size, or claims about what the offer does. Return JSON only.

### User message

> Find 20 currently operating local businesses across Belize, covering all six districts: Belize, Cayo, Orange Walk, Corozal, Stann Creek, and Toledo. Spread the list across the districts rather than concentrating on one. Prefer customer-facing businesses (restaurants, hotels, salons, tour operators, shops, clinics, gyms). The offer you may mention by name only is "Local business offer". Return an object {"businesses":[...]} with exactly the requested fields for each business.

The count (`Find 20`), the district list, the category list, and the offer name are the sentences to edit when you change scope. The Code node has its own `REQUESTED_COUNT` and `PRODUCT_NAME`. The code does not read this message, so edit both places.

### Fields the schema requires on each business

`business_name`, `location`, `category`, `phone`, `email`, `website`, `facebook_url`, `address`, `google_maps_url`, `google_profile_status`, `rating`, `review_count`, `review_url`, `source_urls`, `evidence_notes`, `score`, `score_rationale`, `sales_pitch`.

`google_profile_status` is an enum: `existing`, `incomplete`, `none_found`, `uncertain`.

`phone`, `email`, `website`, `facebook_url`, `address`, `google_maps_url`, `rating`, `review_count`, and `review_url` allow null. `source_urls` is an array of strings. The schema hint on `location` is `Town or village and district in Belize (Belize, Cayo, Orange Walk, Corozal, Stann Creek, or Toledo)`. That hint is not a hard enum. `location` is a string.

## How the code reads the response

The Code node uses the first input item only.

1. If that JSON has an `error` property, it throws `Grok API error:` plus a short JSON snippet of the error.
2. It takes `output_text` when that string is present.
3. Otherwise it walks `output`. For each item with `type` `message`, it concatenates `content` entries whose `type` is `output_text`.
4. If no text was found, it throws `Grok returned no text output. Check model access and web search availability.`
5. It parses the text with `JSON.parse`. On failure it throws `Grok output was not valid JSON:` plus the first 200 characters.
6. It expects `businesses` to be a non-empty array. Otherwise it throws `Grok returned zero businesses.`

It then looks at the first `REQUESTED_COUNT + 5` businesses (25 when the constant is 20) and returns at most `REQUESTED_COUNT` rows. A business with no name is skipped. If every item in that slice lacks a name, the node returns an empty list. That case does not throw.

## Checks on each business

Helpers in the node:

- A URL is kept only when the value is a string whose trimmed text matches `^https?://`.
- Blank, null, and undefined strings become null. Other values are trimmed.
- `dedupe_key` is `norm(name) + "|" + norm(location)`. `norm` lowercases, strips Unicode combining marks, turns every run of non-alphanumeric characters into a single space, and trims. A missing location becomes an empty string on the right side of the `|`.

Status and score:

- A status outside the four enum values is set to `uncertain`.
- If no source URL survives the URL check, status becomes `uncertain` and the note `No source URL - needs manual verification.` is added.
- If status is `existing` or `incomplete` and there is no Maps URL, status becomes `uncertain` and the note `Profile claimed but no Maps URL.` is added.
- `score` is passed through JavaScript `Math.round`. A non-finite value becomes 0. The result is clamped to 0–100. If the status at this point is `uncertain`, the score is then capped at 40. That cap also applies when the code itself changed the status to `uncertain`.

Other fields:

- `website` and `facebook_url` must look like `http(s)` URLs or they become null. `facebook_url` is not checked to contain `facebook.com`.
- `review_url` must look like an `http(s)` URL and match `google.com`, `g.page`, `goo.gl/maps`, or `maps.app.goo.gl` (case insensitive). Otherwise it is null. Dropping `review_url` does not change the status.
- `rating` and `review_count` are kept only when their type is number. A numeric string becomes null.
- `source_urls` in the output is the kept URLs joined with ` | `. When none remain, the value is an empty string.
- `evidence_notes` is the model's note plus any notes from the checks, separated by spaces.
- `verification_date` is today's UTC date in `YYYY-MM-DD` from the clock on the n8n machine.
- `sales_pitch` uses the trimmed model text. If that is empty, the fallback is:

  `Hi. I would like to talk about <PRODUCT_NAME> at <business name>. Could I stop by for a few minutes?`

  The fallback inserts the `PRODUCT_NAME` constant and the original `business_name` value from the model. It is a single request. The prompt had asked the model for 3–4 sentences.

## Classification and the order estimate

The code sets `classification` from the status after the checks. `product_name` is the constant `PRODUCT_NAME` on every row. `est_units` comes from `ORDER_QTY`:

| Status | `classification` | `est_units` with the shipped `ORDER_QTY` |
| --- | --- | ---: |
| `existing` | Existing Google profile | 10 |
| `incomplete` | Incomplete Google profile | 10 |
| `none_found` | No Google profile found | 5 |
| `uncertain` | Uncertain - manual verification required | 5 |

Constants at the top of the node. The comment there labels the money as BZD:

```javascript
const PRODUCT_NAME = 'Local business offer';
const PRICE_LOW = 50, PRICE_HIGH = 80, UNIT_COST = 1;
const ORDER_QTY = { existing: 10, incomplete: 10, none_found: 5, uncertain: 5 };
const REQUESTED_COUNT = 20;
```

| Output field | Formula |
| --- | --- |
| `revenue_low_bzd` | `est_units * PRICE_LOW` |
| `revenue_high_bzd` | `est_units * PRICE_HIGH` |
| `revenue_mid_bzd` | `est_units * (PRICE_LOW + PRICE_HIGH) / 2` |
| `est_order_cost_bzd` | `est_units * UNIT_COST` |
| `est_gross_profit_mid_bzd` | `est_units * ((PRICE_LOW + PRICE_HIGH) / 2 - UNIT_COST)` |

With the shipped numbers, a 10-unit row is BZ$500 / BZ$800 / BZ$650, order cost BZ$10, mid gross profit BZ$640. A 5-unit row is BZ$250 / BZ$400 / BZ$325, order cost BZ$5, mid gross profit BZ$320.

`approval_status` is the string `Pending human approval` on every row. No later node reads that column. The workflow does not send the pitch.

Worked example of the status override, using the rules above and no real business: a model row with status `existing`, score 90, and no Maps URL becomes status `uncertain`, score 40, `est_units` 5, classification `Uncertain - manual verification required`, and the evidence note gains `Profile claimed but no Maps URL.`

## What happens after the code node

**Remove Duplicate Businesses** compares `dedupe_key` and removes repeated values in the current input. Its options object is empty. It does not, by itself, remember keys from older executions.

**Save Leads to Google Sheets** uses operation `appendOrUpdate`, sheet name `Leads`, document URL `https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit`, mapping mode `autoMapInputData`, matching column `dedupe_key`, and `handlingExtraData` `insertInNewColumn`. A later run that produces the same `dedupe_key` updates that sheet row.

## When a run fails

The messages above are the ones the Code node throws. Typical causes:

- The xAI credential is missing or the key cannot call this model or the web search tool.
- The HTTP node returned an error payload.
- The response text was empty or was not the JSON object the schema describes.

The workflow has no second path for those failures. Fix the credential or the request, then run it again from the manual trigger.

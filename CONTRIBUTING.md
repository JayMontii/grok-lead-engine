# Contributing

Thanks for improving the TAPLAB Lead Engine. The workflow is a research aid. Changes should stay honest about what Grok is asked to do and what the Code node actually checks.

## How to suggest a change

1. Open an issue or a pull request that describes the behavior you want.
2. Keep secrets out of the diff. That includes xAI API keys, Google OAuth tokens, real spreadsheet ids, and exported n8n credential ids. The workflow file should keep the credential id `REPLACE_ME` and the document id `YOUR_SHEET_ID`.
3. If you change the prompt, the pricing constants, the node names, or the sheet columns, update `README.md` and `docs/` in the same change so they still match the JSON.
4. Run the checker before you push:

   ```bash
   python3 scripts/validate_workflow.py
   ```

   It parses `workflows/taplab-lead-engine.json` and fails if that file contains secret-shaped strings. GitHub Actions runs the same script.

## Scope

Bug fixes, clearer setup notes, and safer validation are welcome. Please do not add a step that emails or messages businesses automatically. The pitch is written for a person to review first.

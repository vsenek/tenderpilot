# TenderPilot | Translation bid review

[Open TenderPilot](https://tenderpilot-agency-radar.courteoushymn8.chatgpt.site/) · [GitHub Pages](https://vsenek.github.io/tenderpilot/) · [Product case](https://vsenek.github.io/tenderpilot/public/#case)

A small translation agency can use TenderPilot to read a public notice, inspect the evidence behind each term and price the job against payment timing. This is a pre-pilot build. No customer adoption or savings have been measured.

[Private pilot deployment guide (RU)](PRODUCTION.md) · [13-role review](tools/pilot_flow/README.md)

## Agency workspace
Set language directions, costs and capacity under Agency profile. Expand a tender and choose Open bid review. Edit the quote and save it back to the same radar card. New reviews can also be added to My documents. The profile, estimates and imported review excerpts stay in local storage on the current origin. The hosted radar queries TED and includes eight dated UNGM notices. TED cutoffs with a common explicit time and UTC offset across the listed lots are normalized to UTC. Mixed lot cutoffs or missing time/offset remain unverified and cannot receive the green 'Meets target' label. Open the source notice to check the selected lot before bidding. Cached date-only rows are also unverified. GitHub Pages runs the bundled notices offline. The Python server supports document parsing. Run node checks.cjs to verify matching and pricing. Run node build.mjs to bundle the hosted worker.

## Try it
Open public/index.html in a browser for the standalone version. Use New review to paste a notice. Browser mode supports plain text or TXT, one term per line. It uses simple rules, keeps history in memory and leaves date checks to the reviewer.

For the server version run python3 server.py from this directory and open http://127.0.0.1:8080. Python 3.10+ handles TXT and DOCX. For text PDFs install dependencies with python3 -m pip install -r requirements.txt. Scanned documents need OCR outside the app. Maximum upload is 4 MiB, maximum extracted length is 80,000 characters. For a private hosted pilot use PILOT_MODE=pilot with PILOT_USERS behind HTTPS and a persistent writable PILOT_DB path. Follow PRODUCTION.md before exposing the service. Run the public demo as static files from public/ without credentials.

## Reproducible walkthrough
The fictional buyer offers €9,600 for 80,000 words. At €0.085 per word plus €500 fixed, cost is €7,300 and profit is €2,300. To reach a 25% margin the agency needs €9,733.34, which exceeds budget by €133.34. Keeping the original quote and reducing fixed costs to €400 reaches the target. An advance of 75% then covers €7,200 of costs before settlement. Verify the ISO requirement separately.

## Design choices
The server uses a clause finder, a literal evidence check and a decision rule. An expired submission date blocks a bid. Conflicting numeric clauses stay unresolved. Review the original text for time zones, revisions, lots, payment triggers and penalties. The planner uses integer cents and nets same-day flows. It assumes EUR, excludes VAT and treats the buyer's stated amount as a planning limit. Estimated values may not be binding caps.

Set PILOT_AI=1 and OPENAI_API_KEY on a private server to enable optional OpenAI extraction. OPENAI_MODEL selects the model. This sends tender text to OpenAI. The example runs in browser mode until resubmitted. The model proposes source passages. Code rejects non-verbatim evidence and computes the figures. Literal matching cannot verify meaning. API failures fall back to rules. CI uses generated text PDFs. Live model calls and unseen customer documents have not been validated. Keep PILOT_AI=0 for the closed pilot.

POST /api/analyze accepts JSON with text or filename and base64. GET /api/history returns up to 25 recent reviews per authenticated pilot login or local browser cookie. POST /api/feedback accepts id and useful (boolean). POST /api/delete accepts id or all=true for the current account. SQLite stores results including evidence. Retention defaults to 30 days. Schedule maintenance.py purge daily. Delete local radar copies separately. Use only public or redacted documents. GET /api/tenders provides public TED metadata, cached for 15 minutes. A failed refresh does not verify cached notices. GET /healthz checks database access.

## Verification
Run node smoke.cjs, node deadline-tests.mjs, python3 -m unittest -v, python3 evaluate.py and python3 experiment.py. For real-browser checks install Playwright (python3 -m pip install playwright==1.62.0 and python3 -m playwright install chromium), then run python3 browser_check.py. The browser check uses a local Python server and intercepted, deterministic TED fixtures, not production or live partner systems. It checks cutoff behavior, language switching, and viewport width at 360, 390, 768, 1024 and 1440 pixels. The GitHub Actions verification workflow repeats these checks on the isolated fix branch. The excerpt set is development data, eight submission dates, one volume and one lot estimate. Each check requires a matching field and a literal supporting excerpt. Seven dates share UNGM formatting. The experiment compares first-line input to full excerpts using the same rules. See comparison.json and evals.json. Inspired by https://github.com/google-research/harness2, this controlled comparison uses labeled examples. It does not run Google's recursive optimizer. Keep failed examples for regression checks and test on unseen full documents before claiming accuracy.

## Pilot
Recruit five independent estimators. Ask each for a completed public tender and the price they could accept. Alternate the order of spreadsheet and TenderPilot across equivalent briefs. Record minutes to a defensible decision, unsupported terms and disagreements with the actual bid. Stop if a missed exclusion changes a decision. Check whether anyone brings a second distinct job within seven days. The pilot has not started.

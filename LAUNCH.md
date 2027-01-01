# Commercial pilot

## Scope

The hosted radar is a public demonstration. It uses local browser storage, including on shared computers. A separate browser profile is required for each bureau. Never put customer information into the public demo. The invited Python service has per-account history and checks the active account before writes. Configure PILOT_MODE=pilot, different PILOT_USERS secrets and separate browser profiles as described in PRODUCTION.md. Run python -m unittest test_journey to exercise anonymous rejection, ownership, changed identity, deletion and feedback.

## Daily shortlist

The hosted radar refreshes on open, when the local date changes in an active tab and at 15-minute intervals. The New today filter excludes blocked profiles, old first-seen IDs and stale snapshots. First use sets a baseline containing all current matches. No email delivery is assumed. The TED worker uses at most five pages, retries once and serves explicitly stale metadata for less than a day. Lost browser storage resets the daily baseline. Use PILOT_PARSERS=1 node build.mjs with pdfjs-dist 5.6.205 installed for hosted browser PDF and DOCX support. The text layer is required. Upload up to six public attachments together. Total uploaded size is 4 MiB. Verify source evidence before quoting.

## Sales operations

See SALES.md. The public form records a random reference, language pair, plan and timestamp. The private tracker fetches the inbox with a server-only secret, shows new requests and accepts a reference supplied by the bureau. No contacts or secrets in this repository. Requests are anonymous until a bureau supplies its reference separately. The demonstration gives a receipt and lets the visitor copy it. It cannot contact an anonymous visitor. Do not count anonymous interest as a reachable lead; keep collection of contact details disabled pending verified seller/controller. The separate private brief is not a public form.

Proposed seller model is a Cyprus-based operator contracting directly with business clients. No verified business identity, establishment, tax or bank details have been supplied. Disable orders until these are verified and published in the terms and notice. Identify the controller, processor chain, safeguards, retention and channel for objections. Verify the applicable VAT treatment for each buyer. For the first monthly period issue a sequentially numbered EUR invoice after written acceptance. Include invoice and supply dates, supplier and customer legal details, applicable VAT IDs, quantity, unit rate, net amount, VAT treatment and total, payment deadline and verified account in the seller’s name. Reconcile by invoice number before enabling the paid period. No auto-renewal. See [EU invoicing guidance](https://taxation-customs.ec.europa.eu/taxation/vat/vat-businesses/invoicing_en) and [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng).

## Cost per review

The server records elapsed analysis milliseconds, document and character counts for each review. The operator reads the review ID under the planner. With PILOT_DB pointing to the service database, run commercial.py with --id, --seconds (manual work), --rate (EUR/hour), --external (actual API and OCR charges), --compute (EUR per elapsed second) and --fixed (allocated overhead per review). Use 0 only for known zero costs. Inputs and four-decimal EUR total are stored by ID in costs. A second entry replaces the earlier estimate. Deleting the review also removes its cost entry. These are service costs, separate from the bureau’s quote. No invented provider rates or live billing.

## Acceptance

qa/ungm.json contains manually selected excerpts from 20 UNGM notices, reviewed on 1 January 2027. Run python -m unittest test_launch and node smoke.cjs. Each checks date, language pairs, volume and absent budget on the supplied excerpts. No accuracy claim for whole tender packs. Verify complete attachments, amendments and economic decisions with the client. A rate per day is not an order quantity. An ambiguous multiple-lot amount must be verified manually. The sample order on the landing page is illustrative.

See [release acceptance](RELEASE_ACCEPTANCE.md) for the full-document check, cost measurement, isolated parser and stop conditions before launch.

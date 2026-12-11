# Recruitment website API transition and rollback

These are preparation instructions. No live website, GitHub Pages variable,
production database, Edge Function, DNS or public ingress has been changed.
The paired CRM implementation is local commit `564d687` on
`feat/recruitment-website-api`, based on the selected `9298b2e` release.
Keep Supabase Free until website continuity and CRM migration acceptance are both
confirmed. This branch is local; pushing/merging `main` would publish the site.

## Prepared change

The site keeps FR/NL/EN careers lists, generated vacancy detail URLs and SEO,
spontaneous/job-specific forms, consent, optional PDF/DOCX upload and existing
mailto correspondence. Shared transport `website-api.js` implements complete
pagination, object detail lookup and the multipart submission contract.

The four callers switch together through one build selection:

| Build variable | Meaning |
| --- | --- |
| `WEBSITE_API_MODE=supabase` | Existing feed/Edge Function; default and explicit legacy rollback selection. |
| `WEBSITE_API_MODE=crm` | Dedicated CRM API; no automatic legacy fallback on any failure. |
| `CRM_WEBSITE_API_BASE` | Approved HTTPS base ending in `/api/public`; loopback HTTP is allowed for synthetic QA only. |

No secret or CRM session belongs in these variables. The build emits
`website-api-config.js` with only the mode and base, includes configuration before
the callers, and versions all changed transport/configuration assets. The hourly
publisher reads the same selection; it must not keep building against Supabase
after the browser has moved to CRM. Both readers reject incomplete pagination.
Feed failures abort the build before replacing its previous output. A browser
failure shows existing failure/unverified states without submitting elsewhere.
The selected mode is also embedded in the generated HTML, so a missing/cached
configuration or transport script cannot silently select the old Supabase writer.

Each CRM form submission has a random UUID-v4 key, retained across failed retries
and closing/reopening the same unsent form. Confirmation clears the form for a new
submission. An ambiguous timeout never causes automatic delivery to another
backend. The CRM recognizes exact normalized duplicates across a page reload too.
Changed payload under an acknowledged/ambiguous key is refused; the translated
conflict message asks the applicant to contact the team before starting again.

## Local synthetic verification

Install `scripts/requirements.txt` in an isolated Python environment, then run:

```text
python scripts/test_website_api.py
python scripts/test_seo.py
```

Build with a synthetic jobs fixture and an explicitly loopback CRM base. Use
`scripts/validate.py <output>` to verify generated routes, script assets, language
links, structured data and sitemap. Do not build using the real public feed during
tests. For browser QA use `scripts/browser-website-api.cjs`, with an available
Playwright module and a loopback-only static server at `SITE_QA_ORIGIN`.
The browser blocks external traffic, asserts that no legacy fallback is used and
exercises three languages, lost-response retries, empty lists, expired details
and server failures. `WEBSITE_LIVE_SYNTHETIC=1` permits the dedicated synthetic
API fixture only at `http://127.0.0.1:8898`; never point that test at customer data.
Keep generated builds, environments, databases and screenshots under `test-runs`.

## Before any future cutover

Jeremy owns the release decision and coordinates the customer/hosting operator.
Giulio/IT confirms the website, Edge Function and publisher ownership. Kevin,
Giulio and Charlotte close all desktop apps/workers and pause their scheduled
tasks when instructed; Jeremy's maintenance PC stays closed too. Preserve the
approved targeted PC copies, attachment collection and shared-database recovery
requirements from the hosting migration plan.

1. Select and CI-validate the coordinated CRM and website commits. This work does
   not merge the stacked CRM PRs or authorize a new release. Preserve the previous
   website build/configuration and the signed desktop release for recovery.
2. Verify isolated PostgreSQL application/migration roles, migration/binding,
   service-role RLS policies including retry receipts, attachment mapping,
   encrypted local/off-site backups and tested restore. No native restore here
   changes Supabase managed services or grants.
3. Configure and verify the approved HTTPS API origin, exact website origins,
   body/time limits and trusted proxy client IP handling. Keep CRM administration
   private. No Graph or mail delivery is needed. Enter the server hash secret
   privately; preserve the existing Edge IP salt if suitable, or keep intake closed
   for its previous one-hour IP window. No credentials go into Pages or desktops.
4. Rehearse all four callers privately with synthetic records. Verify list/detail
   filtering, FR/NL/EN, existing public URLs/IDs, expiry/removal from generated HTML
   and sitemap, submission plus original CV bytes, durable retries, private inbox
   authentication, download/review and deletion/anonymisation. Confirm the watchdog
   and encrypted backup coverage for the eventual production target.

## Coordinated cutover sequence for later authorization

1. Pause the hourly Pages publisher and manual publication. Establish the approved
   desktop and worker fence. Fence and drain the old Edge submission writer before
   the final database snapshot; cached old website forms must receive a closed/
   unavailable response, not continue writing into the old source. A closed browser
   tab or a DNS change is not proof that this writer is fenced.
2. Verify the final shared-database and attachment backup and recovery points.
   Execute only the separately authorized migration/verification plan. Keep the
   Supabase source intact as the frozen rollback source; do not delete or upgrade it.
3. On the verified target, apply the selected additive migration with the migration
   credential. Keep the runtime credential free of DDL. Keep campaign sending,
   follow-ups, Graph intake and automatic alert email disabled throughout.
4. Set the approved website mode/base for the selected build, enable only the
   approved dedicated CRM website API and publish one coordinated site build.
   Recheck that all three browser callers and the hourly builder use the new source.
   Explicitly verify that old cached forms cannot write to Supabase.
5. Complete customer-approved acceptance before opening routine intake. Any
   production synthetic submission needs specific approval and a documented
   disposition; do not send a real email as a test. Confirm native application/CV
   counts, exact IDs, authenticated review and no duplication after a lost response.
6. Resume the publisher against CRM, then the approved hosted workflow. Desktop
   backends remain fenced to prevent simultaneous desktop/hosted writes. Record
   all-PC version/hold checks and customer acceptance separately.

## Rollback

Before hosted business writes, keep intake/publisher/desktops fenced and return
to the preserved website build/configuration and verified frozen source using the
approved recovery procedure. Reopen only one verified writer after checking that
the source still contains every accepted application and CV.

After hosted writes, a mode flip or frozen Supabase restore alone is unsafe.
Close the new intake, drain transactions, pause the publisher and retain a fresh
verified native database/files backup. Keep the new database and every retry
receipt. Prefer fixing forward; otherwise obtain approval for a bounded reverse
transfer/reconciliation of all new/changed records, attachments and application
IDs before reopening the old source. Reconcile CV bytes and consent/history,
not only row totals. Keep unresolved/ambiguous submissions held for a person;
never auto-replay them into both backends. If populated new fields or expiry
rules cannot be represented/enforced by the legacy feed, keep intake closed and
fix forward instead of silently publishing expired vacancies.

For code-only CRM rollback, retain the additive `e4a8c1d9f207` schema and data;
do not drop receipts/deadlines or stamp Alembic backwards. Use the previously
prepared runtime that separates migrations from startup. The old stock entrypoint
cannot run Alembic against an unknown newer revision. Disable the website API
before reverting its implementation, and keep the website writer fenced until
the selected transport/source is again verified.

Restore the preserved site artifact or explicitly select `supabase` only after
those data gates pass; resume the hourly publisher with that same selection.
Test cached-client behavior and private CRM authentication before reopening.
Supabase decommissioning needs separate approval after both acceptances and the
agreed rollback period, zero owned callers/old workers, retained independent
encrypted backups and documented retention/deletion obligations.

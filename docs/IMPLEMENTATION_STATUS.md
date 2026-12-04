# Armory Ledger Implementation Status

## v0.1.8 release preparation — source updated 2026-12-03

The application version is set to 0.1.8 and the public changelog includes the
completed v0.1.8 features, dated 2026-12-03 as requested. The v0.1.7 date is
corrected to 2026-11-30, matching its completed release schedule. Neither entry
is labeled as scheduled or unreleased. These dates do not themselves prove
publication.

An initial approved validation failed in the Python stage because host test
dependencies differed from those inside the candidate image. Running the suite
against the candidate's exact dependencies exposed a second issue: the minimal
runtime image intentionally has no Git, while release-workflow tests create
temporary Git repositories. The validator now builds a disposable test-runner
layer from the exact candidate image and adds Git only to that layer. Python tests
run there with source mounted read-only and database traffic confined to the
validator's disposable PostgreSQL network; the candidate application image stays
unchanged. Failure output is collected from the runner container before cleanup.

Verification after these changes: all 264 Python tests passed in a disposable,
network-isolated container; 2 opt-in PostgreSQL concurrency tests were skipped.
All 58 JavaScript tests passed using the configured Node/Jinja helper environment.
The dashboard quote test fixture now models a visible browser and the quote already
rendered by the server. `git diff --check` passed. Full release validation against
the final committed source tree, including PostgreSQL, migrations, startup health,
and HTTP checks, remains pending exact-tree approval; no candidate or schedule has
been created.

All four planned v0.1.8 checkpoints are accepted and committed on
`develop/v0.1.8`: Admin mobile layout (Dev.1), accessory compatibility (Dev.2),
Dashboard quotations (Dev.3), and the Admin Plugins/Authentik invitation
integration (Dev.4). The latest feature checkpoint is
`9bc9cc3c5e3eba6ef4d05fd085c80fe7328c5605`. Release preparation remains in
progress and does not claim that v0.1.8 has been published.

## v0.1.8 development scope complete — owner accepted 2026-12-03

All four planned v0.1.8 checkpoints are accepted and committed on
`develop/v0.1.8`: Admin mobile layout (Dev.1), accessory compatibility (Dev.2),
Dashboard quotations (Dev.3), and the Admin Plugins/Authentik invitation
integration (Dev.4). The latest checkpoint is
`9bc9cc3c5e3eba6ef4d05fd085c80fe7328c5605`. This records completion of
development scope; it does not by itself claim a v0.1.8 release or publication.

The owner began preplanning v0.1.9 for account deletion/private-data purge and
delegated platform invitations with per-user monthly credits, admin-managed
eligibility and caps, manual credit adjustments, and invite counts. Those
features are not implemented. User data export remains outside the current
v0.1.9 preplan.

## Owner-accepted — v0.1.8-dev.4 Admin Plugins and Authentik invitations (2026-12-03)

The first optional plugin adds Admin-only Plugins and Invite Users pages and
invites through Authentik API v3. The base URL, flow UUID, and token are
configured in the Admin UI; the token is encrypted in `system_settings` with the
existing `ARMORY_SECRET_KEY` and never returned to the browser. Incomplete
configuration leaves the integration unavailable without affecting startup or
OIDC login. Invitation create/send requests use a single-use, seven-day invite
with the recipient email prefilled. Authentik must have its own email and
invitation flow configured. No schema migration is required. Focused service,
storage-encryption and server-side route-boundary tests pass (11 tests) in a
temporary network-isolated container with source mounted read-only. Python AST
parsing, Jinja parsing of all affected templates, JavaScript syntax checking, and
`git diff --check` pass. The development rebuild completed without a new schema
migration; the app and database report healthy. The owner confirmed the test
invitation email arrived and accepted Dev.4. The integration does not create
accounts or manage groups, roles, or permissions.

Development baseline: branch `develop/v0.1.8`, starting at Dev.3 commit
`9e8c12a6c5c37ac0968d79d8ebd682aafbb4b940`. Four pre-existing user instruction
files remain untracked and untouched. The branch has no configured upstream.

## Owner-accepted — v0.1.8-dev.3 Liberty & Legacy dashboard quotations (2026-12-03)

The implementation adds the global quote model, one-time seed migration
`c3d91a6f2e40` after `b784130f7a7f`, authenticated active-quote delivery,
account-scoped display preferences, Dashboard rotation, a Settings tab, and
Armory Admin management pages. Seven focused backend tests pass in a disposable,
network-isolated container using synthetic SQLite data. Python AST parsing,
Jinja parsing of seven affected templates, JavaScript syntax checks, and
`git diff --check` pass. The JavaScript behavior suite is present but could not
run because `jsdom` is not installed in the host environment. The owner accepted
the Dashboard Quotes feature after browser review. A development rebuild also
applied migration `c3d91a6f2e40`; `alembic current` reports it as head, all nine
seeded quotes are active, and `/health` reports healthy with the database
connected on application version 0.1.7. The follow-up admin-list cleanup was
rebuilt on 2026-12-03 and the containers are healthy. The focused JS behavior
suite remains unrun because `jsdom` is unavailable; syntax checking passed.
Dev.3 is accepted and complete.

Baseline: `develop/v0.1.8` at `57ed5ea4746d007207cdb0a1f7e90c4808f223fc`,
with three pre-existing untracked instruction files and the user-supplied
`instructions/quotes.md` untracked before implementation. This branch has no
upstream configured. The `v0.1.7` annotated tag's source tree is
`5d483e89c7264cb8c3ddffbafa6f9b131c3fce16`, matching the source baseline at
`f94d7fa`; the release-candidate commit itself is intentionally not an ancestor
of development. The latest committed checkpoint is v0.1.8-dev.2. Application
version remains 0.1.7.

## Owner-accepted — v0.1.8-dev.2 accessory compatibility (2026-11-30)

Working-tree implementation adds an accessory-to-firearm compatibility
association, owner-validated create/edit selection, collapsed compatibility
sections on owner and permitted shared detail pages, and firearm summaries
showing distinct records and total item quantity. Compatibility remains separate
from installed/stored placement and `included with` provenance and does not
affect transfers. Compatibility links remain with the owner's records and are
not copied to the recipient on transfer; compatibility is not inferred from
included/installed relationships. Migration `b784130f7a7f` follows
`f62a19d30c84` and is applied in the development database. Eight focused
compatibility tests and fourteen existing transfer tests pass in disposable
network-isolated containers using synthetic SQLite data. The synthetic A/B
transfer scenario included one additional 5.56 magazine acquired by B, since
the request had B return four after receiving three. The development stack was
rebuilt and healthy; `/health` reported healthy with the database connected.
The owner confirmed browser acceptance on 2026-11-30. Python AST parsing,
template parsing, JavaScript syntax checking, and `git diff --check` pass.

## Owner-accepted — v0.1.8-dev.1 Admin mobile layout cleanup (2026-11-30)

The v0.1.8 development branch starts from committed v0.1.7 source tree
`5d483e89c7264cb8c3ddffbafa6f9b131c3fce16`, matching the source tree of the
published v0.1.7 release candidate. This checkpoint changes only the mobile
presentation of table-heavy Admin pages. User identity fields are presented in
a per-user disclosure on mobile; no inventory data or summaries are added.
Manufacturers, Calibers, Announcements, and alias/history tables use labeled
stacked cards. Desktop keeps the existing table layouts. Backup & Recovery and
Email are excluded. The owner accepted the portrait mobile layout after browser
review. Four focused template/CSS regression tests pass. Three mocked Cloudflare
purge tests also pass, along with `bash -n rebuild.sh`, Python compilation, and
`git diff --check`. No migration was added. The authorized development
rebuild completed; startup reported migrations complete, PostgreSQL healthy,
and `/health` returned healthy with database connected on v0.1.7. The existing
Compose named volume was retained (`down` did not use `-v`). After a mobile
browser report showed the new HTML with the old wide-table styling, inspection
confirmed the stylesheet URL still used the unchanged `themes3` cache token.
All static asset URLs now use the application version only, with one-off
suffixes removed. The host-only dev rebuild script can purge just the configured
host's `/static/` prefix using a separate ignored TOML file; the API token is not
in `.env` or passed into the app container. A mock-backed test confirms the
purge scope and credential validation. No Cloudflare API credentials are
configured in this dev checkout, so the actual purge path is not live-tested and
the rebuild script will skip it until `.dev-cache-purge.toml` is configured.
This optional host configuration remains pending; the accepted UI checkpoint is
complete.

## v0.1.7 release-readiness regression verification (2026-11-30)

Follow-up verification after the Dev.4 browser acceptance corrected three stale
JavaScript test fixtures/assertions and removed a timezone assumption from the
scheduled-release status test. No application behavior or schema changed. The
ammunition activity prefill fixture now includes the price controls required by
the real activity form, and asserts that those controls remain in the template.
Navigation and sharing tests now follow the current mobile menu order and shared
Settings navigation partial.

All 53 JavaScript behavior tests pass. Application-focused Python modules ran
181 tests: 179 passed and the two PostgreSQL locking tests were skipped in the
network-isolated run. Both locking tests then passed against a disposable
PostgreSQL 17 container on a temporary internal-only Docker network. The 38
release-workflow tests and 12 installer tests pass. The release timer-status test
also passes separately under both UTC and America/Chicago. The test containers
were removed; no application database, migration, release state, or deployment
was touched. These results supersede the earlier Dev.4 note that full test
discovery was unavailable because the host lacked Python dependencies.

## Owner-accepted — v0.1.7-dev.4 Help Guide and Tour (2026-11-29)

An authenticated `/help` page now provides a self-paced overview of Dashboard,
Firearms, Ammunition, Shooting Log, Accessories, Inventory Sharing, Transfers,
and Settings. Admin-only installation guidance is rendered only for Armory
Admins. The guide is linked from the signed-in user menu, mobile navigation,
and footer. Its screenshots were captured from a separate disposable Compose
project with a temporary PostgreSQL database and synthetic Al Capone demo
records; the development and production databases were not used. The same
Dashboard image is included in README as an illustrative screenshot.

No schema change was needed. The Help Guide and optional read-only five-step
tour use normal authenticated routes and the current signed-in session.
Inventory pages keep normal accepted-sharing projections; shared sections stay
collapsed unless the user opens them. The tour does not visit shared detail,
sharing, or admin pages or expose admin-only navigation/status details. Tour
pages omit notification data loading; the tour makes no inventory or
notification API calls and stores no per-user tour state. The owner accepted the
guide and tour after desktop and mobile browser review. Five focused tests pass,
as do Python AST parsing, JavaScript syntax checking, template parsing for all
52 pages, and `git diff --check`. Full test discovery was attempted, but the host
Python lacks the application's FastAPI, SQLAlchemy, and Alembic dependencies;
22 test modules could not import. The development stack was rebuilt; startup
migrations completed at the existing head and `/health` reported healthy.

## Owner-accepted — v0.1.7-dev.3 inventory transfers (2026-11-29)

Owner direction on 2026-11-28 adds two source changes to Dev.3: the Dashboard
firearm total counts only records with `owned` status, and a firearm transferred
back along its recorded transfer lineage reactivates the prior owner's original
firearm UUID rather than creating a duplicate. The return updates current
acquisition date/price and firearm details, preserves the original record and
Shooting Log history, maintains the maximum known lifetime round total without
double-counting, and adds a `transferred_back_in` audit event. Firearm details
show accepted transfer-in and transfer-out events with counterpart, date, and
sale/gift value. No schema change is required because transfer items already
link source and recipient firearm UUIDs. The owner marked Dev.3 complete after
the development rebuild and acceptance on 2026-11-29. Static Python AST parsing,
Jinja parsing, and `git diff --check` pass.

The development source now implements sender-created transfer requests for
existing accounts, item snapshots and per-item USD prices, recipient
accept/decline, sender cancellation, and atomic source/destination updates.
Firearms transfer as new owner-scoped records with lifetime rounds carried as a
baseline, except a return to a prior owner reactivates the linked original
record; historical Shooting Log rows remain with the account where recorded. Ammo uses the
existing Sold/Given and Acquired ledger entries. Accessory quantities can be
split, with untransferred units retained; linked accessories are detached from
a firearm that moves unless also included in the accepted bundle. Existing notes
are opt-in, transfer messages are included, participant actions are
CSRF-protected, and existing recipients receive in-app notifications even
without SMTP. The workflow does not provision or invite new accounts.

Migration `f62a19d30c84` follows `7d21b4a6c903`, adds transfer/audit tables,
accessory purchase cost/status, ammunition transaction cost, and inherited
firearm rounds. After the owner-authorized development rebuild on 2026-11-27,
startup applied the migration successfully; `alembic current` reports
`f62a19d30c84 (head)`. The app container is running, PostgreSQL reports healthy,
and `/health` reports the application and database healthy on v0.1.7. Startup
logs contain the successful migration and Uvicorn startup; the only warning is
an existing Authlib httpx deprecation warning. The rebuild preserved the named
PostgreSQL volume and `./data/backups` bind mount; no volume removal was run.

The focused regression set passed 73 tests across transfers, accessory
inclusion, ammunition suggestions, shotgun ammunition, range accounting,
read-only sharing, Shooting Log pages, and changelog rendering. Tests ran
against synthetic SQLite fixtures in a disposable network-isolated container
with a read-only source mount; no application database was contacted. A
separate asserted scenario covered the month-later return with a 50-round
Shooting Log session, $200 sale,
two returned magazines, original firearm UUID reactivation, round carry-forward,
and retained owner-specific histories. PostgreSQL concurrency/locking races
were not exercised. Dev.3 is owner-accepted and complete.

## Owner-accepted — v0.1.7-dev.2 included accessories (2026-11-27)

Firearm create/edit forms can add separate accessory records with name, quantity,
manufacturer, model, and serial number, and associate them with the firearm as
acquisition provenance. Accessories have a new nullable
`included_with_firearm_id` reference independent of the current installed
`firearm_id` and `storage_location`; standalone accessory forms also expose the
distinction. The Accessories view labels current placement as Current Status and
displays included-with provenance separately. Current Status identifies included
accessories instead of showing “Not recorded.” Firearm details list included
and installed accessories, and accessory detail pages link back to their
associated firearm. Shared accessory detail links use the shared firearm route,
preserving the read-only sharing boundary. Service validation checks that both
referenced firearms belong to the accessory owner. Firearm creation/update and
its included accessories are committed atomically.

Migration `7d21b4a6c903` follows applied development head `9a8f30d1c2e7` in the
source chain and is applied in the development database (head
`7d21b4a6c903`). Final focused regression verification passed 47 tests across
accessory inclusion, inventory sharing, Shooting Log pages, range services and
public-page rendering. The owner confirmed successful accessory creation and browser acceptance. A
follow-up correction makes signed-in About/Privacy and Changelog pages resolve
the user's current background from the database, avoiding stale session theme
data. The owner confirmed those pages follow the selected theme when signed in
and use Standard when signed out. Dev.2 is complete by owner acceptance.

## Owner-accepted — v0.1.7-dev.1 user-selectable backgrounds (2026-11-27)

The development branch adds a per-user Settings picker for Standard,
Powder-stained, and Freedom backgrounds, plus a one-time modal on the dashboard
for accounts without a confirmed choice. The selection is saved through a
CSRF-protected endpoint. Settings now has Background, Notifications, and
Inventory Sharing navigation. Authenticated About and Changelog pages follow
the saved choice; signed-out pages use Standard. Prompt state is per account
and shared across devices. Powder-stained uses canvas artwork with soot,
punctures, and scorch marks, and its darker tone appears on Dashboard summary
and Settings cards.

Revision `c8149f20a67b` adds constrained `users.background_theme`;
`9a8f30d1c2e7` adds `users.background_theme_selected` and preserves existing
non-Standard choices as confirmed. Both are applied; the development database
reports head `9a8f30d1c2e7` and the app is healthy on v0.1.7. Python AST parsing,
Jinja syntax parsing, changelog JSON parsing, JavaScript syntax checking, and
`git diff --check` pass. The owner confirmed the Powder-stained background in
the browser after the CSS background-order fix and development rebuild on
2026-11-27. The desktop-only Freedom navigation contrast adjustment is included
in the development build. The owner confirmed that longer pages shift the
Freedom flag crop with page layout and likes the resulting effect. Signed-in
public pages follow the selected background, while signed-out pages remain
Standard. Automated tests cover public route layout and selected-theme context,
but do not render the background artwork. This background-picker checkpoint is
complete by owner acceptance; remaining v0.1.7 work is listed in the roadmap.

The owner confirmed the remaining v0.1.7 order: Dev.2 included accessory entry
with firearm add/edit, Dev.3 firearm transfer, and Dev.4 a help guide and optional
tour. Dev.2 should keep “included with” acquisition provenance distinct from an
accessory's current status or location; the detailed scope is in the roadmap.

## Verified — v0.1.6-dev.3 shotgun ammunition (2026-11-05)

Shotgun ammunition is implemented in the development working tree. Ammunition
products now distinguish Rifle/Pistol from Shotgun. Shotgun products use the
shared Caliber reference selector, labeled “Caliber / Gauge” in shotgun mode,
and record optional shell length, shot size, and shot type. Rifle/Pistol grain
weight and projectile fields remain separate and the database constraints
reject mixed category-specific data. Acquisition, duplicate-lot suggestions,
merge compatibility, read-only shared views, details, and Shooting Log displays
include the category-specific specifications without changing inventory
accounting. Shared manufacturer search prioritizes canonical-name and alias
prefixes and partial-name matches, so input such as “Wi” can surface Winchester
without requiring most of the name to be entered.

Revision `b61a4e70c2d9` follows `12ef7a4b9c31` and was applied to the development
database during the authorized rebuild. The rebuilt app reports healthy with
PostgreSQL connected on version 0.1.6. Its startup log confirms the migration
completed. Thirty-six focused shotgun, migration, manufacturer, suggestion, and
merge tests pass in a network-isolated container with source mounted read-only.
Python AST parsing (11 files), JavaScript syntax checks, Jinja parsing (46
templates), and `git diff --check` pass. The browser-oriented Node suite was not
run because `jsdom` is not installed in the host environment. The owner
confirmed browser acceptance of shotgun creation, caliber-based Shooting Log
selection, and short-prefix manufacturer search on 2026-11-05. Feature commit
`bd49ad24b2f4d11adf8674dbebe461d72b977c42` completes the v0.1.6-dev.3
checkpoint.

## Verified — v0.1.6-dev.2 read-only sharing and related fixes (2026-11-04)

Shared records now appear below the recipient's own records in separately
collapsed owner groups on Firearms, Ammunition, Accessories, and Shooting Log.
Each page and detail request checks the accepted section grant; all shared detail
routes use owner-scoped queries. Read-only projections omit firearm and accessory
serials, firearm purchase prices, owner notes, locations, and transaction history.
Recorded firearm rounds require Shooting Log access, accessory reads require
Firearms access, and Shooting Log reads require both Firearms and Ammunition
access. Shooting Log data with cross-owner firearm/ammunition references is
excluded. Shared inventory is read-only even when an existing grant is marked
RW. No schema change is needed.

The same verified working tree includes three related improvements: encrypted
backup filenames now include the UUID, UTC creation timestamp and app version;
ammunition manufacturer creation includes an editable spelling confirmation;
and update-notification emails preserve their absolute GitHub release-notes URL.
Existing UUID-only backup archives remain available under their current names.
The local SQLite backup catalogue adds a nullable filename column compatibly.

All 51 tests across `test_operations.py`, `test_inventory_sharing.py`, and
`test_shooting_pages.py` pass in a disposable, network-isolated container using
synthetic fixtures and a read-only source mount. This includes backup filename
and email-link regression tests. Python AST parsing, changelog JSON parsing,
JavaScript syntax checks and `git diff --check` pass. The owner confirmed browser
acceptance of shared views, the ammunition spelling confirmation, and a newly
named backup after the development rebuild. The v0.1.6-dev.2 checkpoint is
complete. No PostgreSQL schema migration or production operation was performed.

## Completed by owner acceptance — v0.1.6-dev.1 sharing invitation foundation (2026-10-27)

The development branch `develop/v0.1.6` now has owner-managed, directional
sharing invitations by email and separate None/RO/RW grants for Firearms,
Ammunition, Accessories, and Shooting Log. Recipients must authenticate using
the invited email and explicitly accept. A pending invite can wait for a person
who has not signed into the installation; its local recipient UUID is bound only
when exactly one Armory User has the matching email. Invitation notices use the
existing email outbox and include no inventory records. Owners can change or
revoke pending/accepted grants; recipient responses and grant changes are
actor-audited. Administrators receive no sharing bypass.

Existing recipients receive an in-app invitation when SMTP is disabled; email
is an additional channel when available. Email remains necessary to notify an
address without a local account. A regression test covers the fallback.

Permission dependencies are recorded and enforced by the sharing service:
Accessories requires at least read access to Firearms; Shooting Log requires at
least read access to both Firearms and Ammunition; read-write Shooting Log
requires read-write access to both. The sharing form disables options that do
not meet those dependencies. Automated tests cover invalid requests and
effective access for legacy inconsistent grants.

An update-available email previously concatenated the installation URL with an
already absolute GitHub release-notes URL. Email generation now preserves
validated absolute HTTP(S) actions, with a regression test for release links.

Backup archives use filenames containing the UUID, UTC creation timestamp, and
application version. The SQLite backup catalogue gains a compatible `filename`
column at startup; existing rows without it continue resolving to their legacy
UUID-only filenames. Creation, imports, recovery, downloads, and deletion use
the catalogue filename. Automated operations tests pass, and the owner confirmed
a newly created backup downloads with the descriptive name.

Ammunition's “Add as a manufacturer” action now opens an editable spelling
review before creating the shared manufacturer, matching the firearm flow.
After confirmation, the new manufacturer is selected on the ammunition form.
The owner confirmed browser acceptance on 2026-11-04. The JavaScript test runner
could not start because `jsdom` is unavailable in the host environment; source
and test syntax checks pass.

The dev.1 grant-management foundation now powers dev.2 read-only views. Owner
inventory mutations and the existing same-owner Shooting Log accounting remain
unchanged. Mixed-owner borrowed-ammunition history is still future work. Migration
`12ef7a4b9c31` follows `480378f66895` and was applied to the development
database during the authorized 2026-10-27 rebuild. Forty-seven
focused Python service/migration tests pass; the three sharing JavaScript
interaction tests pass, as do the notification, admin-status and reference-rename
JavaScript suites. Python AST parsing, all 42 Jinja templates, sharing-router
import, JavaScript syntax and `git diff --check` pass. The full JavaScript suite
was also attempted; 7 of 52 tests fail because several pre-existing tests spawn
`python3` from Node and that child process is blocked (`EPERM`), while the
announcement renderer invoked system Python without Pydantic. The new sharing
tests are unaffected. Manual browser acceptance of the email/in-app invitation
flow succeeded. Current permission-dependency tests pass. No production system
or release candidate was operated.

## Verified — canonical manufacturer/caliber renames (v0.1.5-dev.9, 2026-10-26)

Armory Admin can rename a canonical manufacturer or caliber without changing its
UUID. The former primary name is added as an alias atomically; an alias on the
same record can be promoted to primary. Conflicts against canonical names and
aliases are rejected under catalog advisory locks. Alias lifecycle events and
canonical-name changes have separate actor-attributed histories. The pages
include explicit confirmation and retain audit history. Revision
`480378f66895` follows `e8a1f3c0d64b` and was applied to the development database
during the 2026-10-26 rebuild. The app reported healthy with its database
connected. Focused service, route, audit, migration, and UI tests passed: 70
Python tests and 4 JavaScript tests. The owner confirmed portrait-mode mobile
layout and manufacturer/caliber alias and rename browser acceptance on
2026-10-26. Production was not changed.

The admin reference lists and audit tables use horizontal scrolling on narrow
screens as an interim readability improvement. A broader admin mobile layout
redesign remains a future roadmap item.

## Verified — caliber alias administration (v0.1.5-dev.8, 2026-10-23)

Caliber aliases already existed in the initial schema and exact lookup was used
when rejecting duplicate caliber creation, but administrators had no management
workflow and aliases were absent from firearm/ammunition selectors. This work
adds admin-only add/remove controls with actor-attributed history, normalized
conflict checks, and alternate selector labels that submit the canonical caliber
ID. No existing firearm, product or inventory reference is changed. Revision
`e8a1f3c0d64b` follows `d2c87ab9415e` and is applied in the development database,
which was the current head before dev.9. The development app health endpoint
reports healthy with the database connected on version 0.1.5. The focused caliber/admin,
manufacturer alias, ammunition suggestion/merge and range suites passed all 49
tests in an isolated, network-disabled container with source mounted read-only
and synthetic test-only settings. Python AST, Jinja parsing, JavaScript syntax and
`git diff --check` pass. The broader application Python run passed 124 tests; its
remaining installer test could not run because the test image does not include
Git, which that test invokes to inspect ignore rules. Git-dependent release tests
and opt-in PostgreSQL concurrency tests were excluded from that run. The owner
confirmed dev.8 browser acceptance on 2026-10-23.

Dev.8 was alias-only; canonical renames are complete in dev.9.

## v0.1.5-dev.7 — backup schema tracking and timezone selection (2026-10-21)

The backup service now reads all Alembic heads from the application migration
tree for live-schema checks and archive manifests, removing the fixed
`a47c91e2d563` revision constant. The Backup & Recovery schedule now defaults to
North American zones plus UTC and has an all-timezones option. The default list
contains 106 choices and the full list adds 493 other zones. The retention field
is constrained to a compact width. Local hour/minute remain tied to the selected
zone, while the next calculated execution remains UTC. A schedule in a spring
gap advances to the first valid local minute; a repeated fall-back time runs at
its first occurrence only.

Regression tests cover current and multiple migration heads, selector choices/page
context, and both DST transitions. All 33 focused operations tests passed in an
isolated, network-disabled test container with the repository mounted read-only.
Python AST, changelog JSON, Jinja parsing, direct DST transition checks and
`git diff --check` also passed. The existing development rebuild completed; the
app is healthy on v0.1.5, startup migrations completed, the live schema check
passed against head `d2c87ab9415e`, and PostgreSQL is healthy after the regional
selector refinement rebuild as well. Only the existing
non-fatal Authlib/httpx deprecation warning appeared. No schema migration was
added. The owner confirmed browser acceptance and successful backup operation
on 2026-10-21. This completes the verified dev.7 checkpoint.

## v0.1.5-dev.6 — administrator-managed manufacturer aliases (2026-10-20)

Implemented in the development working tree. Admins can add and remove search
aliases for an existing shared manufacturer; each alias is displayed as static
text and changes use remove-and-readd. Exact searches through the
firearm, accessory, and ammunition manufacturer lookup return the canonical
record. Alias collisions with canonical names or other aliases are rejected;
canonical names and existing inventory manufacturer IDs are not changed. Every
mutation is server-authorized, CSRF-protected, and recorded with the acting
administrator and previous/current alias values. The manufacturer page now
explains that Status is descriptive (`active`, `defunct`, or default `unknown`)
and does not affect selection; Selectable controls whether the record appears in
entry forms.

The migration `d2c87ab9415e` adds normalized alias uniqueness and the alias
administrative audit table after `6ec8a2f145bd`; it is applied in development.
Before implementation, read-only review found six manufacturer records, no
aliases, and no
normalized duplicate canonical names. The development rebuild applied the
migration successfully. Six focused SQLite/ASGI tests pass, covering canonical
resolution, duplicate rejection, unchanged inventory references, audited alias
lifecycle, admin authorization, CSRF, and conflict responses. The normal
firearm/accessory/ammunition lookup routes use the shared alias resolver. After
rebuild, PostgreSQL reported healthy and `/health` returned healthy, database
connected, version `0.1.5`; startup logs showed no errors (one existing non-fatal
Authlib/httpx deprecation warning). The owner confirmed browser acceptance on
2026-10-20. The full Python suite ran 154 tests: 116 passed, two PostgreSQL concurrency tests skipped
as designed, and 36 unrelated release/setup harness tests errored or failed in
the read-only test container because those harnesses require a writable repo or
Docker CLI inside the test container. The focused alias and changelog suites
passed all eight tests. Thirty-six existing JavaScript regression tests passed;
the seven announcement-form tests in a separate full-suite attempt could not
run correctly because the host Python used by their renderer lacks Pydantic.
The alias JavaScript passes `node --check`.

As a related dev.6 refinement, new ammunition acquisitions now select from the
shared manufacturer catalog used by firearm entry. Alias searches select the
canonical manufacturer ID/name; creating an unknown manufacturer requires an
explicit action. The acquisition API requires a selectable manufacturer ID and
no longer creates manufacturers from arbitrary typed text. New ammunition
brand rows use the canonical manufacturer name. No migration is needed. Focused
route and browser-form tests were updated. The route suite passed in an isolated
container; the jsdom browser-form suite could not run because the test-only jsdom
package is unavailable. The owner confirmed browser acceptance for the alias
page and ammunition manufacturer selector on 2026-10-20.

## v0.1.5-dev.4 — installation experience and documentation (2026-10-20)

The installer and documentation work takes dev.4 because dev.1–dev.3
were the completed, committed checkpoints and ammunition notifications were
still awaiting browser acceptance when the checkpoint was assigned. The owner
subsequently confirmed in-app and email notification acceptance for low-inventory
and depletion alerts, completing dev.5. Later uncompleted lot merging and alias
work were initially assigned dev.6–dev.8. On 2026-10-20, the owner reviewed
the proposed merge enhancement and decided it was unnecessary: zero-round lots
should retain their existing records and history, and may be merged only after
the user adds ammunition. The merge-enhancement proposal was removed from the
pending sequence. Manufacturer alias management is implemented and browser
acceptance is confirmed for dev.6; caliber alias management remains pending at
dev.7.
Completed checkpoints remain unchanged.

This checkpoint adds a first-run `get-started.sh` that prepares either the
published GHCR configuration or a local source-build override, validates
Docker/Compose access, and never starts containers. Fresh setup generates
PostgreSQL, session, backup, and SMTP-password encryption secrets without
printing them. It preserves existing files and stops when required credentials
are missing from a potentially existing installation. README and the
configuration reference document user-supplied OIDC values, optional SMTP and
operator data, persistent storage, key preservation,
privacy limits, updates, and both setup modes. Automated tests use temporary
directories and mocked Docker; no real installation files or application database
were used for setup-script tests. All 12 installer integration tests passed,
including config preservation, fresh secret validation, config-failure rerun,
copied-template handling, secure temporary-file cleanup, existing-volume/backup
guards, missing-tool diagnostics, and both Compose modes.
Both Compose files passed the real Docker Compose v2 `config -q` parser in a
temporary directory; no services were started. Bash syntax and Python AST checks
passed. ShellCheck is not installed on the development host. No application
modules, models, migrations, or inventory functionality were changed for this
checkpoint.

## v0.1.5-dev.2 — duplicate ammunition lot suggestions (2026-10-19)

Implemented in the development working tree. When an acquisition omits a
manufacturer lot number, the server resolves a shared manufacturer name or alias
and looks for the signed-in owner's unmerged lots matching manufacturer,
caliber, grain weight and projectile type exactly. Matching lots without a
manufacturer lot number are suggested, including depleted lots. Product name and
SKU do not affect matching. The query is read-only and owner-scoped.

The user can cancel with the form values intact, explicitly create a separate
lot, or open the selected lot's existing activity form. That handoff pre-fills an
Acquired activity and requested quantity in short-lived session storage; the
activity page consumes the value once, and the lot ID is still checked by the
owner-scoped route. The user reviews and submits the normal activity form before
inventory or ledger history changes. No schema change or migration is required.

Focused synthetic SQLite and jsdom tests were added for exact criteria, owner
isolation, aliases, lot-number and merged-lot exclusions, depleted candidates,
read-only suggestions, create-new behavior, safe text rendering, cancellation,
prefill handoff and the existing activity endpoint. The four jsdom tests passed.
Four synthetic SQLite service tests and five ASGI route tests also passed in
temporary no-network containers with the repository mounted read-only. Python
AST parsing, changelog JSON parsing, JavaScript syntax checks, template rendering
and `git diff --check` passed. The owner confirmed successful manual browser
acceptance on 2026-10-19: an exact manufacturer/caliber/grain/projectile match
prompted for an existing lot, while a one-grain difference did not prompt. This
verifies the `v0.1.5-dev.2` checkpoint.

Development rebuild completed on 2026-10-19 with the existing `rebuild.sh`.
PostgreSQL 17 reported healthy, the application and tunnel containers were
running, and the local `/health` response reported `healthy`, database connected,
version `0.1.5`. The entrypoint reported that database migrations completed; this
feature adds no migration. Application startup completed without errors; the log
contained a non-fatal Authlib/httpx deprecation warning. Owner browser acceptance
is complete for dev.2.

## v0.1.5-dev.3 — manufacturer-grouped ammunition lots (2026-10-19)

Caliber inventory pages now group active lots under their global manufacturer
name, with lots ordered by grain, projectile, lot number and stable ID. Zero-round
lots are separated into a collapsed `Depleted Lots` section; they remain
accessible and can become active again automatically when inventory is acquired.
The page continues to calculate balances from the transaction ledger, includes
active and depleted lots in its total, and preserves each lot's detail link.
No model, schema or migration change is involved.

The public changelog now labels a dated unreleased entry as `Scheduled`, including
v0.1.4 with its planned October 22, 2026 date; it does not claim publication.

Focused ASGI tests cover manufacturer ordering, active/depleted grouping, collapsed
state, lot links, unchanged balances and transactions on page view, and
reclassification after a new acquisition. The route suite passed **6 tests** and
the changelog suite passed **2 tests** in temporary no-network containers. All
**22 relevant JavaScript tests** passed using the existing temporary jsdom
installation. Python AST parsing, changelog JSON parsing and `git diff --check`
passed. The development rebuild completed on 2026-10-19. PostgreSQL 17 is
healthy; the app and tunnel containers are running; `/health` reports healthy,
database connected and version `0.1.5`. Startup logs show migrations completed
and the application started, with only the existing non-fatal Authlib/httpx
deprecation warning. The PostgreSQL named volume and `./data/backups` bind mount
remain attached. The owner confirmed successful browser acceptance on 2026-10-19.
This verifies the `v0.1.5-dev.3` checkpoint. No migration was added for this
feature.

## v0.1.5 development — scheduled release status

Added a read-only `./schedule-release.sh --status` report to the release engine.
It displays each saved scheduled release's version, local and UTC schedule,
candidate SHA, current stage, and local systemd timer health. It labels pending
jobs `On-Target` only when their timer unit matches the approved time and systemd
reports the timer active and enabled; overdue or unhealthy timers are `Delayed`.
The command does not contact GitHub, use Docker, change release state, or modify
systemd units. GitHub publication and container verification remain separate
release milestones.

Verification: all 38 release workflow unit tests passed; `git diff --check`
passed. Running `./schedule-release.sh --status` reported v0.1.4 as Scheduled /
On-Target with the expected October 22, 2026 01:00 CDT timer trigger. The command
did not modify the scheduled v0.1.4 candidate, state or installed timer.

## Current release and development state — 2026-10-17

The published v0.1.3 commit is `614d4694bc4a2dec02630c5d50d02fd4d77ea877`,
dated 2026-10-15. The v0.1.4 release-preparation source is committed on local
`main` at `72bedd4001dfd65583560fe681a4c8ede22897d7`. Its scheduled candidate is
`0f2d189e1e7d044d831593b335d7ebd1e923edde`, parented by that source commit; both
have tree `eadc271db7e65889d170a5713edd3ea29803ffd3`. The candidate remains
unpublished and its planned release date remains 2026-10-22. Candidate state and
host timer were not inspected or changed during v0.1.5 initialization.

v0.1.5 development begins on `develop/v0.1.5`, based on local `main` at
`002b51b831e41363fc9fd2dc0f0cc2435bbe91c2`. This is the v0.1.5 baseline, not a
numbered feature checkpoint. `app/core/config.py` reports `0.1.5`; the changelog
has a new undated Unreleased v0.1.5 section, while the v0.1.4 entry and its
planned date are retained. At initialization, local `main` was three commits
ahead of `origin/main`, with no remote-ahead commits or history divergence. The
two existing untracked instruction files are preserved and remain untracked.

Historical status entries below retain the state recorded on their original
dates and are superseded by this section.

## Baseline and evidence

Reviewed 2026-10-12 at commit `1fc2edd` (README logo update), following `7c260aa`
(`Release Armory Ledger v0.1.2`). Local tag `v0.1.2` points to `7c260aa` and
`app/core/config.py` reports `0.1.2`. Git history is evidence of source release
intent, not proof that a particular image or live deployment is running it.

Evidence reviewed: [README](../README.md), [SECURITY](../SECURITY.md),
[schema plan](v0.1.2-schema-plan.md), models, services, routers, Jinja/JavaScript,
migration files, Docker configuration, release workflow, local helper scripts,
and [range filtering instructions](../instructions/range-ammo-filter.md).
The requested SAO reference directory was inaccessible; no SAO technical details
were imported. No existing root/nested AGENTS.md was found in this checkout.

This review used static source inspection and local Git history. No application,
container, migration, or database commands were run. The owner previously
reported successful initial v0.1.2 development browser testing; this is reported
manual evidence, not an independently reproduced regression suite.

## Implemented in source

“Implemented” below means code exists for the behavior, not that every edge case
has passed automated or runtime testing.

| Area | Verified functionality | Evidence |
| --- | --- | --- |
| Authentication | OIDC login, local identity synchronization, required Armory User group, signed session, local logout | `app/api/auth.py`, `app/core/dependencies.py` |
| Authorization | Server-side admin prefix guard and dependency; login-time admin group evaluation | `app/core/admin_access.py`, `app/api/admin.py` |
| User isolation | Owner-scoped inventory queries and related-record validation, no admin inventory bypass | Inventory routers and services |
| Firearms | Create/list/detail/edit, statuses and date precision, optional serial, nullable Decimal/USD purchase price, update audit | `app/api/firearms.py`, model, templates and form JS |
| Ammunition | Product reuse, owned lots, caliber summaries, acquisition, metadata edits, inventory activity and computed balances | Ammunition and inventory services/router |
| Accessories | Quantity, manufacturer, purchase fields, firearm/storage placement, audited edits | Accessory model/service/router |
| Range sessions | Multiple firearms and ammo rows, inventory or other sources, balance deductions, transactional edits/corrections, history pages | Range service/router/templates/JS |
| References | Shared manufacturers/calibers, canonical/alias resolution, manufacturer suggestions and authenticated creation | Reference services and routes |
| Admin pages | Account-only user projection, read-only canonical manufacturer/caliber fields, admin-only manufacturer/caliber alias management, consistent navigation | `app/api/admin.py`, admin templates |
| Announcements | Create/edit/enable/schedule, UTC validation, escaped text, request-time authenticated display, CSRF for writes | Announcement model/schema/service and shared context |
| About / Privacy | Software/operator separation, optional instance contacts, footer link | About route/template, Settings |
| Deployment source | Docker image, PostgreSQL Compose, startup migrations, release-triggered GHCR publishing | Dockerfile, entrypoint, Compose example, GitHub workflow |
| Migrations | Fifteen source revisions, ending at `d2c87ab9415e`; development database reports this revision as head | `migrations/versions/`, dev rebuild |

## Partial implementation and known limitations

- **Audit coverage is selective.** Updates and inventory activity are recorded;
  firearm/accessory creation and initial acquisition do not create generic audit
  events. Initial acquisition does create a ledger transaction. Range audit JSON
  is not a complete child-row snapshot. There is no audit UI or immutable-log
  enforcement. Announcement creator/updater metadata is not full change history.
- **Caliber aliases and organization relationships are modeled, but lack
  administration workflows.** Manufacturer alias management is implemented
  with admin-only routes and actor-attributed history; the caliber workflow
  remains planned for dev.8. Neither feature grants canonical rename or merge
  capability.
- **Inventory concurrency:** balance validation and transaction insertion have no
  explicit locking, so competing requests may overspend a balance. This is a
  source-identified risk; no concurrency reproduction was run.
- **Range correction linkage:** compensating transactions and audit references
  preserve corrections, but `inventory_transaction_id` is not consistently
  repointed when an existing usage changes source/lot. Consumers must not assume
  it identifies the complete/current expenditure history. Reconciliation design
  and tests remain needed.
- **Quarantine/release:** enum values exist, but no usable quarantine workflow or
  available-versus-physical balance model exists.
- **Scalability:** inventory summaries issue per-lot balance queries; several
  views are unpaginated. Synchronous database operations appear in async handlers.
- **Security lifecycle:** admin group changes take effect on a subsequent login;
  no live group checks. Ownership is application-enforced, not database RLS.
  CSRF protection added for announcements is not universal across mutation routes.
- **Response conventions:** some business errors return success HTTP status with
  a failure JSON envelope. The declared `PUBLIC_PATHS` set is unused; default
  FastAPI docs remain enabled.
- **Deployment repeatability:** Python requirements are unpinned; no dependency
  lockfile or automated test job is present.
- **Deferred functionality:** no purge, reference merges/renames, lot merge,
  backup/restore UI, maintenance model, or document-upload workflow. The storage
  directory is a placeholder. No announcement polling or dismissal tracking.

## Outstanding source-identified defects

| Finding | Evidence and impact |
| --- | --- |
| Settings scope is currently limited | `/settings` now manages each signed-in user's successful-backup notification preferences; broader account and application settings remain unimplemented. |
| Stale model export | `app/models/__init__.py` lists `ManufactureDateConfidence` in `__all__` although the replacement type is `DatePrecision`; wildcard exports can fail. |
| Model/migration constraint mismatch | Migration `ba5b6e5573c8` adds `ck_accessories_quantity_positive`; the Accessory ORM metadata does not declare that check. |

## Documentation and repository inconsistencies

Existing documents were preserved during this documentation task. Interpret
their historical claims using the current code/migration baseline above.

1. README “Pending schema work” and `docs/v0.1.2-schema-plan.md` state that the
   firearm/announcement migration files do not exist and IDs are unassigned.
   Both files now exist: `f57a288ed6ed` then `4d9a9a64bd4f`. Neither this review
   nor Git history alone proves a database has applied them.
2. README still describes development migrations as pending review even though
   Git contains a v0.1.2 release commit/tag. Release documentation needs a later
   status refresh without erasing the historical schema plan.
3. README's migration-generation Compose example uses the normal image
   entrypoint, which runs `alembic upgrade head` first. It is not a read-only
   schema-inspection command and must not be executed casually.
4. `instructions/range-ammo-filter.md` asked for an existing testing framework;
   none existed at the baseline. The working-tree update below adds focused tests.
5. The login page mentions maintenance/documents, but corresponding workflows
   are not implemented.
6. Root-level tracked files named `f57a288ed6ed` and `4d9a9a64bd4f` are empty;
   actual Alembic revisions are Python files under `migrations/versions/`.
   Purpose/cleanup of those empty files requires confirmation; they were left intact.
7. Current ignored `release.sh` now targets a development URL; `rebuild.sh` now
   changes into the development directory. Earlier review findings describing
   production targets are stale. Compose/Git commands in `release.sh` still rely
   on the invocation environment, and the script stages/publishes changes.

## Testing coverage and confidence

At the original baseline, no tracked test files, pytest configuration, test dependency manifest, lint
configuration, frontend test runner, or CI test job were found. The GitHub workflow
builds/publishes an image when a release is published; it is not a regression suite.
The ignored local release script performs HTTP health/login/redirect checks, but
also builds/starts containers and stages/commits/pushes/releases. Do not use it as
an isolated verification command.

Prior development work reported syntax checks and the owner reported initial
browser success. Those do not establish database, security, concurrent-inventory,
or migration-downgrade coverage. No runtime tests were executed for this baseline.

### Range filter working-tree update — 2026-10-12

Implemented exact caliber-ID filtering in the shared new/edit form and service
validation on both create/update. Missing caliber or stock never exposes all
inventory. Other / Borrowed and owner isolation remain intact. Unchanged historical
entries are preserved; new/changed entries must match. No migration is required.

Verification: ten unittest service tests passed using isolated SQLite memory data,
and six Node/jsdom DOM tests passed using the actual rendered form and script.
Coverage includes the nine requested scenarios plus historical mismatches,
exhausted historical lots, ownership rejection, aggregate quantity limits,
corrections and rollback. See [tests/README.md](../tests/README.md).
Live browser, HTTP authorization, PostgreSQL-specific and concurrent-request
testing were not run. No application database, migration, container, or deployment
was touched. The historical-edit policy remains an implementation assumption for
owner review; see DECISIONS.

## Pending work

1. Review and browser-test the implemented range-ammunition filter in development,
   including historical-edit behavior. Source changes are not a deployment.
2. Establish regression coverage and review the defects/risks above.
3. Refresh stale existing release/schema documentation in a separately scoped
   documentation change if desired.
4. Design compatible-lot merging and broader reconciliation improvements before
   making data-model or transaction-history changes.

See [ROADMAP.md](ROADMAP.md) for requested work versus proposals, and
[DECISIONS.md](DECISIONS.md) for questions requiring confirmation.

## Shooting Log working-tree update — 2026-10-12

Implemented activity types (Range Session, Hunting, Training, Defensive Action,
Other), new/edit form selection, list/detail labels, Shooting Log navigation,
Shooting History and Recorded Rounds Fired on firearm details. Existing URLs,
caliber filters, owner checks, inventory deductions and correction workflows are
preserved. The previously noted creation-only range edit heading is fixed as part
of updating the shared form terminology.

Migration `82c1f947ad30` follows `4d9a9a64bd4f`; it adds NOT NULL activity_type,
server default range, and a supported-values check. It has not been applied to an
application database. Tests exercise its upgrade/backfill/check/downgrade on
synthetic SQLite memory data and compile PostgreSQL SQL offline.

Verification now includes service totals/accounting/classification, API schema
validation, actual Jinja page rendering, URL-contract checks and jsdom form tests.
See tests/README.md for commands and limits. No full HTTP/OIDC suite, live browser,
PostgreSQL runtime/concurrency, deployment or application database test was run.
No lot merging or session deletion endpoint is added. Inventory concurrency and
other unrelated pre-existing risks remain. The overall v0.1.3 release is not complete.

## Lot-merging working-tree update — 2026-10-13

Implemented compatible destination selection, review/confirmation with CSRF,
atomic paired transfers and audits, merged-source lifecycle, archive/history,
active-list exclusion, and server-side historical usage protection. Existing
acquisitions, inventory corrections, Shooting Log references and recorded-round
calculations remain intact. The locking changes cover manual activity, lot edits,
Shooting Log create/update and merges, superseding the earlier absence-of-locks
finding for these paths.

Migration `c7d2a960e148` follows `82c1f947ad30`. Source/schema migration tests run
on synthetic SQLite memory tables, with PostgreSQL upgrade SQL compiled offline.
No development or production database migration was applied. Downgrade blocks
populated merge history; reversal remains deferred.

Tests cover compatibility/missing values/batch-number rules, ownership, 200+200
balance conservation, audits, rollback, repeated/stale submissions, historical
corrections, merge chains, source write rejection, actual ASGI routes and Jinja
views with injected identity, and browser DOM confirmation/read-only controls.
Existing range-filter and Shooting Log tests remain in the suite. Live PostgreSQL
concurrency tests are opt-in and remain pending explicit disposable-database
permission; compiled locking SQL and SQLite tests do not prove runtime locking.
OIDC/live browser testing remains pending. See tests/README.md for setup.

No production files, app databases, Docker services, version, commits, tags,
releases or deployments were changed. Overall v0.1.3 is not marked complete.

Final lot-merge verification: 38 Python tests passed, 2 opt-in PostgreSQL concurrency
tests skipped pending authorization, and 10 Node/jsdom tests passed. Python/Jinja/JS
syntax and tracked/new-file whitespace checks passed. No live database was used.

## Development version update — 2026-10-13

At the owner's request, `Settings.app_version` now defaults to `0.1.3`; README's
current version references match. This supersedes the preceding unchanged-version
notes. It does not mark the release complete or establish a deployed version.
Migration application and PostgreSQL concurrency validation remain pending.

## Merge polish verification — 2026-10-13

Implemented compact confirmation, Proceed with Merger/Cancel, validated
server-provided destination redirects, separate navigation error handling,
uncertain-result record links and retry lockout, plus activity-aware expenditure
display and new-transaction descriptions. No migration/accounting redesign.

Investigation: executing the original script/template against the endpoint's
expected HTTP 200 JSON redirected correctly without a warning. Source tracing
showed its broad catch also captured JSON/navigation exceptions, and previous
DOM coverage tested rejection but not success. A navigation exception can therefore
misreport a confirmed commit as uncertain; this defect is now covered and fixed.
The precise exception in the reported browser incident was not available, so its
runtime trigger remains unconfirmed. A console error/response body was requested;
no unsupported claim about that incident's exact cause is made.

Verification: 42 Python tests passed, 2 pre-existing opt-in PostgreSQL concurrency
tests skipped, and 18 JavaScript/DOM tests passed. Coverage includes success,
redirect exceptions, malformed/untrusted responses, timeout/network errors,
explicit 409, no retry, cancellation/focus, all five activity descriptions,
classification-only edits with unchanged inventory/audit notes, multi-row and
multi-firearm usage, and untouched merge/manual/unlinked historical descriptions.
No live browser, deployment, application DB migration or PostgreSQL concurrency
run was performed. The v0.1.3 release is not marked complete.

## v0.1.3 final polish verification — 2026-10-13

Source reviewed at baseline `1fc2edd` plus existing development changes. Implemented
styled merge-history links (including visited/focus states and secondary UUIDs),
removed duplicate history from the title block, and added server-validated IANA
announcement scheduling. Both start/end use UTC previews, gap rejection and explicit
fold choices. Existing UTC/TIMESTAMPTZ storage, request-time visibility, admin/CSRF
authorization, inventory accounting and audit behavior are preserved. No migration
is required for this task, and no existing announcement data was modified.

Added `tzdata` runtime fallback and stateless admin schedule-preview route. Existing
offset-bearing API timestamps remain accepted. Form timezone changes preserve
resolved instants. Exact microseconds survive unchanged edits despite native input
precision limits; stale asynchronous responses cannot overwrite newer conversions,
including timezone changes during initial edit loading. The list remains UTC-labeled;
form timezone preference is not persisted. Previews require JavaScript/network access.

Automated verification: **50 Python tests passed, 2 PostgreSQL concurrency tests
skipped; 24 JavaScript tests passed** (full 23-test run followed by the updated
6-test announcement suite, including the added initial-load race regression).
Python tests include actual schema conversion, synthetic SQLite create/update,
fixed-clock visibility and real admin/CSRF dependency enforcement. DOM tests use
the real form/script and Python converter. Existing inventory, migration-on-synthetic
DB, merge and Shooting Log regressions pass. Python AST, Jinja parsing, JavaScript
syntax and whitespace checks passed, including newly added files.

No live browser, Docker build/start, Alembic command, application DB operation,
production access, commit, push, tag or release was performed. The two existing
v0.1.3 migrations were not changed or applied here. Deployment dependency presence
and actual dev migration head still need operational verification. PostgreSQL
concurrency remains skipped without explicit disposable-database authorization;
SQLite is not proof of PostgreSQL locking or timestamp behavior. The precise cause
of the previously reported merge-success warning remains unconfirmed in a live
browser, although known failure paths have regression coverage.

[V0.1.3-RELEASE-TESTING.md](V0.1.3-RELEASE-TESTING.md) now covers multi-day manual
acceptance, schema checks, ownership, inventory conservation, DST behavior and
production migration/rollback planning. Development source is ready for that testing
once its running build/schema are verified through an authorized workflow.
**v0.1.3 remains pending, not released.**

## Date/time standardization and Changelog — 2026-10-14

Implemented the final [date/time task](../instructions/date-time-standardization-changelog.md)
in the development working tree based on `1fc2edd`. Shared ISO calendar entry now
covers ordinary date inputs and dynamically configured firearm day/month fields;
date/time entry uses separate 24-hour selects. System timestamp display and footer
share a numeric 24-hour formatter. Date-only values, existing UTC storage and
unchanged announcement precision are preserved. Actual date/time edits use minute
precision. Ambiguous-time selectors are hidden for normal/nonexistent times.

Public `/changelog` renders escaped structured repository content, sorted by version,
with fallbacks for missing metadata/content. Historical summaries are based on tags;
v0.1.3 is an undated unreleased draft. No new dependencies or migrations were added.

Verification: **52 Python tests passed, 2 opt-in PostgreSQL tests skipped; 29 Node/DOM
tests passed.** The four shared date/time tests also passed separately in
`Pacific/Kiritimati` and `America/Los_Angeles`. Coverage includes historical years,
leap days, keyboard navigation, all requested 24-hour boundaries, precision
reconfiguration, integrated picker/announcement DST conversion and unchanged saves,
public ASGI access, real base/footer rendering, ordering and escaped content.
All application Python ASTs and Jinja templates parsed, changed JS syntax checks
passed, and `git diff --check` was clean. Source audit found no locale time/AM-PM
formatters or native time-only fields. Existing day-only activity records remain
intentionally date-only.

Safari/Chrome/Firefox/mobile rendering and screen-reader checks were not performed;
no Chrome/Chromium/Firefox/Playwright executable was available on PATH. These remain
explicit release-checklist gates. jsdom tests do not establish visual/accessibility
acceptance. Disposable PostgreSQL concurrency, running dev migration-state checks
and the original reported merge-warning runtime trigger remain pending from earlier
work. No application DB, Docker, Alembic command, production checkout, deployment,
commit, push, tag or release was touched. Version remains 0.1.3, unreleased.

Files added in this task:

- `app/api/changelog.py`
- `app/content/changelog.json`
- `app/services/changelog_service.py`
- `app/static/js/date-time.js`
- `app/templates/changelog.html`
- `tests/date-time.test.cjs`
- `tests/test_changelog.py`

Existing working-tree files updated in this task (earlier work preserved):

- `README.md`
- `app/main.py`
- `app/schemas/announcement_schedule.py`
- `app/static/css/armory.css`
- `app/static/js/admin-announcements.js`
- `app/static/js/armory.js`
- `app/static/js/firearm-form.js`
- `app/templates/admin/announcements/form.html`
- `app/templates/ammunition/detail.html`
- `app/templates/base.html`
- `app/templates/login.html`
- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/IMPLEMENTATION_STATUS.md`
- `docs/ROADMAP.md`
- `docs/V0.1.3-RELEASE-TESTING.md`
- `tests/README.md`
- `tests/admin-announcements.test.cjs`

### Changelog footer correction — 2026-10-14

Signed-out Changelog visitors now receive the same shared `login_footer.html`
partial as the login page. Signed-in visitors retain the existing application
footer, clock, status and links. A base footer block allows this page-specific
selection; a public footer container aligns the login-style footer with content.
Changed templates: base, login, changelog and new partial; shared CSS and existing
Changelog tests updated. Both Changelog tests pass, including exact anonymous/login
footer equivalence and authenticated footer checks. `git diff --check` passed.
No runtime/database/deployment operations were performed.

### Changelog navigation identity correction — 2026-10-14

The public route previously passed the signed session directly to the base template:
OIDC stores `name`, while the shared navigation reads `display_name`. The route now
maps that presentation field without changing authentication or querying inventory.
Signed-in visitors retain the shared application navigation and conditional admin
link. Anonymous visitors see a Sign in button pointing directly to `/auth/login`.
The session-dependent footer selection remains intact.

Updated `app/api/changelog.py`, `app/templates/base.html` and
`tests/test_changelog.py`. The two Changelog tests pass using the actual OIDC session
field names, checking escaped display names, navigation links, admin visibility,
anonymous login destination and both footers. `git diff --check` passed. No runtime,
database, commit or deployment operation was performed.

### Public About / Privacy and sign-in button correction — 2026-10-14

Fixed conflicting `.app-nav > a` padding/color rules on the anonymous Sign in
button by using a dedicated public navigation container with the existing primary
button classes. It also avoids the mobile rule that hides desktop navigation.
About / Privacy now permits anonymous access and uses the same shared public layout
as Changelog, including session-dependent names, navigation and footers. Added an
About / Privacy link to the shared login footer. Configured operator/support fields
are now public; absent settings still produce no empty installation section.

Updated `app/api/about.py`, `app/main.py`, base/about/changelog templates, new
`app/templates/public_base.html`, login footer partial, shared CSS, README,
architecture/status and `tests/test_changelog.py`. Both focused tests passed,
covering public and signed-in pages, identical authenticated navigation, both
footers, configured/absent contact data and escaping. `git diff --check` passed.
Real-browser visual verification remains pending. No database, commit or deployment
operation was performed.

### v0.1.3 planned release — recorded 2026-10-14

The owner selected **October 15, 2026 (America/Chicago)** as the target release
date. Roadmap and release-testing checklist updated. v0.1.3 remains unreleased;
its actual release date is unset in the Changelog. Existing verification gaps
and final acceptance gates still apply. No release time, automation, commit, push,
tag, publication or deployment was created or executed. Documentation-only change;
`git diff --check` passed.

### Development Changelog release label — 2026-10-14

At the owner's explicit request, the development Changelog now marks v0.1.3 as
released with date **2026-10-15**, and its draft disclaimer has been removed.
This supersedes the earlier instructions to leave this entry undated/unreleased.
It prepares the displayed release notes for the owner's intended October 15 push;
it does not establish that a GitHub release, push, tag or deployment has occurred.
Changed `app/content/changelog.json` and its date/status assertions in
`tests/test_changelog.py`. Both focused tests and `git diff --check` passed.

## Shared manual/scheduled release engine — 2026-10-14

Implemented approved Stages B–E of `instructions/release-workflow.md` in development.
Thin release/schedule wrappers share immutable candidate preparation, explicit file
selection through a private index, version/remote/tag checks, isolated validation,
Changelog/manual/edited notes, approval, user timers and idempotent publication.
Candidate refs keep pending commits reachable; annotated release tags retain the
published candidate. Scheduled mode never pushes a later main tip. Normal development
history integration and manual main fast-forward limits are documented.

User timer definitions include UTC OnCalendar, persistence, boot/inactive recovery
checks and unattended retry. No lingering or installed jobs are changed implicitly;
scheduling requires separately configured lingering and exact interactive approval.
Saved runner/notes hashes reject accidental replacement. Failed candidate validation
stops publication without substituting commits or regenerating approved notes.
Cancellation tombstones pending jobs; publication-in-progress/partial publication
requires explicit recovery rather than a misleading cancellation claim.

GitHub release publication and container verification are distinct milestones.
The Actions workflow pins checkout to the release tag, serializes publication,
verifies existing version image identity, guards latest/major-minor promotion against
newer published/current versions, and emits a digest/SHA/version receipt. The engine
requires a matching successful release workflow and registry image digest/OCI labels
before full success. Queued/running verification remains pending, not successful.

Verification: full Python suite **73 passed, 2 existing PostgreSQL integration tests
skipped** (75 total); all **29 JavaScript tests passed**. The 21 new release tests
cover temporary candidate Git history, private-index preservation, notes modes,
validation failure, tag/network rejection, DST, systemd generation, cancel/reschedule,
restart due checks, locks, partial-failure retry, main drift, runner/note tampering,
container identity and monotonic alias policy. Docker/GitHub/systemd publication
operations are mocked. Focused release tests were rerun after recovery refinements.
Temporary systemd units passed `systemd-analyze --user verify`; workflow YAML,
Python ASTs, shell syntax and tracked/new-file whitespace checks passed.

Read-only `./release.sh --dry-run --version 0.1.3` generated the current Changelog
Markdown sections without Git writes, state, Docker, remote access or jobs. It is a
notes/preparation preview, not evidence of a validated immutable release candidate.
Two exact scanner exceptions document detector source and randomly generated test
credential construction; no general private-reference exceptions were added.

Not performed: real candidate Docker/PostgreSQL validation, real GitHub/registry
publication, active timer installation, lingering changes, actual reboot recovery,
application checkout commits/tags/pushes, production access or deployment. Temporary
Git commits were created only inside disposable test directories. Host credentials,
Docker permissions, persistent test dependencies and selected-file scanner findings
must be reviewed before actual use. Old pre-guard workflow re-runs remain outside the
new latest protection and must not publish aliases. Build dependencies remain unpinned;
SHA/digest verification establishes identity, not bit-for-bit reproducibility.

Required operator setup and all recovery commands are in
[RELEASE-WORKFLOW.md](RELEASE-WORKFLOW.md). No October 15 publication job exists.

Files changed/added for this task (earlier application changes preserved):

- `release.sh` (replaced ignored instance helper with trackable generic wrapper)
- `schedule-release.sh`
- `tools/release/common.py`
- `tools/release/engine.py`
- `tools/release/validation.py`
- `tools/release/image_policy.py`
- `.github/workflows/docker-publish.yml`
- `.gitignore`
- `.release-config.example.json`
- `release-scan-allowlist.json`
- `tests/test_release_workflow.py`
- `tests/README.md`
- `AGENTS.md`
- `README.md`
- `docs/RELEASE-WORKFLOW.md`
- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/IMPLEMENTATION_STATUS.md`
- `docs/ROADMAP.md`

Host compatibility check: installed gh 2.45 lacks `api --slurp`; release enumeration
uses explicit pages instead, with a regression test for pagination/network failure.
No GitHub API requests were made during this check. Application HEAD remains `1fc2edd`.

## Validation-only release checks — 2026-10-14

Added validation-only CLI, exact archive/tree verification, per-check results, disposable migration-head verification and cleanup failure reporting. Automated tests mock Docker/network operations and use temporary Git repositories; live disposable Docker validation has not been run for this change.

Verification: full Python suite ran 78 tests (76 passed, 2 PostgreSQL-only skips); after adding interruption/migration-failure coverage, all 25 release-specific tests passed. Wrapper help, shell syntax, Python AST parsing and tracked/new-file whitespace checks passed. No live Docker, application/database changes, publication or scheduling occurred.

## Bulk validation selection — 2026-10-14

Implemented --include-all-changes with explicit selection approval, rename handling, ignored-file exclusion and unsafe-file rejection. Existing individual selection and publication behavior remain available. No live Docker validation or publication was initiated.

Bulk-selection verification: 29 release-specific tests passed; full Python suite ran 83 tests (81 passed, 2 PostgreSQL-only skips). CLI help, Python AST parsing, changed/new-file whitespace and git diff --check passed. No Docker operations, commits, pushes, tags, scheduling or publication were performed.

## Review-patch scan correction — 2026-10-14

Removed the redundant generic review.patch scan from validate_only. The complete
candidate source-tree scan and exact source-path/rule/line-hash exceptions remain
unchanged. The exact Git diff is still displayed and VALIDATE approval remains
mandatory before disposable validation. No scanner rules or exceptions changed.

All 30 release-workflow tests passed, including the actual approved detector,
unapproved sensitive content rejection, approval cancellation, index/working-tree
preservation and absence of release state/ref/publication/timer side effects.
Tests used temporary repositories and mocked disposable validation; no live Docker
validation or application database operations were performed.

## Disposable PostgreSQL bridge correction — 2026-10-14

Validation now creates a uniquely named non-internal bridge instead of an internal
network, retaining random credentials and 127.0.0.1-only dynamic port publication
for PostgreSQL and the candidate application. It never joins application networks.
All 30 release-workflow tests passed, including bridge/port configuration and
container/network/image/environment-file cleanup on success and failure.

A disposable PostgreSQL 17 smoke test on Docker 29.3.0 passed network inspection,
pg_isready, dynamic localhost port discovery and a host PostgreSQL protocol
connection. Removal of its container, network and temporary credential file was
verified. The existing PostgreSQL base image was reused and retained. No candidate
application build/start or full release validation was run in this task. No real
application database, Compose configuration, release or publication was modified.
Python AST, changed-file whitespace and git diff --check passed.

## Reviewed bulk release preparation — 2026-10-14

Implemented reviewed bulk selection for manual/scheduled preparation and optional full expected-tree SHA validation. No real candidate, timer, publication, Docker operation or application database change was performed for this task.

All 35 release-workflow tests passed using temporary Git repositories and mocks. Coverage includes manual/scheduled bulk selection, matching/mismatching tree guards, source changes during review, approval gates, future scheduling, lingering rejection and no unintended publication/timer operations. Python AST, Bash wrapper syntax, changed/new-file whitespace and git diff --check passed. The previously user-validated tree is not evidence that these new edits have passed live release validation.

## v0.1.4 implementation and verification — 2026-10-17

Implemented Backup & Recovery, scheduler/retention, administrator health, encrypted
system mail, persistent recipient-owned notifications and live polling bell.
Application version is 0.1.4; the changelog entry remains unreleased, with a planned
date of 2026-10-22. Added migration `d914b7ce203a` after `c7d2a960e148`; applied only
to disposable PostgreSQL test data,
not the normal development/production database. Existing users must reauthenticate
to synchronize the new local admin membership field. Backup downloads are an
explicit whole-instance operator privilege; privacy/security documentation updated.

GitHub Latest promotion now occurs after image verification in the serialized
publication workflow and only for the newest stable version. No existing release,
saved scheduled runner, Git tag or active timer was changed.

Verification evidence:

- Full synthetic Python regression suite: prior baseline 107 tests, 105 passed, 2
  existing opt-in PostgreSQL concurrency tests skipped. New encryption/date checks
  are recorded below.
- Node/jsdom suite: 30 passed; new bell test checks polling, escaping, unread state,
  explicit read action and Escape/focus behavior.
- A freshly built PostgreSQL-client-equipped image and two newly named disposable
  Docker containers exercised actual migrations through the new head on PostgreSQL
  17. Runtime app/tests were mounted read-only from this checkout; all data were
  synthetic and separate from the normal development database.
- `tests/recovery_exercise.py` passed archive round trip, inventory/account/settings
  and Shooting Log relationship comparisons, retained pre-restore archives, injected
  post-mutation failure with verified rollback, clean-install offline CLI recovery,
  historical pending-mail cancellation, catalogue/connection reopening, health,
  authenticated admin pages, non-admin rejection and CSRF rejection across the new
  privileged mutation routes. No persistent uploads exist to restore in this version.
- Temporary test containers/network/image removed. Base images/build cache were
  not pruned. No real SMTP delivery occurred; SMTP tests used mocks.
- Python ASTs, Jinja parsing, JavaScript syntax and whitespace checks passed.

The final rerun used the existing temporary Python and jsdom test environments;
no dependencies were installed into this checkout. The latest-release regression
test verifies that image promotion invokes GitHub's `--latest` edit only when the
target is the newest stable release. The scheduled release uses this same
serialized publication workflow after image identity verification; no GitHub
publication was performed.

Remaining acceptance: manual browser/layout screenshots, real identity-provider
role-change acceptance and operator-configured SMTP/TLS end-to-end delivery. These
are not claimed by mocked SMTP/DOM tests. Restore supports exact v0.1.4/schema only,
requires the external SMTP key to decrypt saved credentials, and requires a shared
local backup volume with flock/SQLite support. Remote multi-host deployments are
not supported by this coordination design. See V0.1.4-OPERATIONS.md.

Files touched for this task (earlier uncommitted changes preserved):

- `.dockerignore`, `.env.example`, `.github/workflows/docker-publish.yml`, `Dockerfile`,
  `compose.example.yaml`, `requirements.txt`, `README.md`, `SECURITY.md`
- `app/api/auth.py`, `app/api/operations.py`, `app/core/config.py`,
  `app/core/dependencies.py`, `app/core/maintenance.py`, `app/main.py`, `app/recovery.py`
- `app/models/__init__.py`, `app/models/user.py`, `app/models/notification.py`
- `app/services/user_service.py`, `app/services/backup_service.py`,
  `app/services/notification_service.py`, `app/services/worker.py`
- `app/content/changelog.json`, `app/static/css/armory.css`,
  `app/static/js/admin-operations.js`, `app/static/js/notifications.js`
- `app/templates/base.html`, `app/templates/about.html`,
  `app/templates/partials/admin_navigation.html`, `app/templates/admin/backups.html`,
  `app/templates/admin/email.html`, `app/templates/notifications.html`
- `migrations/versions/d914b7ce203a_notifications.py`, `tools/release/image_policy.py`
- `tests/test_operations.py`, `tests/recovery_exercise.py`, `tests/notifications.test.cjs`,
  `tests/test_announcement_schedule.py`, `tests/test_changelog.py`,
  `tests/test_release_workflow.py`, `tests/README.md`
- `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`,
  `docs/ROADMAP.md`, `docs/RELEASE-WORKFLOW.md`, `docs/V0.1.4-OPERATIONS.md`

### Backup encryption, persistent development storage and planned release date — 2026-10-17

Inspection found that v0.1.4 archives were plaintext tar files; only stored SMTP
passwords used encryption. Backup archives now use a streaming AES-256-GCM envelope
with a URL-safe base64 32-byte key from `ARMORY_BACKUP_ENCRYPTION_KEY`. Missing or
malformed keys stop creation before database dumping. Authentication and version
validation happen before restore creates a pre-restore snapshot or mutates the DB.
Downloads stream ciphertext unchanged. Plaintext dump/tar staging is restricted to
private temporary directories and removed after operations. Added tests for
encryption/decryption, raw downloads, wrong-key no-mutation, and malformed/missing
key failure. No key history/rotation support was introduced.

Both Compose files now bind `./data/backups` to `/var/lib/armory/backups`, and that
host path is ignored by Git. The existing development Compose file was updated and
the directory is private mode 0700. The development `.env` was inspected without
printing values. Its original `ARMORY_BACKUP_ENCRYPTION_KEY` was malformed. After
explicit administrator authorization on 2026-10-17, it was replaced with a newly
generated, format-verified 32-byte key; the file is now mode 0600. Compose resolution
was checked privately and the application receives the matching value. No old
backup archives were present in the former ephemeral container store; its catalogue
held only worker heartbeat and notification status. The rebuild preserved the
PostgreSQL development volume.

Changelog v0.1.4 now has planned date `2026-10-22` and remains marked unreleased. Its
public page labels the date as planned. A uniqueness/date regression test was added.
No release/tag was created.

Verification for this update: the full Python suite passed **109 tests with 2
existing opt-in PostgreSQL tests skipped**; all **30 JavaScript tests passed**.
Both Compose configurations resolve the bind mount to `/var/lib/armory/backups`,
and the host directory is mode 0700. The existing development rebuild completed;
the application and PostgreSQL containers are running, `/health` reports healthy,
and the app mount points to `/opt/armory-ledger-dev/data/backups`. The PostgreSQL
volume was preserved. Backup health reports schema ready, storage writable and
encryption ready. The operator must keep a protected copy of the key off-host.

A separate disposable PostgreSQL 17 test passed encrypted backup creation, raw
ciphertext download, correct-key decryption/restore, incorrect-key rejection before
database mutation, recovery safeguards and recovery after application-container
recreation. Five encrypted archives remained byte-for-byte unchanged and readable
after recreation against the temporary bind mount. Disposable containers, network
and files were removed. Neither development nor production application data was
restored or used as test data. `git diff --check` passed. No release, tag, commit,
push or production deployment was performed.

### v0.1.4 interface polish — implemented 2026-10-17

The desktop notification control is now an icon-only bell after Shooting Log and
before the user menu; unread state changes its color. Mobile navigation has a
Notifications link after Shooting Log. The notification panel now uses the site
surface, border and navy link treatments and closes on outside click. Admins get an admin-only footer popover summarizing database,
backup/recovery and email status; the backup page no longer displays a raw health
JSON block. Backup and email settings use compact responsive sections. Heritage
rules now render red, ivory and blue in that order.

The authenticated `/settings` page now hosts each user's notification preferences;
`/notifications` remains the separate notification history page. Preference writes
are scoped to the signed-in user's own account record.

Verification: the full Python suite passed **110 tests with 2 opt-in PostgreSQL
tests skipped**; the full JavaScript suite passed **33 tests**. New coverage checks
desktop/mobile notification placement, unread styling, outside-click dismissal,
admin status popover loading, non-admin omission of the admin-status request, and
sanitized status API output. Python AST, edited Jinja templates, changelog JSON,
JavaScript syntax and `git diff --check` passed. The existing development
`rebuild.sh` completed with exit status 0. The development database reported
healthy, the application `/health` endpoint returned HTTP 200 with database
connected on v0.1.4, and the backup service reported healthy. The app's persistent
backup bind mount and development PostgreSQL named volume were present after
recreation. The app container has no Docker healthcheck configured; startup logs
contained no ERROR or Traceback markers. Manual browser acceptance remains with
the owner.

Follow-up Settings verification on 2026-10-17: all **21 operations tests** and
all **4 notification UI tests** passed, including authenticated Settings rendering,
per-user preference updates, separate history navigation and CSRF-bearing browser
submissions. Python AST, affected Jinja templates and `git diff --check` passed.
The development image was rebuilt successfully; the database was healthy, the
application health endpoint reported v0.1.4 with database connected, and an
unauthenticated `/settings` request followed the normal sign-in redirect.

Email appearance follow-up on 2026-10-17: notification messages now include an
inline-styled, responsive Armory Ledger HTML layout, severity accent, heritage
colors, clear timestamp, and a branded action link, with an accessible plain-text
alternative. User-provided title/message content is HTML-escaped. The focused
message-construction test passed without sending mail. All **22 operations tests**

Notification inbox/retention follow-up on 2026-10-17: the bell API now returns
unread recipient notices only, so marking a notice read removes it from the
dropdown while `/notifications` keeps it in history. Cleanup applies 90 days for
errors, 30 days for warnings, and 7 days for info/success, measured from the last
event update. Unresolved errors/warnings remain; successful backups resolve prior
backup-failure notices, and successful cleanup resolves cleanup warnings. Pending
or retrying email deliveries are retained. Focused tests cover unread/history
separation, severity retention, and backup-failure resolution; runtime verification
is pending.

Restore-notice follow-up on 2026-10-17: administrators can opt in separately to
in-app and email warnings when a whole-instance restore starts. The recipient
selection is persisted in the external backup catalogue before PostgreSQL restore;
the notice is written after restore or successful rollback for recipients who
remain administrators. New preferences default off. Migration `a47c91e2d563`
follows `d914b7ce203a`. Focused service, API and UI tests were added; migration
application, runtime testing and development rebuild have not been performed.

### GHCR latest-image update notices — 2026-10-17

The existing application worker now checks the upstream public GHCR `latest` image
once per day. It reads the OCI version label from the linux/amd64 manifest and
compares it with the running version. When the image tag points to a newer version,
the service creates one informational admin-only notification and queues email to
administrators if SMTP is enabled. Notices are resolved when the running version
catches up or the latest tag is no longer newer. Poll time is persisted in the
existing `system_settings` table; there is no migration, new service/container,
automatic pull or automatic update. Registry failures are recorded without exposing
details to users and retried on the next daily interval. The registry request sends
no account or inventory data.

Added mocked tests for token/manifest/config lookup, linux/amd64 selection, daily
throttling, admin-only recipients, deduplication, resolution, failures and equal
versions. Python AST parsing and `git diff --check` passed. The focused tests could
not run because the available host Python lacks SQLAlchemy; dependencies were not
installed. Live GHCR polling, runtime notification delivery and browser acceptance
have not been performed.

## Git reconciliation and v0.1.4 review — 2026-10-17

Before reconciliation, a mode-0700 snapshot under
`/tmp/armory-ledger-reconcile.ChkWIs` captured 319 working-tree paths, including
ignored local configuration, and its archive was independently extracted and
verified against per-file SHA-256 hashes and symlink targets. A Git bundle also
passed `git bundle verify`. Persistent `data/` was excluded because its
root-owned backup archive could not be read by `homeadmin`; no secret values were
printed. The published v0.1.3 commit was verified as the descendant of the former
local `main`, and `main` was advanced with a fast-forward only. The snapshot overlay
was then restored and verified byte-for-byte across all 319 captured paths.

**Operational incident:** the first cleanup attempt removed the ignored `data/`
directory after restoring the older `.gitignore`. The still-running development
container retained the old bind mount, but its backup directory was empty when
checked for recovery. The host `data/backups` path has been recreated and is empty;
the deleted backup archive(s) were not recovered. The development and production
databases were not accessed or modified, and no container was restarted. Treat
the missing local backup archive as an outstanding data-loss incident; do not
claim backup preservation for this reconciliation.

The changelog now marks v0.1.4 as unreleased, retains its planned date
`2026-10-22`, and includes the daily administrator-only GHCR `latest` image
availability notice. README and roadmap current-state references now identify
v0.1.3 as published. `.dockerignore` excludes `data/`, backup files and common
local build/test artifacts. The release procedure below recommends verifying a
published tag and advancing `main` with a fast-forward; automatic branch updates
remain unimplemented.

Verification after reconciliation used test-only Python and jsdom dependencies
installed under `/tmp`. The full Python suite passed **120 tests**, with the two
explicit disposable-PostgreSQL concurrency tests skipped; the full JavaScript suite
passed **38 tests**. The restore-notice test now simulates PostgreSQL replacement
inside the restore operation, and the jsdom notification fixtures use a visible
document. The update-available notice links to the matching upstream GitHub release.
Static checks passed: 96 Python files parsed, 38 Jinja templates parsed with
application-specific filters stubbed, 200 candidate-source files passed the
existing release scanner, JavaScript and release-wrapper syntax passed, and
`git diff --check` passed. No Docker, Alembic or application database operation
was run.

The source changes are ready for a **reviewed development commit**, subject to
excluding host-specific edits in `AGENTS.md`, reviewing the task-only
`instructions/Armory_Ledger_v0.1.4_Codex_Instructions.md` separately, and keeping
ignored local config out of the commit. This does not make the development
environment ready: the deleted development backup archive remains an unresolved
operational data-loss incident, and the container still has its pre-reconciliation
bind mount until a separately reviewed rebuild/restart.

### Recommended post-release `main` advancement

After a release is published, fetch its tag and candidate ref, verify the peeled
tag commit and publication identity against the approved release record, and
confirm that commit is a descendant of the current local `main`. Preserve any
working-tree changes in a separately verified snapshot first. Advance `main`
with `git merge --ff-only <verified-release-commit>`; if Git refuses, stop and
resolve overlaps from the snapshot rather than resetting or forcing. Restore
normal development changes on top of the new release commit, verify the source
and tests, and keep release candidate refs/tags reachable. Do not automatically
advance branches as part of publication until separately designed and approved.
passed; the dev app image was rebuilt, returned healthy on v0.1.4 and generated
multipart HTML/plain-text output in a local formatting smoke check without delivery.

### v0.1.5-dev.5 — ammunition notifications and system preference authorization — verified

Implemented in the development worktree: per-user ammunition delivery channels
default off; per-lot low-inventory thresholds and depleted triggers default off;
informational notices are queued only for downward threshold crossings or
positive-to-zero transitions. A direct depletion emits only the depleted notice
when both triggers are enabled. Manual activity and Shooting Log create/edit
queue notices in the same database transaction as inventory changes; range edits
evaluate one final balance per lot. Notices use the existing recipient/history
and email outbox, and carry only the owner's lot link. Standard users can read
and update only their ammunition channel preferences; backup/restore preference
fields are now omitted from their Settings response and rejected by the server.
Administrator preferences and system notice routing remain available to admins.

Revision `6ec8a2f145bd` follows `a47c91e2d563` and adds two false-by-default user
channel flags, two false-by-default per-lot trigger flags, a nullable positive
threshold, and database checks. The development rebuild applied the migration;
the development database now reports `6ec8a2f145bd` as head. The rebuilt app's
`/health` endpoint reports healthy with the database connected on version 0.1.5;
the app and tunnel containers are running, and PostgreSQL is healthy. The public
changelog now presents v0.1.4 with the October 20, 2026 date and no scheduled
label, and v0.1.5 without an unreleased label or date. Its focused tests pass
2/2. Focused Python
regression suites passed 69 tests; three additional targeted migration/model
constraint tests passed after the final test addition. A broad application Python
run excluding Git-dependent release tooling passed 98 tests with two opt-in
PostgreSQL tests skipped. Full Python discovery was attempted but release-tool
tests could not start because the test image lacks Git; one timezone assertion
also failed under the container's default UTC setting and passed when rerun with
the development host timezone. All eight notification JavaScript tests, Python
AST parsing, JavaScript syntax checks, changelog JSON parsing, template parsing,
and `git diff --check` passed. The broader JavaScript suite was stopped because
its announcement tests invoke the host Python, which lacks Pydantic; the focused
notification suite passed. On 2026-10-20, the owner confirmed browser acceptance:
both in-app and email alerts worked and looked correct for low-inventory and
reached-zero triggers. This completes the `v0.1.5-dev.5` checkpoint. The app
version remains 0.1.5. The
approved v0.1.4 candidate, release timer and saved notes were not changed.

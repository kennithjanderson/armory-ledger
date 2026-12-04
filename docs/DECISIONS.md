# Armory Ledger Decisions

## Liberty & Legacy dashboard quotations — confirmed 2026-12-03

The next v0.1.8 checkpoint after completed Dev.1 Admin mobile layout and Dev.2
accessory compatibility is Dev.3: a global, Armory Admin-managed quotation
collection displayed on each user's Dashboard according to that user's own
preference. Preferences are `automatic` (choose on load and rotate every 60
seconds), `page_load` (choose on each Dashboard request), or `disabled`; new and
existing accounts default to automatic. This preference lives on the local
`User` row and is not readable or changeable by other users. Administrators
manage global text content only; this adds no access to private inventory or
other users' preferences.

The Dashboard renders an initial quote server-side, then uses the authenticated
active-quote endpoint for rotation. Quote, author, and free-form date are plain
text; blank author/date values independently display as Unknown. Inactive
quotations remain stored but are omitted from the feed. Seed data is inserted by
a one-time Alembic migration, not on application startup, so later restarts do
not overwrite edits, re-enable entries, or re-create deleted entries. Existing
whole-instance backups include the global table through the PostgreSQL database
dump; individual user inventory exports must not include it.

The two historical quotations are checked against the National Archives
transcriptions: [Declaration of Independence](https://www.archives.gov/founding-docs/declaration-transcript)
and [U.S. Constitution](https://www.archives.gov/founding-docs/constitution-transcript).
The other six quotations are original Armory Ledger copy.

The Admin Plugins area and Authentik Invitation integration are complete as
v0.1.8-dev.4. The Authentik API token is encrypted in the existing system
settings store and the owner confirmed invitation email delivery.

## v0.1.8 / v0.1.9 checkpoint update — confirmed 2026-12-03

The owner accepted and completed all v0.1.8 development checkpoints: Admin
mobile layout, accessory compatibility, Liberty & Legacy Dashboard quotations,
and the optional Authentik invitation plugin. This closes the planned v0.1.8
development scope; it does not by itself state that a release was published.

The v0.1.9 preplan includes admin-controlled local account deletion/private-data
purge and delegated Authentik platform invitations. Platform invitations are
separate from inventory-sharing invitations. Administrators will choose which
users may invite, set each eligible user's maximum credit balance, grant a
one-time credit, or clear that user's available credits. The plan is one earned
credit per month up to the per-user maximum; unused credits may carry forward
only within that cap. A per-user sent-invitation count will measure requests
accepted by Authentik to send email, not confirmed delivery or enrollment.
Administrators retain the ability to invite without user credits. Delegated
invites remain an optional Authentik-plugin capability and do not manage OIDC
identities, groups, roles, or permissions. Inventory-sharing invitations do not
use these credits.

Account deletion must remain an explicit local Armory Ledger operation: OIDC
access is disabled manually in the configured identity provider. Require a
successful whole-instance backup before deletion and cancel deletion if backup
creation fails. Remove the deleted user's account-owned inventory and private
inventory audit history, and remove only sharing relationships involving that
user. Preserve unrelated sharing relationships. Transfer history retained by
another account must use a display-name snapshot rather than a live reference to
the deleted account. Self-purge is excluded. User data export was discussed
separately and is not assigned to v0.1.9 in this preplan.

These are planning decisions, not implementation approval. Before development,
review exact deletion dependencies, transaction/backup recovery behavior,
transfer-history schema, credit reservation/idempotency for Authentik API
timeouts, retention of invite email data, and administrative audit contents.

## Help guide and optional tour — confirmed 2026-11-29

The self-paced Help & Getting Started guide is available to authenticated users
at `/help`, linked from the user menu, mobile navigation, and signed-in footer.
It explains common tasks with current UI screenshots. Screenshots are captured
from a disposable test installation populated only with invented records and
the requested sample display name “Al Capone”; do not use an actual user's
records.

The tour is optional, user-launched from Help, skippable, and replayable. Since
it is never forced, do not add a per-user completion/dismissal database field.
The owner reviewed and accepted the guide on 2026-11-29. The tour uses the
user's existing authenticated session, is read-only, and visits only Dashboard,
Firearms, Ammunition, Accessories, and Shooting Log. Inventory pages use the
user's normal accepted-sharing permissions, so only sections and read-only
fields already granted and accepted are visible. The tour does not navigate to
shared detail pages or expand shared-owner sections. It does not visit sharing
or admin pages, or expose admin-only settings, navigation, or status details.
Progress is carried in the tour URL only; no account completion state is stored.

## v0.1.8 candidate scope and Authentik invitation boundary — confirmed 2026-11-30

The owner selected three candidate areas for v0.1.8: an Admin Plugins area for
optional integrations, initially an Authentik invitation integration; responsive
mobile layouts for table-heavy Admin pages; and accessory compatibility with
firearms. Admin mobile cleanup is Dev.1. The Backup & Recovery and Email tabs
already fit mobile and are excluded. On the mobile Users view, display name is
the visible per-user disclosure control; email, internal UUID, first-seen time,
and last login appear inside it. Desktop keeps the current table. This is a
presentation change only and must preserve the identity-only Admin view.

The Plugins area may host additional integrations in the future, but the
Authentik integration is limited to creating and sending enrollment invitations.
OIDC login remains configured through the deployment environment. The plugin
does not administer users, groups, roles, or permissions, and is optional so
installations can leave it disabled without changing startup or sign-in.

For the first implementation, the Authentik base URL, API token, and invitation
flow UUID are configurable in the Admin Plugins page. The token is encrypted in
the existing `SystemSetting` JSON value using `ARMORY_SECRET_KEY`; it is not
returned to the browser. The existing key must be configured and preserved. Use
a dedicated service account and grant the narrow invitation-create and
invitation-email permissions available in the installed Authentik release;
exact permission names can vary by release and must be checked on that instance.
The plugin targets Authentik API v3, creates a single-use invite with a
seven-day expiry and email fixed data, then calls Authentik's invitation email
endpoint. The enrollment flow and Authentik email delivery must be configured
by the operator. The integration does not assign Armory Ledger groups/roles,
create local user records, or bypass normal OIDC sign-in. No schema migration
or local invite audit table is added in this checkpoint.

## Accessory compatibility UX — confirmed 2026-11-30

Compatibility is a separate many-to-many relationship between an owner's
accessory records and that same owner's firearm records. Manage it on accessory
create/edit forms; show it in collapsed sections on accessory and firearm
details. Firearm details summarize distinct accessory records and total physical
items (for example, `6 records · 21 items`); the expanded list shows each record
once with its quantity. Current installation/storage and `included with`
provenance remain independent. Compatibility alone never changes placement or
automatically includes an accessory in a transfer. Shared detail pages may show
the counterpart section only when the corresponding section grant permits it.

Confirmed implementation behavior: compatibility links are local to the
owner's inventory and are not copied through a transfer. A recipient can create
links to their own firearm records after acceptance. This avoids linking records
across owner boundaries; compatibility does not imply that the item is installed
or selected for transfer. The owner accepted this behavior after the synthetic
transfer test and browser review on 2026-11-30.

## Static asset cache policy — confirmed 2026-11-30

Static asset URLs use only the application version as their query cache key
(`?v={{ app_version }}`). Do not add manually maintained per-file suffixes.
Official releases change the application version, so rendered pages request
assets under a new URL. Development rebuilds can reuse the same app version, so
the local host rebuild script may purge only the configured installation's
`/static/` URL prefix through Cloudflare. Its API credential belongs in a
separate ignored host-only config file and must not be passed into the app
container. Do not purge the entire Cloudflare zone. Other deployment scripts
and production configuration are outside this decision's scope.

Reviewed 2026-10-27 against the v0.1.6-dev.1 source on `develop/v0.1.6`,
initialized from `acb8b3a`. This is a decision register,
not a claim that every implementation detail was previously approved in a
formal ADR.
Evidence is identified for each entry. See [architecture](ARCHITECTURE.md),
[status](IMPLEMENTATION_STATUS.md), and [roadmap](ROADMAP.md).

## Established product boundaries

These boundaries are supported by the current README, SECURITY policy, retained
schema plan, and the project owner's v0.1.2 requirements in the development
discussion. Code was checked for implementation, rather than treating plans as
proof of completion.

| Decision | Evidence | Rationale and consequence |
| --- | --- | --- |
| Self-hosted application with external OIDC | [README](../README.md), `app/core/auth.py`, `app/api/auth.py` | No local passwords; the instance operator controls hosting and identity-provider configuration. Upstream software identity is separate from instance ownership. |
| Armory User required; Armory Admin is additional login-time privilege | [SECURITY](../SECURITY.md), auth callback, admin middleware/dependency | Server-side admin enforcement without live group refresh in v0.1.2. Revoking a provider group does not immediately revoke an existing session. |
| Administrators cannot browse other users' private inventory | Admin router, owner-filtered inventory routers, SECURITY | Admin account identity fields are permitted, but counts, prices, records, usage summaries and private audit data are excluded. Infrastructure operator access is a separate boundary. |
| Manufacturers and calibers remain shared | Models, reference services, README | Avoids manufacturer ownership migration. Multiple users share identifiers; new reference names are discoverable by other users. Canonical manufacturer/caliber fields remain unchanged by alias administration; the admin-only manufacturer alias workflow manages lookup terms, not primary records. |
| Manufacturer aliases resolve to canonical shared records; only admins manage them | Owner direction on 2026-10-20; `app/services/manufacturer_service.py`, `/admin/manufacturers/{id}/aliases` | Aliases are lookup shortcuts such as `S&W` for `Smith & Wesson`, not alternate records or a rename tool. Exact alias searches return the canonical ID/name. Reject canonical-name and alias conflicts. Add/remove is server-side admin-only, CSRF-protected, and actor-audited; changing an alias means removing and re-adding it. Existing inventory foreign keys remain unchanged. Caliber alias management is separately admin-only and is the current dev.8 work. |
| Ammunition entry selects from the shared manufacturer catalog | Owner direction on 2026-10-20; `app/templates/ammunition/new.html`, `app/services/ammunition_service.py` | Reuse the manufacturer catalog already referenced by `AmmoBrand`; do not create a second ammo-only manufacturer list. Search aliases resolve to the canonical ID/name. Unknown names require an explicit create action. Store the canonical manufacturer name on the new ammo brand record; caliber, grain weight, projectile type and product details remain separate. No schema migration is required. |
| Optional serial and purchase price | Firearm model/API and migration `f57a288ed6ed` | Unknown is represented by NULL, not fabricated serials or zero prices. Decimal/Numeric avoids binary floating-point storage. |
| Store currency separately; current UI writes USD | Firearm model/API/templates and schema plan | Existing USD amounts retain their meaning if more currencies are added. No valuation, conversion, tax, or accounting features are implied. |
| Keep accessory acquisition provenance separate from current status | Owner direction, v0.1.7 Dev.2 roadmap and source review 2026-11-27 | `included_with_firearm_id` records which firearm an accessory came with. `firearm_id` continues to mean currently installed; `storage_location` continues to mean currently stored. Moving or installing the accessory later does not erase its acquisition provenance. Both firearm references must be owner-validated. |
| Transfers are explicit, recipient-accepted inventory events | Owner direction 2026-11-27 and 2026-11-28; implementation and owner acceptance 2026-11-29 | The sender selects firearm, ammo-lot, and accessory records for one existing account. The request does not change inventory until the recipient accepts; acceptance revalidates and applies it atomically. Each item has an entered USD price: $0.00 is given, any positive amount is sold. Ammo supports total or per-round entry; the bundle total is the sum of item totals. Accessory quantities can be split; the recipient receives selected units and the sender retains any remainder. Included/installed links help identify associated accessories, but compatibility alone does not imply transfer. Retained accessories detach if their firearm moves. A firearm recipient receives a new owner-scoped record with lifetime rounds as a starting baseline; historical Shooting Log rows remain with the account where recorded. A return follows exact transfer UUID lineage and reactivates the prior owner's original record, preserving its UUID/history, updating acquisition and price, and recording the return. Round totals retain the greater already-known lifetime count to avoid double-counting across repeated returns. Firearm details show accepted transfer-in/out history; the dashboard counts only records currently in `owned` status. Existing notes are excluded by default and may be explicitly included; the sender can add a transfer message. Existing-account recipients receive an in-app notice even without SMTP; this workflow does not invite or provision new accounts. Dev.3 is owner-accepted; PostgreSQL concurrency behavior remains unverified. |
| Request-time scheduled announcements | Announcement model/schema/service and README | No worker, cron, dismissal tracking or browser polling. Timezone-aware input normalizes to UTC; start inclusive/end exclusive. |
| Configurable operator identity on About / Privacy | Config, About router/template, README | Publicly distributed software must not assume the upstream developer operates every instance. Missing optional contact fields render no placeholders. |
| Purge deferred | [schema plan](v0.1.2-schema-plan.md), absence of purge routes/services | No self-purge or admin purge currently. Any future inventory purge must also remove private inventory audit JSON while retaining account, shared references and a privacy-limited administrative event. |
| Inventory sharing is directional, section-based, and recipient-accepted | Owner direction on 2026-10-27; `app/models/inventory_share.py`, `app/services/sharing_service.py` | Each owner independently sets None/RO/RW for Firearms, Ammunition, Accessories, and Shooting Log. The recipient must authenticate with the invited email and accept. Existing local users receive an in-app invitation regardless of SMTP availability; email is an additional channel when configured. Email is required to notify addresses without a local account. There is no reciprocal access or administrator bypass. Firearms and Ammunition are the base grants. Any Accessories access requires at least RO Firearms. Any Shooting Log access requires at least RO Firearms and RO Ammunition; RW Shooting Log additionally requires RW in both base sections. The form disables ineligible options and the server enforces the same dependencies. This initial restriction can be revisited for borrowed-ammunition sessions. Dev.2 adds accepted-grant read-only views; writes remain deferred. |

## Observed implementation: ammunition lots

The following semantics are verified in
[ammunition_service.py](../app/services/ammunition_service.py),
[ammo_lot.py](../app/models/ammo_lot.py), and
[ammo_inventory_service.py](../app/services/ammo_inventory_service.py).
They are documented as current behavior, not an inferred historical policy.

### Product, logical lot, and manufacturer lot number are different concepts

1. An `AmmoProduct` describes a shared brand/caliber/grain/projectile/product/SKU
   combination. The acquisition service attempts to reuse a matching product.
2. An `AmmoLot` is a user-owned inventory record identified by its UUID. It
   references a product and owns its transaction stream.
3. `AmmoLot.lot_number` is an optional manufacturer label. It is indexed but not
   unique and does not identify a lot independently of the UUID.

Every acquisition creates a new logical lot plus an initial acquired transaction.
For example, two acquisitions of the same product labeled `ABC123` produce two
owned lot UUIDs with independent histories. Blank lot numbers likewise do not
cause automatic grouping. Manual acquisition activity can instead add rounds to
an existing logical lot. These are distinct available workflows.

The service normalizes optional manufacturer lot-number text but does not look
up an existing lot by that text before creation. Consequently:

- Matching manufacturer numbers do not prove two inventory records should merge.
- Missing numbers do not prove rounds came from the same manufacturing batch.
- Different users may hold the same product/lot label without sharing inventory.
- A future merge cannot safely operate on display name or lot-number text alone.

The code does not explain whether always creating a logical lot was an intentional
long-term acquisition policy or simply the initial workflow. Confirmation is
required before changing it.

### Ledger and edits

Balances are calculated from signed transaction categories. There is no mutable
`quantity_on_hand` column on lots. Range edits compensate with adjustment
transactions, preserving original expenditure records. The observed benefit is
traceable corrections; the repository does not contain a formal historical ADR
for this choice.

The ledger is not entirely immutable: ammunition edits can change the initial
acquisition timestamp. Product edits repoint the owned lot to a matching/new
shared product rather than editing a shared product in place. These behaviors
must be considered when designing reconciliation, history views, or lot merging.

## Implemented task direction: exact caliber filtering

[instructions/range-ammo-filter.md](../instructions/range-ammo-filter.md) supplies
an explicit implementation brief: match existing caliber identifiers exactly,
filter independently for each firearm row, clear stale incompatible selections,
handle unknown/no-match states without showing all inventory, retain other/borrowed
ammunition, and validate compatibility server-side while preserving ownership
and history. It forbids a compatibility database redesign or lot merging within
that task. Implemented in the development working tree on 2026-10-12 after the
owner requested running that instruction.

Historical-edit handling is an implementation assumption for review: unchanged
stored firearm/association, inventory source, lot and quantity may be retained,
even if the firearm's current caliber differs or is absent. Changes to any of
those selections require an exact match; unrelated notes/date edits remain usable.
This preserves historical records without accepting new mismatched inventory use.
Ownership checks still apply to historical entries.

Focused tests use standard-library unittest plus SQLAlchemy with SQLite in memory,
and Node's test runner plus test-only jsdom. No application dependency or frontend
build system was added. See [tests](../tests/README.md) for setup and limitations.

Exact identifier matching is an application selection rule. It must not be
presented as a comprehensive physical ammunition/firearm safety determination.

## Decisions Requiring Confirmation

| Question | Why it matters / proposed direction, not an approved decision |
| --- | --- |
| Should repeated acquisitions remain separate by default? | Current behavior always creates lots. Preserve it until the owner decides whether explicit reuse or grouping is desired. |
| Lot merge compatibility | Resolved by the 2026-10-13 implementation decisions below; broader matching remains outside scope. |
| Lot merge history | Implemented with preserved identities and paired transfers; see the 2026-10-13 decisions below. |
| Is the implemented historical-edit policy acceptable? | The working tree preserves unchanged legacy entries while requiring matches for new/changed entries, as described above. Review this assumption in development testing. |
| Will explicit cross-caliber compatibility ever be supported? | Initial brief requires exact IDs. Any exception mapping needs separately reviewed semantics; do not infer interchangeability from names or aliases. |
| What are required ledger/audit guarantees? | Clarify acquisition-date mutability, correction linkage, creation coverage, quarantine semantics, and concurrency expectations before treating the ledger as an immutable audit record. |
| Should future admin reference editing or purge be added? | Both remain outside current scope. Any purge requires transaction ordering, concurrency controls, multiple confirmations and private-audit removal; self-purge is initially excluded. |

## Maintaining this register

Assign new decisions a clear status (confirmed, observed, proposed, superseded),
link their source and affected components, and record rationale only when known.
When a proposal is approved, record the approval context and update the roadmap
and status together. Preserve the reasoning for superseded decisions rather than
silently rewriting history.

## User-selected backgrounds — confirmed 2026-11-27

The owner chose three per-user static options: the existing Standard canvas, a
deeper Powder-stained canvas, and a static textured American flag called Freedom.
Persist the preference on the local user record and separately record whether a
choice has been confirmed. Existing users default visually to Standard but are
prompted once if they have not chosen; signed-out pages default to Standard.
Keep the flag as a real cloth image rather than a CSS block flag or animation.
Powder-stained should retain the Standard canvas character, with subtle
propellant soot, a few punctures and burn/scorch marks; use its existing darker
tone on Dashboard summary and Settings cards. The theme is presentation-only
and must not affect inventory or authorization. Maintain legible text, controls,
and keyboard focus on all options. Put Background, Notifications, and Inventory
Sharing destinations in a compact Settings navigation row. The one-time theme
selection is per account and therefore shared across that account's devices.
This does not include the separately requested guide/tour or accessory work.

## Shooting Log decisions — implemented 2026-10-12

Source: [shooting-log task](../instructions/shooting-log-activity-types.md).

- Retain range-session backend and URLs to preserve history/bookmarks and avoid
  parallel activity/accounting systems. Only presentation terminology changes.
- Use stable string activity values with enum validation and a VARCHAR database
  check, following the existing string/check pattern used for announcements.
  No native PostgreSQL enum lifecycle or type-specific tables are needed.
- Backfill via a NOT NULL server-default column: every existing record is range.
  No instance-specific records or seed users are assumed.
- Count authoritative current usage quantities rather than ledger expenditures:
  external ammunition must count, while compensating adjustments must not.
  The label is Recorded Rounds Fired, never an estimated lifetime count.
- Classification edits do not create inventory transactions. Omitted activity
  fields on older update payloads preserve classification; creates default to range.
- Future dedicated modules should reference original session IDs and preserve
  owner isolation. No hunting/training/incident-specific information is required.
- Version remains unchanged. This implements a v0.1.3 task, not a completed release.

## Ammunition lot merge decisions — implemented 2026-10-13

Source: [lot-merging requirements](../instructions/ammunition-lot-merging.md).
These decisions supersede the earlier open merge-design questions above.

- Retain source identities and history; transfer only the complete current balance
  with explicit merge categories, a common operation ID and paired private audits.
- Treat a populated destination pointer as the source lifecycle marker instead of
  maintaining a redundant status field. No restoration endpoint is provided.
- Require identical specifications, including brand identity and product notes.
  Whitespace/case normalization follows existing product matching; manufacturer
  batch identifiers remain case-sensitive. Unknown only matches unknown.
- Reject empty/negative sources and negative destinations. Stale confirmed
  balances require a fresh review rather than silently changing the transfer.
- Serialize all existing balance-changing paths on ordered lot row locks, not
  just the merge endpoint. Session edits additionally lock their session row.
- Freeze historical merged-source usage's firearm/lot/source/quantity and removal.
  Preserve note/activity edits. Automatically crediting a destination on historical
  correction would require a separately designed reversal/provenance policy.
- Preserve source and destination notes and acquisition dates independently.
  Merge movements are not purchases, consumption or manual adjustments.
- Allow active destinations to become later sources; retain the original links
  so history records the actual sequence, not a rewritten final destination.
- Block downgrade once merge records exist to prevent loss of transfer provenance.
  Keep added PostgreSQL enum labels on an otherwise empty downgrade.
- No version bump, release completion, deployment or live migration is implied.

## No enhanced merge checkpoint — 2026-10-20

The owner reviewed the proposed v0.1.5 depleted-lot merge enhancement and decided
that no change is needed. A zero-balance lot should remain available with its
original history; users who later want to merge it can add ammunition first and
then use the existing explicit merge flow. Keep zero-balance sources ineligible.
Do not add history-only merges, zero-quantity transfer rows, or a migration for
this proposal. The checkpoint is removed from the pending sequence; manufacturer
alias management became dev.6 and caliber alias management was initially set as
dev.7. The verified backup/timezone work took dev.7, so caliber aliases are now
dev.8; completed checkpoint numbers remain unchanged.

## Caliber alias scope — approved 2026-10-23

- Keep shared canonical calibers and their identifiers unchanged. Armory Admin
  may add or remove explicit alternate names; changes are server-side authorized,
  CSRF-protected and actor-audited. Editing means remove-and-readd.
- Resolve each alias to its one explicitly selected canonical caliber in entry
  forms. Store and compare the canonical ID for firearms, ammo products,
  duplicate-lot detection and merges. Existing inventory references are never
  rewritten by alias changes.
- Reject aliases that collide, after conservative case/whitespace normalization,
  with a canonical caliber name or an alias assigned to another record. Never
  infer equivalence from similar spelling, shared bullet diameter, or possible
  firearm compatibility; do not automatically merge calibers.

## Canonical manufacturer and caliber rename — approved 2026-10-23; verified 2026-10-26

- Use a v0.1.5-dev.9 admin-only workflow to correct canonical
  manufacturer and caliber display names. Keep each record's UUID stable so
  firearms, accessories, ammunition products and inventory remain attached.
- On a successful rename, preserve the former primary name as an alias in the
  same atomic operation. If the new primary is already an alias of that same
  record, promote it and remove the duplicate alias. Leave other records and
  aliases untouched.
- Reject conflicts with another canonical record or another record's alias;
  record the acting administrator and prior/new primary names. Caliber names may
  be corrected only after an administrator confirms they refer to the same
  designation. Similar spellings, dimensions or possible firearm compatibility
  are not evidence of equivalence.
- The dev.9 implementation keeps alias history separate from canonical-name
  history. A shared reference-name audit table stores reference type/UUID, actor,
  old name, new name and timestamp. Catalog advisory locks serialize rename,
  alias creation/removal and canonical creation conflict checks. Revision
  `480378f66895` is applied in development. The owner confirmed browser
  acceptance, including portrait layout, on 2026-10-26.

## Merge polish decisions — 2026-10-13

Source: [merge polish task](../instructions/ammunition-merge-polish.md).

- Separate confirmed operation success from navigation success. The former catch
  combined fetch, JSON parsing and redirect exceptions, making failures ambiguous.
- Use a server-generated destination URL, validated against the reviewed
  destination and current origin. Do not add another notification framework.
- Uncertain requests cannot be retried from the same form. Offer read-only record
  checks because a network error/timeout may occur after the commit.
- Use compact confirmation with live quantities, explicit irreversible/archive
  language, a non-mutating Cancel action and accessible identifier details.
- Derive expenditure display text only from a unique direct Shooting Log link.
  Keep original notes/audits untouched. Newly created expenditures store the
  corresponding activity-aware note; unrelated transaction categories are unchanged.

## v0.1.3 final-polish decisions — 2026-10-13

- Keep UTC/TIMESTAMPTZ and request-time announcement visibility. Convert local
  wall-clock inputs with Python `zoneinfo`; no scheduler, data migration or fixed
  Central offset. Add the small `tzdata` runtime fallback for portable IANA data.
- Use one server conversion implementation for form previews and actual saves.
  The stateless preview route has server admin authorization and CSRF protection.
  Continue accepting the existing explicit-offset API format.
- Reject DST gaps. Require earlier/later selection for repeated times on new or
  edited wall-clock values. Existing instants already identify their occurrence;
  preselect it on edit. Preserve exact microseconds on unchanged saves even though
  native datetime-local inputs only display millisecond precision.
- A timezone change preserves a resolved instant, rather than silently changing
  publication time; edit the date/time to reschedule. Default each form to browser
  IANA timezone, falling back to UTC; do not persist preferences this release.
  Management list columns remain UTC-labeled. Unsupported zones produce an error.
- Reuse record-link styles for merge history, including visited/focus states;
  show UUIDs as secondary metadata. No merge/accounting policy changes.

These choices are implemented in the development working tree, not evidence of
migration application, container deployment or release acceptance.

## Notification inbox and history retention — 2026-10-17

- The authenticated bell dropdown contains unread items only. Marking a notice
  read removes it from the bell immediately; it remains available in the
  recipient's history until severity-based cleanup.
- Retain error history for 90 days, warnings for 30 days, and informational or
  success notices for 7 days, measured from the latest event update. Unresolved
  errors and warnings are retained until resolved. A successful backup resolves
  earlier backup-failure incidents; successful cleanup already resolves cleanup
  warnings.
- Do not delete a notification while its email delivery is pending or retrying.
  Read/unread status does not extend the history retention period.

This decision is implemented in the development working tree; runtime deployment
and browser acceptance remain separate.

## Backup schema tracking and local schedule timezone — 2026-10-21

- Derive supported Alembic schema identity from every migration head present in
  the running application's migration tree. Compare the live DB revision set to
  those heads and record the same sorted set in each archive manifest. Do not
  keep a manually maintained migration ID in backup/restore code.
- Keep the application-version match for restore preflight; automatic migration
  of archives from older application versions is outside this change.
- Let administrators choose from a North America plus UTC timezone list by
  default, while retaining an all-IANA-zones option. Persist the zone identifier
  with local hour/minute, and persist the calculated next occurrence in UTC.
  This keeps a daily wall-clock schedule aligned to the operator's familiar
  timezone through daylight-saving changes without excluding other regions.
- On a spring-forward gap, run at the first valid local minute after the chosen
  time. On a fall-back fold, run once at the first occurrence to prevent duplicate
  backups.

Implemented and rebuilt in development on 2026-10-21; browser acceptance and a
successful backup were confirmed by the owner.

## Date/time and Changelog decisions — 2026-10-14

- Use a shared vanilla-JavaScript calendar instead of Safari/native date/time UI.
  Date text input remains available, with direct month/year navigation and native
  accessible select controls for 24-hour hours/minutes. No new dependency.
- Keep date-only values unchanged. Distinguish ordinary local timestamps (HH:mm),
  audit/clock seconds and UTC-labeled admin metadata. No database/schema change.
- Preserve exact unchanged announcement instants; an explicit calendar/time edit
  records minute precision. Keep repeated-time controls hidden unless ambiguous.
- Use structured JSON release notes, which the task permits as an alternative to
  Markdown. Plain strings rendered with Jinja escaping eliminate a Markdown HTML
  sanitization dependency. Support Added, Improvements, Bug fixes, Breaking changes
  and Important upgrade notes; unknown dates remain visibly unrecorded.
- Historical release dates derive from annotated tags: v0.1.0 (2026-09-24),
  v0.1.1 (2026-09-25), v0.1.2 (2026-09-26), and v0.1.3 (2026-10-15). The
  earlier undated v0.1.3 draft state was superseded by publication of commit
  `614d4694bc4a2dec02630c5d50d02fd4d77ea877`.

## Release management decisions — 2026-10-14

Stage A approved by the owner, with explicit requirements for tag reachability,
monotonic latest images, opt-in timer setup, failed-validation blocking and separate
GitHub/container milestones. Implemented common Python engine and thin Bash wrappers,
private-index candidate preparation, pinned retention refs, saved notes/runner and
locked recovery. Manual mode attempts a non-force remote main update; scheduled mode
publishes a dedicated candidate ref/tag without moving main. Local work/index/main
are preserved; operators must integrate candidate-only features through reviewed merges.

Keep structured Changelog JSON as the single maintained release-note source. Manual
and edited notes are preserved; Codex assistance is optional interactive editing,
never an approval or unattended dependency. User systemd timers require separately
enabled lingering and persistent credentials. No automatic host setup during this task.

Guard image aliases with serialized publication, semantic-version comparisons against
published releases and existing registry aliases, and fail-closed identity checks.
Retain exact SHA/digest verification before full success. No real release/deployment
is authorized by implementation approval. See RELEASE-WORKFLOW.md for residual risks.

## Validation-only release checks — 2026-10-14

Provide --validate-only as an independent manual CLI mode. Keep Git refs and the real index unchanged, allow selected untracked files, and never create release state. Cleanup failures must fail validation rather than be silently ignored.

## Bulk validation selection — 2026-10-14

--include-all-changes is restricted to manual --validate-only. Include changed tracked files and nonignored untracked files, using working-tree contents. Reject unsafe file types and sensitive filenames before selection approval.

## Reviewed bulk release preparation — 2026-10-14

The owner approved extending bulk selection beyond validation-only. This supersedes the initial restriction above. Bulk selection retains all exclusions and explicit approval; expected-tree mismatches stop preparation instead of substituting another source tree.

## v0.1.4 implementation — 2026-10-16

Use independent MIT-compatible implementation; requested Dispatcharr raw sources were inaccessible and no code was copied. Preserve login-time OIDC role evaluation, persisting its result for background recipients and rechecking local authority. Whole-instance backup downloads explicitly elevate Armory Admin to trusted recovery operator; update privacy wording accordingly. Keep catalogue/schedule outside DB restores; disable schedules and cancel historical pending mail after recovery. Use exact-version recovery compatibility until older paths are tested. GitHub Latest is promoted only by serialized verified publication when no newer stable version exists.

## Restore-initiated notices — 2026-10-17

- Admins may independently opt into an in-app warning, email, or both when a
  whole-instance restore is initiated. New preference columns default off; ordinary
  users cannot write or view these admin-only preferences.
- Snapshot opted-in admin UUIDs/channels into the persistent operations catalogue
  before PostgreSQL replacement. After restore or successful rollback, persist the
  notice to the resulting database only for recipients who remain administrators.
  The warning records initiation and links to Backup & Recovery; it does not claim
  that restoration succeeded. Its notification event is complete/resolved and thus
  follows the warning history-retention period.
- Queue email delivery only after the restore attempt, using the recovered database's
  SMTP settings. A restored configuration with email disabled cannot deliver mail.

Migration `a47c91e2d563` adds the two nullable-free Boolean preferences with false
defaults. It follows the current notification migration and does not change restore
or archive retention policy.

## Upstream image update notices — 2026-10-17

Poll the public upstream GHCR `latest` tag daily from the existing in-process
worker. Compare the image's OCI version label with the running application's
configured version; do not query GitHub release metadata, since a release may be
published before the mutable image alias is promoted. Emit one informational
admin-scoped notice per newer image version, with email through the existing
outbox when SMTP is enabled. Resolve stale notices after the running version
catches up or the latest image is no longer newer. The check is read-only and
must never update the installation. Registry/network failures do not create user
alerts and are retried on the next daily check. The request reveals the host's
network address to GHCR but sends no account or inventory data. No schema change
is needed; the existing `system_settings` table stores the last poll time.

## Ammunition lot alerts — v0.1.5-dev.5

Reuse the existing notification event, per-recipient, history and email outbox
systems. Per-user in-app and email ammunition channels both default off; each lot
independently stores disabled-by-default low-inventory and depleted triggers.
Low inventory is a downward crossing from at/above the positive threshold to
below it; depletion is a transition from positive quantity to zero. If both are
enabled for a direct transition to zero, emit only depletion. Evaluate the final
balance once per lot inside the inventory transaction, including a Shooting Log
create/edit, so rollback removes the associated alert and intermediate range
corrections do not generate false notifications. A private event has exactly one
recipient, its lot owner, and uses informational severity. The standard-user
Settings API accepts only ammunition channel fields; system notification
preferences remain admin-only in both rendering and server validation. Revision
`6ec8a2f145bd` adds the two user channel flags and three per-lot trigger fields;
the migration is applied in the development database. The owner confirmed
successful in-app and email browser acceptance for both alert types on
2026-10-20.

## v0.1.6 shared inventory read-only projection — 2026-11-04

Start shared inventory presentation with read-only access. Keep the recipient's
own records first and render each sharer's current records below in a collapsed,
separate owner group. Grants apply to current and future records until revoked.
Every shared list/detail request checks the accepted section grant and queries
records by the granted owner UUID; admin status adds no access. Existing RW grant
values still render read-only until shared writes are implemented.

Use fixed allowlisted fields rather than per-field permission controls. Firearms
show make/model/type/caliber/status; hide serial, purchase price and notes. A
firearm's recorded-round total is visible only with Shooting Log access.
Ammunition shows product/lot specifications and current balance, but not notes or
transaction history. Accessories show item/model/quantity and a same-owner linked
firearm, but not serial, locations or notes. Shooting Log shows date/activity,
firearm, ammunition and rounds, but not location, notes or free-text ammunition
descriptions. Accessories require Firearms RO; Shooting Log requires Firearms
and Ammunition RO. Shared log sessions with cross-owner firearm or ammunition
references are omitted. Mixed-owner range accounting and all shared write actions
remain deferred.

## Shotgun ammunition — v0.1.6-dev.3 implementation direction

- Use the existing shared `Caliber` reference for shotgun gauge; the form label
  reads “Caliber / Gauge” when Shotgun is selected.
- Store a required ammunition category on `AmmoProduct`. Existing products are
  classified as Rifle/Pistol by migration without changing their identity or
  inventory history.
- Keep rifle/pistol grain weight and projectile type separate from shotgun shell
  length, shot size, and shot type. Database and service validation reject
  cross-category specifications.
- Store shell length as a positive decimal number of inches with two decimal
  places. Shot size and shot type are normalized, bounded user-entered text; no
  shared shot-size/type catalog or payload-weight field is introduced.
- Shotgun specification fields can be unknown. The existing shared Caliber
  selection remains required. Manufacturer/product fields, acquisition ledger,
  lot alerts, sharing projection, and range usage continue to use existing
  relationships and owner-isolation rules.
- Duplicate suggestions and lot-merge compatibility include the ammunition
  category and its type-specific product specifications.

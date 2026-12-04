# Armory Ledger Roadmap

Originally reviewed 2026-10-12 against `1fc2edd`; v0.1.3 was subsequently published
from commit `614d469` on **October 15, 2026** (America/Chicago). This roadmap was
reconciled with that release on 2026-10-17. Development checkpoint ordering was
reviewed again on 2026-10-23 at `7bef059`.
Other roadmap items have no assigned release dates or version commitments. Existing behavior is documented in [architecture](ARCHITECTURE.md)
and [implementation status](IMPLEMENTATION_STATUS.md); open choices are in
[decisions](DECISIONS.md).

## Status labels

- **Requested task:** an existing project instruction specifies the work; it is
  still pending and requires its own implementation task.
- **Established boundary:** preserve a previously specified product constraint.
- **Proposed improvement:** requested for roadmap consideration, not approval
  of an implementation design or database change.
- **Deferred:** explicitly outside the current implemented scope.

## 1. Range ammunition filtering — implemented, development review pending

Source: [instructions/range-ammo-filter.md](../instructions/range-ammo-filter.md).
Implemented in the development working tree on 2026-10-12. UI and backend use
exact caliber-ID checks. No schema changes or migrations are needed.

Scope:

- Match `Firearm.caliber_id` to `AmmoProduct.caliber_id` using exact identifiers.
  Do not infer interchangeability from similar strings or aliases.
- Filter inventory independently within each firearm card and all its ammo rows.
- Refilter on firearm changes; preserve compatible selections and clear stale ones.
- Show an explanatory state for no selected firearm, unknown caliber, or no
  matching inventory. Do not fall back to the entire inventory list.
- Preserve owner isolation, displayed lot descriptions/numbers/balances,
  other/borrowed ammunition, and existing quantity validation.
- Enforce the same relationship rule server-side so manipulated requests fail.
- Preserve historical sessions. Unchanged historical firearm/source/lot/quantity
  entries remain valid; new or changed entries must match. Review this assumption
  during development testing.

Changed application files: `app/services/range_service.py`,
`app/templates/range/new.html`, and `app/static/js/range-form.js`. Existing
owner-scoped page queries suffice; the API router and database models are unchanged.

Completion evidence: ten service tests and six DOM tests pass, covering the nine
requested scenarios, backend rejection, ledger balances, and historical edits.
See [test setup](../tests/README.md). Manual browser and PostgreSQL verification
remain pending. No lot merging or compatibility database is part of this task.

## 2. Compatible ammunition lot merging — original proposal (superseded below)

Source: the documentation-establishment request explicitly asks for this roadmap
item. No merge implementation or approved schema design exists.

The current acquisition workflow creates a new logical lot every time. Product
identity, logical lot UUID, and manufacturer lot-number text must remain distinct.

Before coding, confirm:

- Same-owner requirement and exact product-compatibility criteria.
- Treatment of different, identical, and unknown manufacturer lot numbers.
- Which metadata survives: notes, acquisition dates, labels, destination identity.
- Whether source identities remain visible for provenance and historical links.
- How range usage and inventory transaction foreign keys remain valid.
- Atomicity, concurrency controls, audit attribution, and failure recovery.

Acceptance goals: conserve total balance; preserve transaction types, quantities,
dates, history and range references; prevent cross-user merges; make the operation
explicit and traceable. Never replace detailed history with only an opening
balance. A migration may be needed depending on the approved design; none is
specified or authorized here.

## 3. Firearm/ammunition compatibility review — proposed follow-up

The initial requested rule is exact caliber-ID equality. It is not a physical
safety certification and may not express every legitimate compatibility case.
Any broader mapping requires separate product/domain review and a defined source
of truth. Do not add automatic equivalences or a new compatibility database as
part of the range filter. Review the implemented historical-edit policy before
expanding compatibility semantics.

## 4. Reconciliation and auditing — proposed improvements

Prioritize evidence-driven fixes over a wholesale inventory redesign:

- Reproduce and address concurrent withdrawals exceeding an available balance.
- Verify edit corrections for removed rows, changed quantities, changed lots,
  and inventory/other transitions within one transaction.
- Review linkage between range usage, original expenditure and later adjustments.
- Clarify whether acquisition timestamps are editable and what audit guarantees
  users should expect.
- Review creation-event gaps and private-data retention before adding audit UI.
- Define quarantine/release and physical-versus-available inventory only if those
  workflows are requested; enum presence is not implementation.

Acceptance should include balance conservation, failure rollback, provenance,
and owner-isolation tests. Do not expose private audit JSON through admin pages.

## Supporting maintenance — proposed, separately scoped

- Expand the focused range regression tests and consider a CI test job separate from publishing.
- Fix the source-identified range edit heading, missing Settings destination,
  stale model export, and accessory constraint metadata mismatch.
- Reconcile README/schema-plan status with committed migrations.
- Review dependency pinning and query/pagination costs when needed.
- Review local release-script directory/environment targeting before using it;
  it combines testing, deployment-like operations and publishing.

## Deferred work and preserved boundaries

- No manufacturer ownership redesign. Manufacturers/calibers remain global;
  admin reference views stay read-only without an explicit future scope change.
- No purge implementation currently. Future inventory purge must remove private
  inventory audit history too, retain accounts/shared references, and record only
  a privacy-limited admin event. Self-purge is initially excluded.
- No admin inventory browsing, counts or valuation summaries.
- No announcement scheduler, polling or dismissal tracking.
- No currency conversion, valuation, depreciation or accounting features.
- Backup/restore tooling is mentioned as future work in README, not a completed
  or scheduled delivery. Maintenance/documents are not implemented workflows.

## Updating the roadmap

When work is approved, link the specification and record outstanding decisions.
Move an item to implemented status only with source and verification evidence;
update IMPLEMENTATION_STATUS and ARCHITECTURE together. A completed source change
does not by itself mean it is deployed or its database migration is applied.

## Backup schema tracking and timezone selection — v0.1.5-dev.7 verified

The v0.1.5 development source derives backup/restore compatibility from the
Alembic migration heads shipped with the application. Administrators choose the
automatic backup timezone from a North America and UTC list, with an all-zones
option; local daily time remains stable across DST, with a documented gap/fold
policy. Focused tests cover migration-head matching and both DST transitions; all
33 focused operations tests passed in an isolated test container. The development
rebuild is healthy on schema head `d2c87ab9415e`, and browser acceptance including
a successful backup was confirmed on 2026-10-21. No database migration is
introduced. Caliber alias management moves from dev.7 to dev.8; completed
checkpoint numbering is preserved.

## Caliber alias management — v0.1.5-dev.8 verified

The existing shared `CaliberAlias` model and resolver now have Armory Admin-only
add/remove management, conflict validation and actor-attributed history. Explicit
alias options resolve to the existing canonical caliber ID in firearm and
ammunition forms. Do not infer equivalence between distinct calibers, combine
records or rewrite inventory references. Revision `e8a1f3c0d64b` follows
`d2c87ab9415e` and is applied in the development database as its current head.
The development app is healthy, all 49 focused regression tests pass, and browser
acceptance was confirmed by the owner on 2026-10-23. This item was initially dev.7;
backup/timezone work completed as dev.7, so caliber aliases became dev.8 without
renumbering completed checkpoints.

## Canonical manufacturer and caliber renames — v0.1.5-dev.9 verified

Dev.9 adds an Armory Admin-only workflow to correct a canonical manufacturer or
caliber name without changing its UUID. A successful rename adds the previous
canonical name as an alias in the same transaction, so existing spellings
continue to resolve while forms and records show the corrected primary name.
This supports corrections such as `S&W` → `Smith & Wesson`, `223` → `.223`, and
`556` → `5.56` when an administrator has confirmed the designation is truly
equivalent.

Reject a new canonical name that conflicts with another canonical record or an
alias belonging to another record. If the proposed name is already an alias of
the same record, promote it by removing that alias while preserving the prior
canonical name as the new alias. Keep the operation atomic, admin-authorized,
CSRF-protected and actor-audited. Do not merge records, alter UUIDs, or infer
caliber equivalence from similar strings, shared dimensions, or firearm
compatibility. The implementation uses separate actor-attributed canonical-name
history and alias history, with catalog advisory locks for conflict checks.
Migration `480378f66895` follows `e8a1f3c0d64b` and is applied in the
development database. Service, route, UI, and synthetic migration tests pass;
the owner confirmed browser acceptance on 2026-10-26. This checkpoint is
complete.

Implementation status and automated verification are tracked in
[IMPLEMENTATION_STATUS](IMPLEMENTATION_STATUS.md).

## Admin mobile layout review — future proposal

The current narrow-screen admin tables remain usable through horizontal
scrolling, but this is an interim layout. Review the admin pages together and
consider responsive card/list presentations that avoid wide tables on phones.
The request currently applies to the admin area only. A separate mobile site is
an option to evaluate, not an approved architectural direction. Keep desktop
presentation and data access behavior unchanged unless a later task defines a
broader scope.

## Shooting Log and recorded firearm rounds — implemented, review pending

The [shooting-log task](../instructions/shooting-log-activity-types.md) is
implemented in the development working tree as of 2026-10-12. Five activity types
reuse existing range sessions; firearm history and totals include all types and
external ammunition. Caliber filtering and accounting are preserved.

Before accepting for development runtime use, review migration `82c1f947ad30`,
apply it through the separately authorized development workflow, and browser-test
new/old records, multiple firearms, borrowed ammunition, type-only edits and totals.
The current application version was not changed; v0.1.3 is not declared complete.

Future hunting/training/incident modules remain proposals. They may reference
existing shooting record UUIDs rather than re-recording ammunition expenditure;
access control, retention and specialized fields need separate design approval.
No lot merger, estimated historical count, cached count or new deletion workflow
is included in this task.

## Lot merging — implemented, development and PostgreSQL review pending

The [lot-merging task](../instructions/ammunition-lot-merging.md) now has source,
migration, service/ASGI/DOM tests and documentation. The implemented policy and
accounting design are recorded in ARCHITECTURE and DECISIONS; these supersede
section 2's original proposed design questions.

Before deployment, review the migration and run it through the separately
approved development workflow, exercise the browser confirmation/archive/history,
and run the opt-in concurrency suite against explicitly authorized disposable
PostgreSQL. Reversal/restoration and historical usage correction after a merge
remain deferred. No automatic acquisition grouping, partial merge, or rewrite of
old Shooting Log records is introduced. This does not complete v0.1.3.

## Merge polish — implemented, browser review pending

The [merge polish task](../instructions/ammunition-merge-polish.md) adds compact
confirmation and destination navigation, safe uncertain-outcome handling, and
activity-aware expenditure descriptions using direct historical relationships.
Accounting and audits are preserved; no additional migration is required.

Development browser checks should confirm review quantities, Cancel behavior,
Proceed with Merger redirect, destination history/source link, and activity-type
edits reflected in ledger descriptions without another deduction. Use browser
console/network evidence if the originally reported success-warning recurs; its
exact runtime trigger has not been reproduced from available evidence. This does
not complete the release or supersede pending PostgreSQL concurrency verification.

## v0.1.3 final polish — included in the October 15, 2026 release

The final planned feature work now includes styled merge-history record links
and IANA-zone announcement scheduling with UTC previews and explicit DST handling.
No new schema migration was needed. These changes are included in published v0.1.3.

The [v0.1.3 release-testing checklist](V0.1.3-RELEASE-TESTING.md) is retained as a
record of the release acceptance process. This reconciliation adds no new test
evidence.

## Final date/time and Changelog polish — included in published v0.1.3

The [date/time task](../instructions/date-time-standardization-changelog.md) adds
shared historical-date calendars, explicit 24-hour entry/display, conditional DST
occurrence controls and public repository-managed release notes. This supersedes
reliance on native date/time pickers. No new migration or dependency is introduced.

The changelog records v0.1.3 as published on October 15, 2026. The checklist remains
available for historical reference; this update does not claim additional browser
testing.

## v0.1.3 release — October 15, 2026

The owner approved October 15, 2026 as the target date, and v0.1.3 was published
from commit `614d4694bc4a2dec02630c5d50d02fd4d77ea877`. Its release tag remains
reachable; this does not imply that production was deployed.

## Release workflow — implemented; v0.1.3 published

The approved [release workflow task](../instructions/release-workflow.md) now has
manual/scheduled wrappers, shared validation/notes/publication/recovery, immutable
candidate retention, systemd user units and guarded container alias promotion were
used for the published v0.1.3 release. Host setup, credentials and authorized
end-to-end validation remain release-specific checks for future versions. Follow
[RELEASE-WORKFLOW.md](RELEASE-WORKFLOW.md); publication and deployment remain
separate milestones.

## Upstream image update notices — implemented, development acceptance pending

The in-process worker checks the public upstream GHCR `latest` tag daily and
compares the image's OCI version label with the running app version. Newer tags
create deduplicated informational notices for administrators; notification email
uses the existing mail outbox when enabled. No image is pulled automatically and
no new migration or service is added. Verify daily scheduling, GHCR availability,
notification deduplication/resolution and admin-only visibility in development.

## v0.1.4 implementation — 2026-10-16

v0.1.4 implements Backup & Recovery, health, system email and live notifications.
v0.1.5 development has completed dev.1, the scheduled-release status command;
dev.2, duplicate ammunition lot suggestions; and dev.3, manufacturer grouping
and depleted-lot presentation. Dev.4 adds the installation experience and
`get-started.sh`, plus README/configuration documentation. The pending
ammunition-notification and admin-preference work is renumbered to dev.5; its
existing implementation and acceptance criteria are preserved. The owner
confirmed in-app and email notification browser acceptance on 2026-10-20, so
dev.5 is verified. The proposed enhanced-merge checkpoint was reviewed on
2026-10-20 and is unnecessary: zero-round lots retain their existing records and
history, and can be merged after ammunition is added. Existing merge behavior and
schema remain unchanged. Manufacturer alias management is implemented in the
development working tree as dev.6: admins can add/remove lookup aliases,
which resolve to the unchanged canonical manufacturer. Its migration and
focused tests are applied/verified in development.
The owner confirmed browser acceptance on 2026-10-20. Caliber alias management
was initially planned as dev.7 and is now dev.8 after backup/timezone work took
the next completed checkpoint; it must also be admin-only.
These assignments do not alter completed commits or their numbering.
On 2026-10-27, the owner changed the planned order: **v0.1.6 is inventory
sharing**, and **v0.1.7 is user-to-user inventory transfers and transfer-request
notifications**. The owner then approved email invitations with recipient
acceptance and began v0.1.6 development.

### v0.1.6-dev.1 — per-section sharing invitation foundation complete

The owner clarified on 2026-10-27 that sharing must be granular by application
section, with **no access, read-only (RO), or read-write (RW)** selected per
section. RO permits viewing but not recording activity against that owner's
records. RW is required to log against a shared firearm or consume shared
ammunition. These are independent directional grants. Firearms, Ammunition,
Accessories, and Shooting Log are separate sections; the owner explicitly chose
Shooting Log as its own access section. The recipient must sign in with the
invited email and accept before a grant is active. Existing users receive an
in-app invitation if SMTP is unavailable; email is an additional channel when
configured. SMTP is needed to notify someone who does not yet have an account.
Firearms and Ammunition are the base grants. Any Accessories access requires at
least Read-only Firearms access. Any Shooting Log access requires at least
Read-only access to both Firearms and Ammunition. Read-write Shooting Log access
additionally requires Read-write access to both. The sharing form disables
ineligible options, and the server must enforce these dependencies. Supporting
a session with the owner's firearm and borrowed ammunition can be considered
later.

The dev.1 implementation adds pending invitations, per-section grants, recipient
accept/decline, owner permission edits and revocation, audit events, and
email/in-app invitation notices. Invitations can be addressed to a person who
has not logged into this installation yet; the UUID is bound only when exactly
one authenticated Armory User has the matching email. Existing users receive
in-app invitations without SMTP; email is needed to notify addresses without an
account. The owner confirmed the invitation flow and advanced development to
dev.2. The foundation itself does not expose inventory; shared views are the
dev.2 scope.

The owner described this mixed-owner case on 2026-10-27: B has RW access to A's
inventory, logs a session against A's firearm using B's ammo, and A sees a
borrowed-ammo entry attributed to B without access to B's lot or inventory. A
sees only the firearm, activity, date, rounds, and “borrowed from B”; do not
show location, session notes, or B's ammo details. That borrowed presentation
stays redacted even if A independently has access to B's inventory; sharing is
not implicitly reciprocal. B's own ammo balance should still be accounted for
and audited. The corresponding case is also defined: if A's ammo is used with
B's firearm, A sees only activity, date, rounds, and “used by B” in A's ammo
history, without B's firearm, location, notes, or private Shooting Log.

Today the service requires a session, every firearm and every ammunition lot to
have the same owner. Its existing Other / Borrowed ammunition path has no linked
inventory transaction, so it cannot represent borrowed display plus actual
owner-side balance deduction as-is. The new design must separate the full
Shooting Log entry from each inventory owner's accounting event and enforce
owner-scoped queries on both. Preserve the established boundary that
administrators do not gain private-inventory access. Grants must be
owner-controlled and revocable. For the RO slice, access applies to current and
future records, and the allowed/hidden fields are listed under dev.2. Still to
define before RW or mixed-owner activity: exact RW boundaries for deletion,
corrections and lot merging, and the cross-owner Shooting Log attribution and
accounting schema.

### v0.1.6-dev.2 — read-only sharing and related fixes verified (2026-11-04)

Show each sharer's records in a separate, collapsed group below the current
user's own records on Firearms, Ammunition, Accessories, and Shooting Log pages.
Accepted section grants are evaluated on each request and every shared detail
route checks the grant again. A revoked grant blocks later requests. Shared
records remain read-only in this slice, including grants stored as RW; write
actions and mixed-owner range activity remain future work. Section access applies
to the owner's current records and records added while the accepted grant stays
active.

Use an explicit read projection rather than the owner's full detail templates.
Firearm views show make, model, type, caliber, and status; hide serial number,
purchase price, and owner notes. Recorded round totals appear only when Shooting
Log access is also granted. Ammunition views show product and lot specifications
and current balance; hide owner notes and transaction history. Accessory views
show item, model, quantity, and a same-owner linked firearm; hide serial number,
locations, and owner notes. Shooting Log views show date, activity, firearm,
ammunition, and rounds, while hiding location, session notes, firearm notes, and
free-text borrowed-ammunition descriptions. A log entry is excluded from shared
views if its firearm or inventory-ammunition reference does not belong to the log
owner. Shooting Log access requires read access to both Firearms and Ammunition;
Accessories access requires Firearms read access. These dependencies are enforced
server-side as well as in the grant editor.

Shared page lists do not add those records to the recipient's own inventory,
search results, totals, or mutation forms. Shared links use separate routes and
owner-scoped queries; ordinary owner detail/edit routes remain owner-only. Admin
status grants no access. No schema migration is required because dev.1 already
stores section grants. The owner confirmed browser acceptance on 2026-11-04. The
51 operations, sharing-service, and Shooting Log/page tests pass in an isolated
disposable container. The owner also confirmed the sharing pages in the browser.

This checkpoint includes three accompanying updates: backup filenames now
include the UUID, UTC creation timestamp, and application version while existing
UUID-only archives remain accessible; ammunition manufacturer creation includes
an editable spelling review; and update-available emails preserve an absolute
release-notes URL. The owner confirmed the spelling review and new backup name.
The checkpoint is complete.

### v0.1.6-dev.3 — shotgun ammunition support (complete)

The owner wants shotgun ammunition support included in v0.1.6 without interrupting
the current sharing work. Keep the existing rifle/pistol ammunition form as the
default and offer an explicit ammunition category choice. Choosing Shotgun should
show shotgun specifications such as shell length, shot size, and shot type;
choosing Rifle/Pistol should retain the current caliber, grain-weight, and
projectile-type fields. Manufacturer, product/SKU, lot number, acquisition date,
quantity, notes, and lot-level notifications remain shared inventory data where
applicable.

The owner confirmed that shotgun gauge reuses the shared Caliber dropdown and
reference. Manufacturer search now surfaces canonical-name and alias prefix
matches from short input. The implementation stores ammunition category
(`rifle_pistol` or `shotgun`) and keeps type-specific product specifications
separate. Shotgun shell length is a positive decimal value in inches (up to two
decimal places); shot size and shot type are user-entered text. No payload-weight
field is included in this slice. Shell length, shot size, and shot type may remain
unknown; the shared Caliber/Gauge selection stays required, like the current
caliber field.

The migration defaults every existing product to Rifle/Pistol without changing
product IDs, lots, transactions, audit history, or lot notification settings.
Request validation, service validation, and named database constraints prevent
cross-category specification fields. Duplicate-lot suggestions and merge
compatibility include category and the relevant product specifications; range
selection continues to filter by the shared caliber/gauge ID and displays the
correct type-specific details. Existing inventory accounting is preserved.

The owner confirmed browser acceptance for shotgun creation, same-caliber
Shooting Log selection, and manufacturer matching after typing two characters
on 2026-11-05. The feature checkpoint is complete as
`bd49ad24b2f4d11adf8674dbebe461d72b977c42`.

### v0.1.7 development sequence

On 2026-11-09, the owner assigned accessory improvements and transfer workflows
to v0.1.7. On 2026-11-11, the owner also assigned user-selectable backgrounds to
this release. This carries forward the existing user-to-user inventory transfer
and transfer-request notification work, and adds firearm accessory acquisition,
compatibility, bundle handling, and visual customization. The owner confirmed
the following checkpoint order on 2026-11-27: Dev.1 backgrounds (complete),
Dev.2 included accessories during firearm entry, Dev.3 firearm transfers, and
Dev.4 help guide and optional tour. Dev.2's inclusion-provenance model and
owner-validation rules are implemented and browser-accepted. The transfer
migration was applied in development, and the owner accepted Dev.3 after the
rebuild and return-transfer scenario on 2026-11-29. Dev.4 is next.

#### v0.1.7-dev.2 — Add included accessories while adding firearms (owner-accepted)

When creating a firearm, allow the owner to add accessories supplied with it as
separate accessory records. Make the same workflow available when editing a
firearm, with clear controls to add records without duplicating existing ones.
Accessory records remain ordinary owner-owned inventory and appear on the
Accessories page. Record which firearm they were included with, and present that
provenance there.

Rename the Accessories form's **Current Location** label to **Current Status**.
Retain the existing choices for not recorded, installed on a firearm, and stored
at a location, and add **Included with firearm** with a firearm selector. Source
implementation records inclusion separately from current installation and
storage, so an accessory may later be stored or installed without losing its
acquisition history. Both create/edit entry paths create separate accessory
records with independent manufacturer, model, and serial-number fields, plus a
quantity field. Duplicate detection uses the accessory's full identity rather
than name alone. Migration `7d21b4a6c903` is applied in development. The owner
confirmed browser acceptance on 2026-11-27. Firearm details list included and
installed items, accessory details link to the associated firearm, and
included-only accessories show their included firearm in Current Status. A
follow-up public-page theme refresh was confirmed by the owner: signed-in
About/Privacy and Changelog use the saved theme, and signed-out views use
Standard. Dev.2 is complete by owner acceptance.

#### v0.1.7-dev.3 — Firearm transfer (owner-accepted)

Implement owner-controlled transfers of firearms, ammunition, and accessories
to an existing Armory Ledger account. The sender selects records, enters an
email address or exact display name, and sends a request for explicit recipient
acceptance. An unknown account cannot accept; this workflow does not provision
OIDC accounts or send invitations. Pending requests do not change inventory;
acceptance rechecks ownership, firearm/accessory state, and available ammo, then
commits source and recipient records, ledger entries, notifications and audits
as one transaction. Recipients can decline; senders can cancel pending requests.

Each transfer item has a USD price. $0.00 means given/transferred and any value
above $0.00 means sold. Firearms and accessories use a total price per selected
record/quantity. Ammo supports a total for the selected rounds or a per-round
price; show the effective per-round amount when a total is entered. Show a
running bundle total. Ammo balances are debited with the existing Sold/Given
ledger transaction types and new recipient lots receive matching Acquired
history. Accessory quantities are splittable: the sender keeps any untransferred
quantity, with ownership status preserved. The recipient receives only the
selected amount.

When a firearm is selected, the sender may include any accessory explicitly;
included-with or installed links help identify the association, but compatibility
alone does not move an accessory. Transferred accessories link to the recipient's
firearm only when both are in the accepted bundle. Accessories retained by the
sender are detached from a firearm that moves. Transfer records are separate
owner-scoped copies. The recipient firearm starts with the lifetime recorded
round count from the sender; old Shooting Log events remain in the sender's
account, while new range records belong to the recipient. Source notes are
excluded by default; the sender can opt to include them and add a transfer
message. Transfer notifications are in-app for existing accounts even if SMTP is
disabled; email is additional when configured.

Owner direction on 2026-11-28: Dashboard firearm totals include only records
whose current status is `owned`; sold, transferred, decommissioned, and other
non-owned statuses are excluded. If an accepted transfer returns a firearm to
a prior owner, follow the exact transfer-item UUID lineage and reactivate that
owner's earlier firearm record instead of creating a duplicate. Preserve its
UUID and local history, update the current acquisition date and purchase price,
carry forward the greatest known lifetime round total without double-counting,
and show transfer-out/transfer-in history on the firearm detail page. Do not
match firearms by editable fields such as model or serial number.

Preserve the existing read-only sharing boundary: transfers create new
recipient-owned records and never grant continuing access to the sender's
inventory. Audit both sides without exposing either user's unrelated records.
The migration uses exact Decimal/Numeric prices and refuses a downgrade that
would erase transfer, inherited-round, or new accessory/ammo purchase-price
data. Automated tests cover pending/no-mutation, accept/decline/cancel, sale
versus gift, partial accessories, firearm lifetime rounds, ammunition
conservation, rollback, stale requests and owner isolation. Dev.3 was
owner-accepted on 2026-11-29 after the migration, focused regression checks,
return-transfer scenario, and development browser review.

#### Accessory compatibility design (supports Dev.2/Dev.3)

Today an accessory can be linked to one firearm as installed, or given a storage
location; it cannot represent compatibility with several firearms independently
of installation or storage. The v0.1.7 plan is to extend firearm acquisition and
transfer flows to account for accessories supplied with or compatible with a
firearm.

Planned behavior:

- A hard case may be tracked when useful; routine items such as cleaning brushes
  need not be recorded.
- Track compatibility as a relationship to one or more firearm records. For
  example, one magazine can be compatible with both a Bushmaster M4 and an
  AD15. Compatibility must not imply that an accessory is installed on a
  firearm.
- Rework accessory assignment/presentation so physical storage or installation
  and firearm compatibility are represented separately. The current
  Installed-on-firearm / Stored-at-location choice does not cover magazines and
  holsters well.
- When a firearm is transferred or marked sold, allow the owner to explicitly
  select compatible accessories to transfer or mark sold with it. Compatibility
  alone must not move an accessory; accessories the owner keeps remain in their
  inventory.

Before implementation, define how compatibility and “included with” provenance
are stored and displayed, how quantities can be split between transfer and
retention, and how sale/transfer events preserve ownership, audit history, and
inventory history atomically. Define transfer acceptance, cancellation, and the
relationship to existing sharing grants. This work does not specify shared write
access or alter v0.1.6 read-only sharing.

#### User-selectable backgrounds — v0.1.7-dev.1 complete by owner acceptance

The selected design and confirmation state are stored per user. Existing users
see Standard until they confirm a choice in a one-time dashboard dialog;
signed-out pages retain Standard. Settings has Background, Notifications, and
Inventory Sharing navigation. The picker supports preview/save, a Powder-stained
canvas texture with soot, punctures, and scorch marks plus darker
Dashboard/Settings cards, and a static optimized fabric image for Freedom.
Revisions `c8149f20a67b` and `9a8f30d1c2e7` are applied in the development
database. The owner confirmed the Powder-stained canvas in the browser after the
background CSS fix and development rebuild on 2026-11-27. A desktop-only Freedom
navigation contrast adjustment is included in the current development image;
direct visual confirmation of that last minor adjustment remains pending.

The owner selected a per-user choice between three static background options:

- **Standard:** keep the existing canvas background and colors as they are.
- **Powder-stained:** use a deeper, darker canvas palette inspired by powder
  stains.
- **Freedom:** use a static, realistic U.S. flag rendered as textured canvas and
  shaped as if it is blowing in the wind. It should not look like a flat CSS
  block flag and should not animate.

The visual reference is a close view of sewn flag fabric: visible stitching,
deep natural folds, soft highlights and shadows, and dark navy, ivory, and rich
red cloth. Use that photographic fabric treatment as the art direction for the
Freedom option, and ensure text, controls, and focus indicators remain legible
on all three backgrounds.

#### v0.1.7-dev.4 — In-app help guide and optional tour

On 2026-11-25, the owner requested a first-use guide for people who are new to
an installation. Provide a concise, task-focused Help & Getting Started guide
that remains available after onboarding, plus a short optional tour that
introduces the main navigation and where common tasks begin. The tour should be
skippable and replayable, and must not block normal use.

Suggested guide steps include adding a firearm, adding ammunition, recording a
range session, and optionally managing accessories or accepting an inventory
share. Keep help text generic to any self-hosted installation. Show
administrator-only guidance only to administrators, and do not use seeded or
other users' inventory records as examples.

The owner confirmed on 2026-11-29 that the self-paced guide comes first and
reviewed it before tour implementation. The guide is authenticated and
reachable from the user menu, mobile navigation, and footer. Its screenshots use
synthetic demonstration data in a disposable test installation, with the sample
display name “Al Capone”; no application user's records are used. The guide is
available at any time. The short interactive tour is user-launched and
replayable, uses the current authenticated session, and is read-only. It visits
Dashboard, Firearms, Ammunition, Accessories, and Shooting Log. Inventory pages
use the user's normal accepted-sharing permissions; the tour does not open
shared-owner sections or navigate to shared detail pages. The tour has no
sharing or admin steps. It is skippable and non-blocking; no per-user completion
or dismissal state is stored. The owner accepted Dev.4 after desktop and mobile
browser review on 2026-11-29.

Firearm maintenance notifications have no assigned release. Live identity-provider
revocation integration and multi-host operational coordination are not
implemented.

### v0.1.8 development sequence

The owner confirmed that all planned v0.1.8 development work is complete:
Dev.1 Admin mobile layout, Dev.2 accessory compatibility, Dev.3 Dashboard
quotations, and Dev.4 the Authentik invitation plugin. The accepted source is
committed on `develop/v0.1.8`; this closes development scope and does not claim
that v0.1.8 has been published.

On 2026-11-30, the owner selected responsive mobile layouts for Admin pages
containing tables, accessory compatibility, and a reusable Admin Plugins area
with an optional Authentik Invitation integration as candidate areas for v0.1.8.
Admin mobile layout cleanup is Dev.1.
Backup & Recovery and Email layouts are explicitly out of scope because they
already fit mobile screens. Desktop table presentations remain unchanged.

#### v0.1.8-dev.1 — Admin mobile layout cleanup (complete 2026-11-30)

On mobile, replace squeezed or horizontally scrolling data tables with readable
stacked cards on Users, Manufacturers, Calibers, Announcements, and manufacturer
and caliber alias/history pages. The Users list keeps each display name visible
and places email, internal UUID, first-seen time, and last-login time inside a
per-user disclosure. Desktop retains the existing full table. Preserve the
existing admin identity-only privacy boundary: never add inventory fields,
counts, or inventory-derived information. Backup & Recovery and Email pages are
not part of this checkpoint. Phone portrait and desktop behavior were reviewed;
the owner accepted the mobile layout on 2026-11-30. Static asset URLs now use
the application version without manually maintained suffixes. The development
rebuild helper supports an optional Cloudflare purge scoped to the configured
host's `/static/` prefix; its host-only API configuration is not yet supplied.

#### v0.1.8-dev.4 — Admin Plugins and Authentik Invitation integration (complete 2026-12-03)

The Plugins area is intended to host optional integrations that may be added in
future releases. The first Authentik integration is limited to creating and
sending enrollment invitations. OIDC sign-in configuration remains in the
deployment environment, and this integration does not manage identities,
groups, roles, or permissions. Installations using other OIDC providers must
continue to work with the plugin disabled. Authentik base URL, service-account
API token, and enrollment flow UUID are configured in the Admin UI; the token is
encrypted in the existing system settings row using `ARMORY_SECRET_KEY`. It
targets Authentik API v3 and uses only invitation create/send operations.
Operators must verify the narrow permissions available in their Authentik
version and configure Authentik email plus an invitation-enabled enrollment
flow. Invitations are single-use, email-prefilled, and expire after seven days.
No schema migration was required. Eleven focused tests pass, the development app
was rebuilt and reported healthy, and the owner confirmed the invitation email
arrived. The checkpoint is complete by owner acceptance.

#### v0.1.8-dev.2 — Accessory compatibility (complete 2026-11-30)

Store owner-scoped many-to-many compatibility links between accessory records
and firearms. Manage links on accessory create/edit forms, with searchable
multi-select choices limited to the current owner's firearms. Keep compatibility
separate from current installed/stored placement and `included with` acquisition
provenance. Show collapsed compatibility sections on accessory and firearm
details. Firearm details summarize distinct accessory records and total items
(for example, `6 records · 21 items`); expanded rows show each record once and
its quantity. Compatibility must not install an accessory or automatically
include it in a transfer. Shared detail pages show linked records only when the
recipient has the matching accepted section grant. Preserve transfer ownership,
history, and quantity-splitting behavior.

The owner accepted the design and browser-tested the implementation on
2026-11-30. Links remain with the source owner's records and are not copied to
recipients on transfer; recipients can create links to their own firearm
records. Migration `b784130f7a7f` is applied in the development database. Eight
focused compatibility tests and fourteen transfer regression tests passed in
disposable, network-isolated test containers; the dev stack was rebuilt and
reported healthy. The extra magazine needed to make the described four-magazine
return possible was modeled as acquired by B during the month.

#### v0.1.8-dev.3 — Liberty & Legacy dashboard quotations (complete 2026-12-03)

Add global, administrator-managed quotations to the Dashboard, with individual
account preferences for automatic 60-second rotation, a random selection on
each Dashboard load, or no display. Desktop places the transparent quotation
alongside the existing hero; narrow layouts place it after the inventory summary
cards. Rotation avoids immediate repeats, pauses while the tab is hidden, and
respects reduced motion. Administration adds a Quotes tab immediately after
Email. One schema migration adds the quote table, initial content, and per-user
preference. Seven focused backend tests pass; JavaScript behavior tests are
authored but were not run because `jsdom` is unavailable on the host. Migration
`c3d91a6f2e40` is applied to the development database, and the rebuilt app is
healthy. The owner accepted browser behavior and the follow-up Quotes admin
layout on 2026-12-03.

### v0.1.9 preplan — User account deletion and delegated platform invitations

The owner selected local account deletion/private-data purge and delegated
platform invitations for v0.1.9 planning. Neither feature is implemented.

For account deletion, OIDC access remains a manual operation in the configured
identity provider. Armory Ledger deletion must require a successful
whole-instance backup first and cancel if backup creation fails. The operation
will remove the local account, its private inventory and private inventory audit
history, and sharing links to/from that account while preserving shares between
other users. A retained transfer history shown to another account must display
a source-name snapshot rather than depend on the deleted user's live account
record. Self-purge is excluded. Before implementation, review foreign-key and
cascade behavior, transaction boundaries, backup recovery, transfer lineage,
administrative audit privacy, and the confirmation flow.

Platform invitations are distinct from inventory-sharing invitations. Admins
will control which users may earn credits and invite, set a per-user maximum
credit balance, grant a one-time credit, and clear available credits. The plan
is one monthly credit up to that user's maximum, with unused balance carried
only within the cap. Admins may invite without credits. The Users detail view
will show an invitation count attributed to each sender; count only requests
Authentik accepted for email sending, not actual delivery or completed
enrollment. User credits are reserved safely around Authentik API calls so
uncertain outcomes cannot produce duplicate invitations or free retries.
Delegated invitations require the optional Authentik plugin; they do not manage
OIDC accounts, groups, roles, or permissions. Sharing invitations do not consume
platform invite credits.

Exporting a user's own data as a ZIP of CSV files was discussed separately but
is not assigned to this v0.1.9 preplan. Schema changes, invitation-history
retention, API timeout/idempotency handling, and the exact admin audit fields
remain to be reviewed before implementation.

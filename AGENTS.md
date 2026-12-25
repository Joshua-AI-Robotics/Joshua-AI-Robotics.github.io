# Joshua public website

Preserve the AI-to-hardware visual direction, Joshua logo and About Us content.
Start Project with its introduction. Keep the integration catalog
last within Project, after the GitHub links. Introduce its counts
with a divider, the visible “Integrated Hardware & Software” heading and a short explanation
of what is counted. There is no separate Integrations tab. Show two large counts together, one search
field, and linked results with their type and status. Search covers hardware,
device software, discovered candidates and other catalog records. Counts remain
independent of the search query. Keep source links labeled with directories.

## Catalog ownership and device additions

Joshua's `docs/hardware_catalog/<id>.json` owns each device's identity,
implementation status and validation history. A device integration must add or
update that single file in the same Joshua change. Keep candidate, integrated,
unsupported and retired statuses accurate. Integrated means implemented, validated under Joshua, and reviewed for a recorded scope. The website consumes the core qualification policy and evidence status;
do not copy test outcomes, validator identities or operating procedures here.

The [generator](scripts/update_integrations.py) imports every committed device
file, including newly added IDs outside the initial vendor discovery list. A new
device needs no website entry or manual count edit. Existing `catalog_id` values
handle legacy aliases. Review identity collisions rather than guessing a match.

[integration-targets.json](data/integration-targets.json) owns the dated discovery
scope, manufacturer sources and device-software mappings. Preserve meaningful
model/interface variants while deduplicating marketing aliases, protocol-only
versions, bundles and passive accessories. Explicit `coverage_exclusions` keep
generic families searchable without counting them again alongside exact models.
New catalog devices normally join the denominator automatically. Explain any
coverage exclusion. The dated vendor list plus current catalog is a researched
scope, not a worldwide total.

Device software must directly capture sensor data, control devices, expose
hardware control interfaces, or implement device communication. The core records
in `docs/hardware_catalog/software/<id>.json` own software qualification. The
website merges matching legacy IDs and imports new records. Legacy
`joshua_source` mappings preserve candidate links, never positive status. Missing
qualification policy markers fail closed to Candidate for implementation-only
records. Until the qualification-policy snapshot is available, display pending counts, not zero. Do not guess integrations from arbitrary dependency names. Simulators, learning/AI frameworks,
planners and general data/debugging tools are outside this metric. Pybricks is a
bench-control tool; SOES is an opt-in firmware path.

## Generation and automatic publication

Generate a local snapshot from a committed Joshua checkout with the version 2
catalog:

```sh
python3 scripts/update_integrations.py --joshua-root ../Joshua --revision HEAD
python3 -m unittest discover -s scripts -p '*_test.py'
```

`js/integrations-data.js` is generated. Never hand-edit its entries, counts or
statuses. The frontend derives integrated counts from that snapshot; percentages and denominators are not shown in the UI.
Directory and record links stay pinned to its Joshua commit even though commit
hashes are not displayed in the UI. Catalog parsing here validates the consumed
metadata; Joshua's own catalog checks remain the validation authority.

[pages.yml](.github/workflows/pages.yml) checks out Joshua `develop`, regenerates
the catalog and publishes the static artifact on site pushes, manual dispatch,
and a six-hour schedule. PRs validate/package their committed Joshua snapshot
without deploying; published builds and scheduled refreshes use `develop`. Publish this
conservative website consumer before merging the core qualification-policy change
to avoid legacy software-source mappings temporarily overstating qualification. Failed builds
leave the previous deployment intact. No cross-repository write token is needed.
The schedule refreshes catalog changes after they reach `develop`; it is not an
instant cross-repository notification and GitHub may delay scheduled runs.

The workflow must be published on the site's default branch and Pages must use
GitHub Actions as its publishing source. Until Joshua's version 2 catalog reaches
`develop` (PR #160), the workflow regenerates from the reviewed commit pinned in
the site's snapshot and logs that bootstrap choice. It switches to `develop`
automatically once the schema exists there. Invalid catalogs or failed fetches
still fail the build; they do not publish fabricated empty counts. Source links
remain pinned to the commit actually used. Follow the user's publication
instructions; local preview work does not change hosting settings.

## Verification

Check JavaScript syntax, generator tests, and workflow shell/YAML syntax. Exercise
cross-kind search, candidate and unsupported statuses, empty results, show-more,
count stability, direct tab links, keyboard navigation and narrow layouts. Verify
that a newly committed device appears through regeneration without editing the
website's target list. No check may open hardware or launch Joshua runtime.

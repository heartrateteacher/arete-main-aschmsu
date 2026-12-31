# Stack decisions for modernization

## 1. Basis

The [application inventory](overview.md) shows a single Flask application with extensive template and
SQL integration. The [roadmap](../roadmap.md) schedules changes. These recommendations describe
migration options. Confirm runtime compatibility through the first baseline.

## 2. Choices

| Area | Recommendation and benefit | Migration effort and main risk |
| --- | --- | --- |
| Python | Establish 3.13 compatibility. Trial 3.14 with supported dependencies. | Low to medium. Native packages and the hosting interpreter can diverge. |
| Packaging | Start with one uv project and lock. Add pytest, Ruff and browser checks when used. | Low. Keep installation and deployment inputs aligned during the transition. |
| Flask and Flask-Login | Keep the app factory, sessions, URLs and forms. Extract business logic by workflow. | Medium. A framework replacement would also require adapting redirects, authorization and downloads. |
| Jinja and JavaScript | Keep server-rendered pages. Separate shared rendering from page events. | Medium. Inline callers depend on existing selectors and script order. |
| FastAPI or TypeScript | Defer until a specific client or editor warrants a second interface. | High across the whole site. Trial one independently reversible page or endpoint. |
| PostgreSQL | Keep relational constraints and existing SQL. Replace startup schema changes with migrations. | Medium. Compare schemas before declaring a migration baseline. Avoid silently adopting an unknown schema. |
| Driver and ORM | Upgrade psycopg2 first. Consider Psycopg 3 if a measured need justifies it. Defer an ORM rewrite. | Driver changes affect row types, transactions and failure cleanup. Compare reads, writes and rollbacks before expanding. |
| Models | Keep Venice as the initial adapter. Add validated model catalogs and a provider interface. | Medium. Model capabilities, routing, privacy and request formats differ. Test tools and output before switching. |
| Retrieval | Retain NumPy initially. Compare a database index only when relevance, size or latency requires it. | Medium. Preserve original vectors. Compare rankings and filter behavior before switching. |
| Storage | Retain the Supabase integration. Replace public student links with controlled access. | Medium. Old HTML and submissions can contain long-lived URLs. Verify a copy of the mapping first. |
| Hosting and jobs | Start locally. Measure requests before adding infrastructure. See [pilot choices](../roadmap.md#section-6-deployment-decision). | A new host or queue adds recurring costs, recovery logic and operational responsibilities. |

## 3. Compatibility evidence

The original Python 3.14 claim conflicts with two [pins](../../requirements.txt).
[NumPy 2.1.3](https://numpy.org/doc/stable/release/2.1.3-notes.html) supports 3.10 through 3.13.
[Psycopg release notes](https://www.psycopg.org/docs/news.html) list 3.13 support in 2.9.10
and 3.14 support in 2.9.11. This establishes a candidate baseline. The first clean install must verify it.

## 4. Migration sequence

1. Preserve the current [HTTP and data contracts](../contracts/README.md) with tests at the entry point.
2. Keep protocol details in Flask. Extract one use case into `app/services/`. Move external
   requests into `app/adapters/`. Move SQL into `app/repositories/` only where a new boundary
   helps control ownership or transactions. Keep unaffected model modules in place.
3. Select implementations in the app factory. Compare old and new results on the same fixtures.
   Avoid duplicate external calls and duplicate writes. Check the error paths as well as success.
4. Switch only after acceptance. Keep the prior configuration or entry point available for rollback.
   Retire the earlier implementation after compatibility checks cover every affected caller.

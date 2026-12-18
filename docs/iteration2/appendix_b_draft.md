
# Appendix B. Revised Deployment Analysis and Scalability Plan (Response to the Iteration 1 Feedback)

The Iteration 1 feedback asked for four improvements:

1. a clearer architecture diagram;
2. a clearer comparison between on-premises and cloud deployment;
3. cost estimates and metrics for comparable availability and load scenarios;
4. a more concrete link between expected load, growth and scaling strategy, with explicit action thresholds, limitations and trade-offs.

This appendix answers each point. Sections 4 and 6 are kept as submitted. The content below replaces them as the reference design for the target system. All new numbers are derived either from the measurements of Iteration 2 (Sections 8, 9 and 12) or from stated assumptions. Assumptions are marked as such, so that each figure can be checked or recalculated.

## B.1 Revised Architecture Diagrams

The Iteration 1 diagram mixed components, deployment options and data flows in one figure. It was replaced by three diagrams, each with one purpose:

- **Figure B.1** shows the target cloud architecture: network zones, availability zones, the role of each database and the replication paths.
- **Figure B.2** shows an on-premises architecture that offers the same availability level and serves the same load. It is the basis of the comparison in Section B.3.
- **Figure B.3** shows the prototype that was actually implemented. It makes the difference between the proposed and the implemented design visible (see also Section 7.1).

![Figure B.1 - Target cloud architecture (Microsoft Azure, West Europe; backups copied to North Europe)](diagrams/target-cloud-architecture-v2.png)

**Figure B.1 - Target cloud architecture.** How to read it:

- **Traffic path.** Clients reach the platform only through Azure Front Door with a web application firewall (HTTPS). Front Door forwards requests to the Django replicas in Azure Container Apps.
- **Application tier.** The Django replicas are stateless and spread over availability zones. Their number changes with load (minimum 2, maximum 10, Section B.5).
- **Data tier.** Both databases sit in a private subnet and are reachable only through private endpoints. No database has a public address.
- **PostgreSQL.** A primary in zone 1 and a synchronous standby in zone 2. The standby is not readable; it exists only for automatic failover with no data loss. An optional asynchronous read replica serves history and reporting queries (Section B.5.2).
- **MongoDB API.** Azure DocumentDB (the service formerly called Azure Cosmos DB for MongoDB vCore) with high availability enabled, which keeps a standby replica in another zone.
- **Shared services.** Key Vault stores credentials, Azure Monitor and Log Analytics collect metrics, logs and audit records, and the managed backup service keeps point-in-time backups in zone-redundant storage, with a geo-redundant copy in the paired region (North Europe).

![Figure B.2 - Comparable on-premises architecture](diagrams/onprem-equivalent-architecture.png)

**Figure B.2 - Comparable on-premises architecture.** To compare like with like, the on-premises design reproduces the same protection level: two application servers behind a redundant load balancer, a PostgreSQL primary with a synchronous standby managed by Patroni, a three-node MongoDB replica set, a monitoring stack, a backup server with WAL archiving, and an off-site copy. The team must install, patch and operate every component.

![Figure B.3 - Prototype as implemented in Iteration 2](diagrams/prototype-as-implemented.png)

**Figure B.3 - Implemented prototype.** One laptop with Docker Compose, one PostgreSQL container, one standalone MongoDB container and Python scripts in the role of the application. Ports are published only on `127.0.0.1`. This prototype validates models, queries, security, auditing and recovery. It does not validate availability or scaling.

The diagram sources are kept in the repository (`docs/iteration2/diagrams/*.dot`) and can be regenerated with Graphviz (`dot -Tpng file.dot -o file.png`).

## B.2 Load Scenarios

Iteration 1 described the workload only in relative terms ("high", "very high"). To compare deployment options and to define scaling thresholds, three explicit scenarios are used. Volumes are **assumptions** for a regional TVDE operator. The per-record ratios are **measured** in the `recommended` dataset (Section 9.2.2): 5.36 trip events and 1.84 notifications per trip.

| Parameter | S1 – Launch (Porto area, year 1) | S2 – Growth (national, years 2–3) | S3 – Peak event (S2 fleet, e.g. New Year's Eve, 2–3 h) |
|---|---:|---:|---:|
| Drivers online at peak (assumption) | 600 | 3,000 | 6,000 |
| Drivers online, daily average over 18 h (assumption) | 250 | 1,200 | 1,200 |
| Trips per day (assumption) | 8,000 | 40,000 | 40,000 |
| Trip requests in the peak hour (assumption) | 960 | 4,800 | 12,000 |
| GPS update interval (assumption) | 5 s | 5 s | 5 s |

From these values, the expected database load is:

| Derived load | Formula | S1 | S2 | S3 |
|---|---|---:|---:|---:|
| MongoDB location writes/s (peak) | online drivers ÷ 5 s | 120 | 600 | 1,200 |
| MongoDB trip event writes/s (peak) | peak trips/h × 5.36 ÷ 3,600 | 1.4 | 7.1 | 17.9 |
| MongoDB notification writes/s (peak) | peak trips/h × 1.84 ÷ 3,600 | 0.5 | 2.5 | 6.1 |
| PostgreSQL writes/s (peak) | peak trips/h × ~7 writes per trip ÷ 3,600 | 1.9 | 9.3 | 23 |
| Active trips at the same time | peak trips/h × 25 min ÷ 60 | 400 | 2,000 | 5,000 |
| PostgreSQL reads/s for active-trip screens | active trips ÷ 5 s polling | 80 | 400 | 1,000 |

"~7 writes per trip" counts the trip insert, four status updates, one payment and on average 1.26 ratings (measured ratio).

**Main conclusion.** The two databases have very different profiles. PostgreSQL receives few writes, even at the peak (about 23 per second), but every write is critical. MongoDB receives 50 to 100 times more writes, almost all of them GPS positions. **Write throughput is not the first limit.** In the prototype, one client inserted 5,000 location documents in 157 ms with all indexes present (about 32,000 documents per second, Section 9.5.4). The S3 peak needs about 4% of that rate, even allowing for the difference between batched inserts and individual inserts. The first limit is data growth, discussed next.

## B.3 Data Growth and Its Consequences

Growth is estimated from the measured storage per record (Sections 8.7.2 and 9.5.3):

| Record | Measured size on disk (data + indexes) | Logical size |
|---|---:|---:|
| `driver_locations` document | ≈ 96 B (of which ≈ 58 B are indexes) | ≈ 156 B |
| `trip_events` document | ≈ 65 B | — |
| PostgreSQL, per trip (trip, payment, ratings, indexes) | ≈ 845 B | — |

| Growth | S1 | S2 |
|---|---:|---:|
| Location documents per day | 3.2 million | 15.6 million |
| `driver_locations` on disk per day | 0.29 GiB | 1.39 GiB |
| `driver_locations` on disk per year, **without** retention | ≈ 106 GiB | ≈ 509 GiB |
| `driver_locations` indexes, 7-day window | 1.2 GiB | 5.9 GiB |
| `driver_locations` indexes, 30-day window | 5.2 GiB | 25 GiB |
| `trip_events` on disk per year | ≈ 1 GiB | ≈ 5 GiB |
| PostgreSQL per year | ≈ 2.3 GiB (2.9 M trips) | ≈ 11.5 GiB (14.6 M trips) |

Three consequences follow from these numbers:

1. **The location history is the only real growth problem.** It is about 40 times larger than all PostgreSQL data together. Its indexes, not its documents, decide the memory needed, because the indexes must stay in RAM to keep the measured 3 ms lookups (M3, M5).
2. **Retention is the first scaling lever for MongoDB, before any extra hardware.** With a 7-day TTL index on `driver_locations.timestamp`, the hot indexes stay at 1.2 GiB (S1) and 5.9 GiB (S2). A 16 GiB node (M40) holds them. With a 30-day window, S2 needs 25 GiB of index memory, which means a larger tier or sharding. Older positions that are needed for disputes or analytics are moved to cheap storage (for example, a monthly export to object storage) instead of staying in the operational database.
3. **PostgreSQL growth is moderate.** At S2, the database grows by about 12 GiB per year. A 16 GiB server keeps the recent and active data in memory for several years. Partitioning `trip` is not needed for size reasons in the planning horizon. It becomes useful for archiving (Section B.5.2).

**Effect on recovery time.** The measured logical restore rates were about 38 MiB/s for PostgreSQL and 21 MiB/s for MongoDB (Section 12.7). Extrapolated linearly:

| Data to restore | Estimated logical restore time | RTO target (Section 5.8) |
|---|---:|---:|
| PostgreSQL after 1 year of S2 (≈ 13 GiB) | ≈ 6 min | 1 h – met |
| MongoDB, 30-day window at S2 (≈ 68 GiB logical) | ≈ 55 min | 2 h – met, with little margin |
| MongoDB, 1 year at S2 without retention (≈ 820 GiB logical) | ≈ 11 h | 2 h – **not met** |

This is a second, independent reason for the retention policy. It also confirms the Iteration 2 conclusion that logical dumps are only suitable for the prototype (Section 12.8). The target design relies on the managed point-in-time backups shown in Figure B.1. The extrapolation is optimistic, because it uses a warm cache and a laptop NVMe disk.

## B.4 On-Premises vs Cloud for a Comparable Scenario

### B.4.1 Comparison basis

Both options are sized for the **same target**: scenario S2 as steady load, scenario S3 as a short peak, and an availability target of at least **99.9%** per month (at most about 44 minutes of downtime per month). Both designs survive the loss of one server. The cloud design also survives the loss of one availability zone. Neither design covers the loss of a whole region or site; that case is handled by restoring from the off-site or geo-redundant backup.

### B.4.2 Availability

| Aspect | Cloud (Figure B.1) | On-premises (Figure B.2) |
|---|---|---|
| Application tier | Azure Container Apps: 99.95% SLA | Two servers + redundant load balancer; no contractual SLA |
| PostgreSQL | Zone-redundant HA: 99.99% SLA, automatic failover with synchronous standby | Patroni with synchronous standby; failover in about 30 s if configured and tested by the team |
| MongoDB | DocumentDB with HA (standby replica); MongoDB replica-set behaviour | Three-node replica set; automatic election |
| Composite availability | 0.9995 × 0.9999 × 0.9999 ≈ **99.93%** (≈ 6 h/year), assuming DocumentDB at 99.99% (conservative) | Depends on the team's operation. A single site is exposed to power, network and cooling failures of that site |
| Failure domains covered | Server, rack, availability zone | Server; a second site doubles the hardware cost |
| Who is responsible | Provider for infrastructure, patching, failover; team for design, queries, security, backup policy | Team for everything |

The composite value multiplies the SLAs of the three tiers, because the platform needs all three to work. It is a contractual lower bound, not a measurement.

### B.4.3 Cost estimates

The figures below are **orders of magnitude**, not quotes. Cloud prices are pay-as-you-go list prices for West Europe or the US, in USD, as published at the end of 2026. They exclude taxes, data transfer and support plans. On-premises prices are in EUR and are based on public list prices for entry-level rack servers plus stated assumptions.

**Cloud – monthly cost (USD, pay-as-you-go)**

| Item | Basis | S1 | S2 |
|---|---|---:|---:|
| PostgreSQL Flexible Server, zone-redundant HA | ≈ 0.106 USD per vCore-hour in West Europe; HA bills primary and standby | D2ds_v5: ≈ 310 | D4ds_v5: ≈ 620 |
| PostgreSQL storage (Premium SSD, ×2 for HA) | ≈ 0.115 USD per GiB-month | 128 GiB: ≈ 30 | 256 GiB: ≈ 60 |
| PostgreSQL read replica (optional, Section B.5.2) | same compute rate, no HA | — | ≈ 310 (only when the threshold is reached) |
| Azure DocumentDB with HA (×2 nodes) | M30 ≈ 101 USD/month, M40 ≈ 201 USD/month per node | M30: ≈ 200 | M40: ≈ 400 |
| DocumentDB storage (×2) | ≈ 0.115 USD per GiB-month | 64 GiB: ≈ 15 | 256 GiB: ≈ 60 |
| Azure Container Apps (1 vCPU / 2 GiB replicas, always on) | per vCPU-second and GiB-second, after the monthly free grant; ≈ 75 USD per replica | 2 replicas: ≈ 150 | 4 replicas average: ≈ 300 |
| Front Door, Key Vault, Monitor/Log Analytics, backup storage (assumption) | | ≈ 100 | ≈ 200 |
| **Infrastructure total per month** | | **≈ 800** | **≈ 1,640 – 1,950** |
| With 1-year reserved database compute (≈ 40% lower database compute) | | ≈ 600 | ≈ 1,250 – 1,450 |

**On-premises – cost for S2 (EUR)**

| Item | Assumption | Cost |
|---|---|---:|
| 7 rack servers (2 app, 2 PostgreSQL, 3 MongoDB), entry configuration ≈ 7,000–9,000 EUR each | dual power supply, NVMe, 64–128 GB RAM | ≈ 56,000 |
| Network and security: 2 firewalls/load balancers, 2 switches | | ≈ 12,000 |
| Backup server / NAS, UPS, rack accessories | | ≈ 12,000 |
| **Initial investment** | amortised over 5 years | **≈ 80,000 → ≈ 1,330 per month** |
| Colocation (rack space, power, two network links) | | ≈ 600 per month |
| Hardware support contracts, licences for monitoring and backup tools | | ≈ 250 per month |
| **Infrastructure total per month** | | **≈ 2,200** |

**Operating effort.** Both options need administration. The cloud option still needs a DBA for schema, queries, security and cost control, estimated at 0.2 full-time equivalents. The on-premises option also needs operating system patching, hardware replacement, failover testing and capacity planning, estimated at 0.5 full-time equivalents. With an assumed full cost of 45,000 EUR per year for an administrator in Portugal, this adds about 750 EUR (cloud) and 1,900 EUR (on-premises) per month.

To keep the comparison simple, USD and EUR are treated as roughly equal (the exchange-rate difference is below 10% and does not change the conclusion).

**Summary of the comparison for S2**

| Criterion | Cloud | On-premises |
|---|---|---|
| Monthly cost incl. operating effort (order of magnitude) | ≈ 2,300–2,700 (pay-as-you-go) / ≈ 1,900–2,200 (reserved) | ≈ 4,100 |
| Initial investment | None | ≈ 80,000 EUR, before the first trip |
| Time to add database capacity | Minutes to hours (change of tier, short failover) | Weeks (purchase, delivery, installation) |
| Capacity for peak S3 | Scale out the application tier; pre-scale the database tier before known events | Hardware must be sized for the peak all year |
| Availability | ≈ 99.93% composite SLA, zone failure covered | Comparable within one site only if well operated; no zone-level protection |
| Data location and control | EU region chosen by the operator; provider controls the hardware | Full control |
| Lock-in | Medium: DocumentDB is MongoDB-compatible, not MongoDB itself; Azure PostgreSQL is standard PostgreSQL | Low |

**Why the cloud option remains the choice.** For S1 and S2 the cloud option costs about half as much, needs no initial investment and protects against a zone failure. The on-premises hardware would be mostly idle: the whole PostgreSQL database is 2–12 GiB per year and fits in the memory of one server. On-premises becomes competitive only when the load is large and stable, when the organisation already runs a data centre with staff, or when a regulation requires full hardware control. None of these applies to the project scenario. The decision should be reviewed if monthly cloud spending passes about 8,000–10,000 USD with stable usage, because at that point reserved capacity or self-managed servers may cost less.

**Limitations of the estimates.** Prices change and depend on region, currency and agreements. The on-premises figures are rough and do not include a second site. The cost of high availability on DocumentDB was taken as twice the node price, based on the provider's statement that disabling HA halves the cost. The exact figures should be confirmed with the Azure pricing calculator and supplier quotes before a real decision.

## B.5 Scaling Strategy with Explicit Thresholds

Iteration 1 listed scaling techniques but did not say **when** to use each one. The table below links each metric to a threshold, an action, and the limitation of that action. Thresholds use a sustained window (for example 30 minutes) to avoid reacting to short spikes. The 70% CPU rule follows the guidance of the managed MongoDB service, which recommends a larger tier when CPU often stays above 70% for long periods.

### B.5.1 Application tier (Django on Container Apps)

| Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|
| Concurrent HTTP requests per replica | > 50 for 1 min | Add a replica (automatic, scale rule) | Each replica opens database connections |
| CPU per replica | > 70% for 5 min | Add a replica (automatic) | — |
| Load below thresholds | < 30% for 15 min | Remove a replica, never below 2 | Minimum 2 replicas, one per zone, to keep availability |
| Total database connections | > 80% of PostgreSQL `max_connections` | Use the built-in PgBouncer in transaction mode; limit the pool per replica (e.g. 10) | The maximum number of replicas is limited by the database: about (max_connections − reserved) ÷ pool size |

This is the only tier with automatic elasticity. It absorbs S3 peaks without manual action.

### B.5.2 PostgreSQL

| Order | Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|---|
| 1 | p95 latency of critical operations (`assign_trip()`, payment insert) or a single slow statement | p95 > 50 ms, or a statement in the top 5 of `pg_stat_statements` by total time | Analyse plans; add or adjust indexes (as done in Section 9.4) | Each index adds write cost (+19% measured on trip inserts) and storage |
| 2 | CPU of the primary | > 70% for 30 min, after step 1 | Move to the next tier (D2 → D4 → D8) | Brief interruption during the change (failover to the standby with HA); cost doubles per step |
| 3 | Share of read load from history and reports | > 30% of primary CPU | Add an asynchronous read replica; send only P1-type history and P2/P4-type reports to it | Replication lag; trip assignment, payment and active-trip reads stay on the primary |
| 4 | Replication lag of the read replica | > 5 s | Alert; stop routing reports to it until it catches up | Reports may show slightly old data |
| 5 | Storage used | > 80% | Increase storage (or enable automatic growth) | Storage can grow but not shrink |
| 6 | `trip` table size or maintenance time | > 50 million rows, or `VACUUM`/index maintenance no longer fits in the maintenance window | Range-partition `trip` by month (`requested_at`); detach and archive old partitions | More complex schema; foreign keys and unique keys must include the partition key; at S2 this is reached after about 3–4 years |
| 7 | Write load of the primary after steps 1–6 | CPU > 70% on the largest practical tier | Consider horizontal scaling of writes (e.g. sharding by region) | High complexity; not expected in the planning horizon, since S3 needs only about 23 writes/s |

The order matters: each step is cheaper and simpler than the next. The measured results support this order. Indexes gave 13–83× less server time on P1 and P3 (Section 9.5.1), which is far more than any hardware change could give.

### B.5.3 MongoDB (Azure DocumentDB in the target)

| Order | Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|---|
| 1 | Data retention | Always (from day 1) | TTL index of 7 days on `driver_locations.timestamp`; monthly archive of older positions to object storage | Old positions are no longer queryable online; disputes use the archive |
| 2 | Query efficiency | `keysExamined` / `docsReturned` > 10 for M3 or M5 | Review indexes (Equality → Sort → Range rule, Section 9.4.2) | Each index adds +47–76% on bulk inserts (measured) |
| 3 | Index size of the hot collections | > 50% of node RAM | Shorten retention, or move to the next tier (M30 → M40 → M50) | Cost doubles per tier |
| 4 | CPU | > 70% for 30 min | Next tier | Same as above |
| 5 | Sustained write rate or data size | > 60% of the capacity measured in a load test of the chosen tier, or more than one tier step needed | Shard `driver_locations` (and later `trip_events`) | Sharding cannot easily be undone; shard key is critical |
| 6 | Storage used | > 80% | Increase storage | Can grow, not shrink |

**Proposed shard keys.** For `driver_locations`, a hashed `driver_id` spreads the writes of all drivers evenly. Its weakness is that the "available drivers nearby" query (M3) does not include `driver_id`, so it is sent to all shards. A compound key with a geographic prefix (for example a city or region code, then `driver_id`) keeps M3 on one shard but can create hot shards in large cities. The choice must be made with a load test. For `trip_events`, a hashed `trip_id` fits, because the timeline query (M1) always includes `trip_id`.

**Durability trade-off.** Location writes use `w:1, j:false`. The measured cost of waiting for the journal is +69% per insert (Section 9.6.2). Losing up to 100 ms of GPS positions is acceptable because they are replaced every 5 seconds. Trip events and notifications that matter for disputes should use a majority write concern in the replica set.

### B.5.4 Planned (non-automatic) elasticity

Database tier changes are not instantaneous and cause a short failover. For this reason, the database tier is scaled in a **planned** way:

- **Known peaks** (New Year's Eve, large concerts, football matches): raise the PostgreSQL and DocumentDB tiers one step a few hours before the event and lower them the next day. The application tier scales automatically.
- **Unknown peaks**: the application tier absorbs them. The database tiers are sized with headroom so that S3 load stays below the 70% CPU threshold of the S2 tier. The scenario values in Section B.2 show that this is realistic, because the database load in S3 is still small in absolute terms.
- **One-way changes**: sharding and partitioning are not elastic. They are only applied when the thresholds above stay exceeded after the cheaper steps.

### B.5.5 Expected position of each scenario

| Scenario | PostgreSQL | MongoDB | Application |
|---|---|---|---|
| S1 | D2ds_v5 with HA; no replica | M30 with HA; 7-day TTL | 2 replicas |
| S2 | D4ds_v5 with HA; read replica only if threshold 3 is reached | M40 with HA; 7-day TTL | 2–6 replicas |
| S3 (hours) | Pre-scaled one tier (D8ds_v5) | Pre-scaled one tier (M50) | Up to 10 replicas (automatic) |
| Beyond S2 (e.g. 10,000 drivers online) | Partitioning of `trip`; larger tier | Sharding of `driver_locations` | More replicas; connection pooling becomes critical |

## B.6 What Was Validated in Iteration 2 and What Remains a Plan

| Element of this appendix | Status |
|---|---|
| Storage per record, index cost, write overhead, restore rates | Measured in the prototype (Sections 8, 9, 12) |
| Effect of indexes as the first scaling step | Measured (Section 9.5) |
| Load scenarios S1–S3 | Assumptions, documented above |
| Cloud and on-premises costs | Estimates from public list prices and stated assumptions |
| Thresholds and actions | Design decisions; not tested under concurrent load |
| Replication, failover, read replicas, partitioning, sharding, autoscaling | Not implemented (optional in Iteration 2) |

The main limitation is that no concurrent load test was performed. All measurements used a single client on one laptop (Section 9.7). The thresholds should therefore be confirmed with a load test of the chosen tiers before production.

## B.7 Sources Used in This Appendix

- Microsoft Learn – High availability in Azure Database for PostgreSQL (SLA of 99.99% with zone-redundant HA, 99.95% with same-zone HA): <https://learn.microsoft.com/en-us/azure/postgresql/high-availability/concepts-high-availability>
- Microsoft – Azure Container Apps SLA (99.95%): <https://www.azure.cn/en-us/support/sla/container-apps/v1_0/>
- Microsoft – Azure Container Apps billing (free monthly grant of 180,000 vCPU-seconds and 360,000 GiB-seconds): <https://learn.microsoft.com/azure/container-apps/billing>
- Microsoft – Azure DocumentDB pricing (HA keeps standby replicas; disabling it halves the cost): <https://azure.microsoft.com/pricing/details/document-db/>
- Microsoft Learn – Compute and storage configurations for Azure DocumentDB (increase tier when CPU stays above 70%): <https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/vcore/compute-storage>
- Microsoft Q&A – Azure Database for PostgreSQL prices per vCore-hour in West Europe (Retail Prices API, December 2026): <https://learn.microsoft.com/en-us/answers/questions/6098598/azure-database-for-postgresql-flexible-server-new>
- Datapace – Azure Database for PostgreSQL pricing example (storage at 0.115 USD per GiB-month; HA bills compute and storage twice): <https://datapace.ai/blog/azure-database-for-postgresql-pricing>
- Bytebase – Azure Flexible Server pricing table (on-demand vs reserved): <https://www.bytebase.com/dbcost/azure-flexible-server-pricing/>
- Azure Lessons – Azure DocumentDB cluster tier prices (M30, M40, M50): <https://azurelessons.com/azure-documentdb-price/>
- Dell – PowerEdge R660xs list price, Ireland (entry configuration from about 7,000 EUR excluding VAT): <https://www.dell.com/en-ie/shop/servers-storage-and-networking/poweredge-r660xs-rack-server/spd/poweredge-r660xs/per660xs4a>

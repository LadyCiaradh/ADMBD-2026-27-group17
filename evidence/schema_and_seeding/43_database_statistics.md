# Database Statistics

Dataset profile: recommended

Measurement time: 2026-12-03T00:25:14.810260+00:00

- PostgreSQL database size: 13.459 MiB
- MongoDB logical data size: 19.285 MiB
- MongoDB allocated storage: 4.676 MiB
- MongoDB index size: 1.492 MiB
- MongoDB total allocated size: 6.168 MiB

| DBMS | Table/Collection | Expected Records | Actual Records | Logical MiB | Storage MiB | Index MiB | Total MiB |
|---|---|---:|---:|---:|---:|---:|---:|
| PostgreSQL | passenger | 10000 | 2000 | N/A | 0.273 | 0.312 | 0.586 |
| PostgreSQL | driver | 1000 | 300 | N/A | 0.078 | 0.117 | 0.195 |
| PostgreSQL | vehicle | 1000 | 300 | N/A | 0.055 | 0.047 | 0.102 |
| PostgreSQL | driver_vehicle | 1000 | 300 | N/A | 0.047 | 0.016 | 0.062 |
| PostgreSQL | trip | 50000 | 10000 | N/A | 1.570 | 0.234 | 1.805 |
| PostgreSQL | payment | 42000 | 8300 | N/A | 0.828 | 0.391 | 1.219 |
| PostgreSQL | rating | 63000 | 12375 | N/A | 1.039 | 0.727 | 1.766 |
| MongoDB | driver_locations | 200000 | 40000 | 5.939 | 1.770 | 0.777 | 2.547 |
| MongoDB | trip_events | 268167 | 53350 | 9.541 | 2.074 | 0.523 | 2.598 |
| MongoDB | notifications | 92000 | 18300 | 3.805 | 0.832 | 0.191 | 1.023 |

Expected rating counts are estimates. All actual counts and sizes were obtained from the database servers.

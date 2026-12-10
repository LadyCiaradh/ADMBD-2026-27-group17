# MongoDB access control tests

- Run id: `9d8103f93a1b`
- Generated at (UTC): 2026-12-10T19:58:17.355+00:00
- Server version: 8.0.40
- Client application name: `tvde_security_tests`
- Result: 19/19 PASS

| Test | Account | Description | Expected | Outcome | Code | Server message | Time (UTC) | Result |
|---|---|---|---|---|---|---|---|---|
| MG-AUTH-01 | tvde_app | Login with the correct password | ALLOW | ALLOW |  | returned ['tvde_app@tvde_operations'] | 19:58:16.838 | PASS |
| MG-AUTH-02 | tvde_app | Login with a wrong password | DENY | DENY | 18 | Authentication failed. | 19:58:16.872 | PASS |
| MG-AUTH-03 | tvde_app | Login against the admin database (user not defined there) | DENY | DENY | 18 | Authentication failed. | 19:58:16.902 | PASS |
| MG-APP-01 | tvde_app | Read driver locations | ALLOW | ALLOW |  | returned 1 | 19:58:16.952 | PASS |
| MG-APP-02 | tvde_app | Append a trip event | ALLOW | ALLOW |  | returned 6b1b045810902d3685feb804 | 19:58:16.960 | PASS |
| MG-APP-03 | tvde_app | Mark a notification as read | ALLOW | ALLOW |  | returned 1 | 19:58:16.965 | PASS |
| MG-APP-D1 | tvde_app | Delete trip events | DENY | DENY | 13 | not authorized on tvde_operations to execute command { delete: "trip_events" ... } | 19:58:16.969 | PASS |
| MG-APP-D2 | tvde_app | Modify a trip event (append-only) | DENY | DENY | 13 | not authorized on tvde_operations to execute command { update: "trip_events" ... } | 19:58:16.973 | PASS |
| MG-APP-D3 | tvde_app | Drop a collection | DENY | DENY | 13 | not authorized on tvde_operations to execute command { drop: "notifications" ... } | 19:58:16.976 | PASS |
| MG-APP-D4 | tvde_app | Create an index | DENY | DENY | 13 | not authorized on tvde_operations to execute command { createIndexes: "driver_locations" ... } | 19:58:16.982 | PASS |
| MG-APP-D5 | tvde_app | Write to a collection outside its role | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "audit_records" ... } | 19:58:16.984 | PASS |
| MG-APP-D6 | tvde_app | Create a user | DENY | DENY | 13 | not authorized on tvde_operations to execute command { createUser: "probe_9d8103f93a1b" ... } | 19:58:16.990 | PASS |
| MG-APP-D7 | tvde_app | Read the server log | DENY | DENY | 13 | not authorized on admin to execute command { getLog: "global" ... } | 19:58:17.002 | PASS |
| MG-APP-D8 | tvde_app | Read user credentials | DENY | DENY | 13 | not authorized on admin to execute command { find: "system.users" ... } | 19:58:17.010 | PASS |
| MG-SUP-01 | tvde_support | Inspect trip events | ALLOW | ALLOW |  | returned 53351 | 19:58:17.085 | PASS |
| MG-SUP-D1 | tvde_support | Create a notification | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "notifications" ... } | 19:58:17.086 | PASS |
| MG-BKP-01 | tvde_backup | Read every collection (mongodump) | ALLOW | ALLOW |  | returned 18300 | 19:58:17.116 | PASS |
| MG-BKP-D1 | tvde_backup | Write data | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "notifications" ... } | 19:58:17.120 | PASS |
| MG-ADM-01 | tvde_admin | Administrative privilege change | ALLOW | ALLOW |  | returned user created, granted, revoked and dropped | 19:58:17.245 | PASS |

## Operations executed

- **MG-AUTH-01**: `LOGIN tvde_app authSource=tvde_operations (SCRAM-SHA-256)`
- **MG-AUTH-02**: `LOGIN tvde_app authSource=tvde_operations`
- **MG-AUTH-03**: `LOGIN tvde_app authSource=admin`
- **MG-APP-01**: `db.driver_locations.find().limit(1)`
- **MG-APP-02**: `db.trip_events.insertOne({...})`
- **MG-APP-03**: `db.notifications.updateOne({...}, {$set: {status: <same>}})`
- **MG-APP-D1**: `db.trip_events.deleteMany({...})`
- **MG-APP-D2**: `db.trip_events.updateOne({...})`
- **MG-APP-D3**: `db.notifications.drop()`
- **MG-APP-D4**: `db.driver_locations.createIndex({availability: 1})`
- **MG-APP-D5**: `db.audit_records.insertOne({...})`
- **MG-APP-D6**: `db.createUser({...})`
- **MG-APP-D7**: `db.adminCommand({getLog: 'global'})`
- **MG-APP-D8**: `db.getSiblingDB('admin').system.users.find()`
- **MG-SUP-01**: `db.trip_events.countDocuments({})`
- **MG-SUP-D1**: `db.notifications.insertOne({...})`
- **MG-BKP-01**: `db.notifications.estimatedDocumentCount()`
- **MG-BKP-D1**: `db.notifications.insertOne({...})`
- **MG-ADM-01**: `createUser / grantRolesToUser / revokeRolesFromUser / dropUser`

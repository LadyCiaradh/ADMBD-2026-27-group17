# MongoDB access control tests

- Run id: `b06a63751e2d`
- Generated at (UTC): 2026-12-13T00:18:32.829+00:00
- Server version: 8.0.40
- Client application name: `tvde_security_tests`
- Result: 19/19 PASS

| Test | Account | Description | Expected | Outcome | Code | Server message | Time (UTC) | Result |
|---|---|---|---|---|---|---|---|---|
| MG-AUTH-01 | tvde_app | Login with the correct password | ALLOW | ALLOW |  | returned ['tvde_app@tvde_operations'] | 00:18:32.074 | PASS |
| MG-AUTH-02 | tvde_app | Login with a wrong password | DENY | DENY | 18 | Authentication failed. | 00:18:32.104 | PASS |
| MG-AUTH-03 | tvde_app | Login against the admin database (user not defined there) | DENY | DENY | 18 | Authentication failed. | 00:18:32.121 | PASS |
| MG-APP-01 | tvde_app | Read driver locations | ALLOW | ALLOW |  | returned 1 | 00:18:32.224 | PASS |
| MG-APP-02 | tvde_app | Append a trip event | ALLOW | ALLOW |  | returned 6b1de458435b99ee67475b6f | 00:18:32.254 | PASS |
| MG-APP-03 | tvde_app | Mark a notification as read | ALLOW | ALLOW |  | returned 1 | 00:18:32.285 | PASS |
| MG-APP-D1 | tvde_app | Delete trip events | DENY | DENY | 13 | not authorized on tvde_operations to execute command { delete: "trip_events" ... } | 00:18:32.287 | PASS |
| MG-APP-D2 | tvde_app | Modify a trip event (append-only) | DENY | DENY | 13 | not authorized on tvde_operations to execute command { update: "trip_events" ... } | 00:18:32.288 | PASS |
| MG-APP-D3 | tvde_app | Drop a collection | DENY | DENY | 13 | not authorized on tvde_operations to execute command { drop: "notifications" ... } | 00:18:32.290 | PASS |
| MG-APP-D4 | tvde_app | Create an index | DENY | DENY | 13 | not authorized on tvde_operations to execute command { createIndexes: "driver_locations" ... } | 00:18:32.292 | PASS |
| MG-APP-D5 | tvde_app | Write to a collection outside its role | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "audit_records" ... } | 00:18:32.294 | PASS |
| MG-APP-D6 | tvde_app | Create a user | DENY | DENY | 13 | not authorized on tvde_operations to execute command { createUser: "probe_b06a63751e2d" ... } | 00:18:32.295 | PASS |
| MG-APP-D7 | tvde_app | Read the server log | DENY | DENY | 13 | not authorized on admin to execute command { getLog: "global" ... } | 00:18:32.297 | PASS |
| MG-APP-D8 | tvde_app | Read user credentials | DENY | DENY | 13 | not authorized on admin to execute command { find: "system.users" ... } | 00:18:32.299 | PASS |
| MG-SUP-01 | tvde_support | Inspect trip events | ALLOW | ALLOW |  | returned 268168 | 00:18:32.450 | PASS |
| MG-SUP-D1 | tvde_support | Create a notification | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "notifications" ... } | 00:18:32.452 | PASS |
| MG-BKP-01 | tvde_backup | Read every collection (mongodump) | ALLOW | ALLOW |  | returned 92000 | 00:18:32.515 | PASS |
| MG-BKP-D1 | tvde_backup | Write data | DENY | DENY | 13 | not authorized on tvde_operations to execute command { insert: "notifications" ... } | 00:18:32.517 | PASS |
| MG-ADM-01 | tvde_admin | Administrative privilege change | ALLOW | ALLOW |  | returned user created, granted, revoked and dropped | 00:18:32.614 | PASS |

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

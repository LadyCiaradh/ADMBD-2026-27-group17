// ADMBD 2026/2027
// Group 17
// Ride-Hailing Platform (TVDE)
// MongoDB Secondary Indexes (Part 2 - Query Tuning)
// Iteration 2
//
// Run after 01_collections.js, 02_validation.js and data seeding.
// Safe to run more than once: createIndex() does nothing when an
// identical index already exists.
// Revert with 06_drop_indexes.js.

db = db.getSiblingDB("tvde_operations");

// ==========================================
// Index 1: Trip event timeline (M1)
// Equality on trip_id, results ordered by timestamp.
// Also supports cross-database checks by trip_id.
// ==========================================

db.trip_events.createIndex(
    { trip_id: 1, timestamp: 1 },
    { name: "idx_trip_timeline" }
);

// ==========================================
// Index 2: Notification inbox (M2, W2)
// ESR rule: equality fields (recipient_type, recipient_id, status)
// first, then the sort field (created_at), so the newest unread
// notifications are read in index order without an in-memory sort.
// ==========================================

db.notifications.createIndex(
    {
        recipient_type: 1,
        recipient_id: 1,
        status: 1,
        created_at: -1
    },
    { name: "idx_recipient_inbox" }
);

// ==========================================
// Index 3: Last known driver location (M5)
// Equality on driver_id + sort timestamp descending + limit 1.
// Also supports cross-database checks by driver_id.
// ==========================================

db.driver_locations.createIndex(
    { driver_id: 1, timestamp: -1 },
    { name: "idx_driver_latest" }
);

// ==========================================
// Index 4: Nearby available drivers (M3)
// Equality (availability) -> range (timestamp) -> geo (location).
// Chosen after comparing three designs; see
// evidence/query_tuning/m3_index_design_comparison.txt.
// The 2dsphere key also enables $near / $geoNear queries.
// ==========================================

db.driver_locations.createIndex(
    {
        availability: 1,
        timestamp: 1,
        location: "2dsphere"
    },
    { name: "idx_available_time_location" }
);

print("MongoDB Part 2 indexes:");

["trip_events", "notifications", "driver_locations"].forEach(
    function (name) {
        db.getCollection(name).getIndexes().forEach(function (index) {
            print(name + " | " + index.name + " | " +
                  JSON.stringify(index.key));
        });
    }
);

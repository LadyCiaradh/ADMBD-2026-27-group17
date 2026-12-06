// ADMBD 2026/2027
// Group 17
// Ride-Hailing Platform (TVDE)
// MongoDB - Remove Part 2 Indexes
// Iteration 2
//
// Returns the collections to the _id-only baseline used for the
// "before" measurements of Part 2 (Query Testing and Tuning).
// Re-apply the final schema with 05_indexes.js.

db = db.getSiblingDB("tvde_operations");

const part2Indexes = {
    trip_events: ["idx_trip_timeline"],
    notifications: ["idx_recipient_inbox"],
    driver_locations: [
        "idx_driver_latest",
        "idx_available_time_location"
    ]
};

Object.keys(part2Indexes).forEach(function (collection) {

    const existing = db.getCollection(collection)
        .getIndexes()
        .map(function (index) { return index.name; });

    part2Indexes[collection].forEach(function (name) {

        if (existing.indexOf(name) >= 0) {
            db.getCollection(collection).dropIndex(name);
            print("Dropped " + collection + "." + name);
        } else {
            print("Not present " + collection + "." + name);
        }
    });
});

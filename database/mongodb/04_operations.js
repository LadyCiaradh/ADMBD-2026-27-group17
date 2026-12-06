// ADMBD 2026/2027
// Group 17
// Ride-Hailing Platform (TVDE)
// MongoDB Representative Operations (Part 2 - Query Testing)
// Iteration 2
//
// Eight representative operations (5 reads, 3 writes), each followed by
// an independent correctness check that prints PASS or FAIL.
// Every write is reverted at the end of its test, so the dataset keeps
// its original document counts.
//
// Execution:
//   docker cp database/mongodb/04_operations.js tvde_mongodb:/tmp/04_operations.js
//   docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/04_operations.js -p
//
// The read operations are identical to those measured by
// scripts/benchmark.py (which uses 10 parameter sets per operation).

db = db.getSiblingDB("tvde_operations");

const results = [];

function check(name, condition) {
    print(name + " correctness | " + (condition ? "PASS" : "FAIL"));
    results.push(condition);
}

function show(title, documents) {
    print("");
    print("=== " + title + " ===");
    documents.forEach(function (document) {
        printjson(document);
    });
}

function isSorted(values, descending) {
    for (let i = 1; i < values.length; i++) {
        if (descending ? values[i] > values[i - 1]
                       : values[i] < values[i - 1]) {
            return false;
        }
    }
    return true;
}

// Great-circle distance in km (same Earth radius used by $centerSphere).
function distanceKm(a, b) {
    const rad = Math.PI / 180;
    const dLat = (b[1] - a[1]) * rad;
    const dLon = (b[0] - a[0]) * rad;
    const h = Math.sin(dLat / 2) ** 2 +
        Math.cos(a[1] * rad) * Math.cos(b[1] * rad) *
        Math.sin(dLon / 2) ** 2;
    return 2 * 6378.1 * Math.asin(Math.sqrt(h));
}

// ------------------------------------------
// Sample parameters (taken from the seeded data)
// ------------------------------------------

const tripId = 1;
const driverId = 135;

const inboxOwner = db.notifications.find(
    { recipient_type: "DRIVER", status: "UNREAD" },
    { _id: 0, recipient_type: 1, recipient_id: 1 }
).sort({ recipient_id: 1 }).limit(1).toArray()[0];

const reference = db.driver_locations.find(
    {
        availability: "AVAILABLE",
        timestamp: { $gte: ISODate("2026-10-15T00:00:00Z") }
    }
).sort({ timestamp: 1, driver_id: 1 }).limit(1).toArray()[0];

const center = reference.location.coordinates;
const atTime = reference.timestamp;
const fromTime = new Date(atTime.getTime() - 30 * 60 * 1000);

// ==========================================
// M1 - Trip event timeline (read)
// Purpose: trip detail / support view, events in chronological order.
// Parameters: trip_id.
// Expected: all events of the trip ordered by timestamp.
// ==========================================

const m1 = db.trip_events.find(
    { trip_id: tripId },
    { _id: 0 }
).sort({ timestamp: 1 }).toArray();

show("M1 - Trip event timeline (trip_id " + tripId + ")", m1);

check(
    "M1",
    m1.length > 0 &&
    m1.length === db.trip_events.countDocuments({ trip_id: tripId }) &&
    isSorted(m1.map(e => e.timestamp.getTime()), false)
);

// ==========================================
// M2 - Unread notification inbox (read)
// Purpose: notification badge / inbox of the driver or passenger app.
// Parameters: recipient_type, recipient_id.
// Expected: up to 20 UNREAD notifications, newest first.
// ==========================================

const inboxFilter = {
    recipient_type: inboxOwner.recipient_type,
    recipient_id: inboxOwner.recipient_id,
    status: "UNREAD"
};

const m2 = db.notifications.find(
    inboxFilter,
    { _id: 0, message: 1, type: 1, related_trip_id: 1, created_at: 1 }
).sort({ created_at: -1 }).limit(20).toArray();

show(
    "M2 - Unread inbox (" + inboxOwner.recipient_type + " " +
    inboxOwner.recipient_id + ")",
    m2
);

const m2Oldest = m2[m2.length - 1].created_at;

check(
    "M2",
    m2.length === Math.min(20, db.notifications.countDocuments(inboxFilter)) &&
    isSorted(m2.map(n => n.created_at.getTime()), true) &&
    db.notifications.countDocuments(
        Object.assign({ created_at: { $gt: m2Oldest } }, inboxFilter)
    ) <= m2.length
);

// ==========================================
// M3 - Available drivers nearby (non-trivial: geo + range)
// Purpose: matching, drivers AVAILABLE within 1 km of the pickup point
// that reported their position in the last 30 minutes.
// Parameters: point [lon, lat], reference time.
// Expected: location observations satisfying all three conditions.
// ==========================================

const m3 = db.driver_locations.find(
    {
        location: {
            $geoWithin: { $centerSphere: [center, 1 / 6378.1] }
        },
        availability: "AVAILABLE",
        timestamp: { $gte: fromTime, $lte: atTime }
    },
    { _id: 0, driver_id: 1, location: 1, timestamp: 1 }
).toArray();

show(
    "M3 - Available drivers within 1 km of " + JSON.stringify(center) +
    " between " + fromTime.toISOString() + " and " + atTime.toISOString(),
    m3
);

// Check: recompute without the geo operator, filtering distances in JS.
const m3Expected = db.driver_locations.find(
    {
        availability: "AVAILABLE",
        timestamp: { $gte: fromTime, $lte: atTime }
    }
).toArray().filter(
    d => distanceKm(center, d.location.coordinates) <= 1
);

check(
    "M3",
    m3.length > 0 && m3.length === m3Expected.length
);

// ==========================================
// M4 - Average pickup time by hour (non-trivial: aggregation)
// Purpose: operations analytics, minutes between DRIVER_ASSIGNED and
// TRIP_STARTED grouped by the hour of the assignment.
// Parameters: month interval [start, end).
// Expected: one row per hour with trip count and average minutes.
// ==========================================

const monthStart = ISODate("2026-10-01T00:00:00Z");
const monthEnd = ISODate("2026-11-01T00:00:00Z");

const m4 = db.trip_events.aggregate([
    { $match: {
        event_type: { $in: ["DRIVER_ASSIGNED", "TRIP_STARTED"] },
        timestamp: { $gte: monthStart, $lt: monthEnd }
    } },
    { $group: {
        _id: "$trip_id",
        events: { $push: { k: "$event_type", v: "$timestamp" } }
    } },
    { $project: { e: { $arrayToObject: "$events" } } },
    { $match: {
        "e.DRIVER_ASSIGNED": { $exists: true },
        "e.TRIP_STARTED": { $exists: true }
    } },
    { $group: {
        _id: { $hour: "$e.DRIVER_ASSIGNED" },
        trips: { $sum: 1 },
        average_pickup_minutes: { $avg: { $dateDiff: {
            startDate: "$e.DRIVER_ASSIGNED",
            endDate: "$e.TRIP_STARTED",
            unit: "minute"
        } } }
    } },
    { $sort: { _id: 1 } }
]).toArray();

show("M4 - Average pickup minutes by hour (October 2026)", m4);

// Check: the number of trips equals the intersection of the trip_ids
// that have each event type in the interval (computed with distinct()).
// trip_id values are returned as Long objects, so they are converted to
// numbers before being compared in a Set.
const assigned = new Set(db.trip_events.distinct("trip_id", {
    event_type: "DRIVER_ASSIGNED",
    timestamp: { $gte: monthStart, $lt: monthEnd }
}).map(Number));

const started = db.trip_events.distinct("trip_id", {
    event_type: "TRIP_STARTED",
    timestamp: { $gte: monthStart, $lt: monthEnd }
}).map(Number).filter(id => assigned.has(id));

check(
    "M4",
    m4.reduce((total, row) => total + row.trips, 0) === started.length &&
    m4.every(row => row.average_pickup_minutes >= 0)
);

// ==========================================
// M5 - Last known location of a driver (read)
// Purpose: show the current position of an assigned driver.
// Parameters: driver_id.
// Expected: the most recent location document of the driver.
// ==========================================

const m5 = db.driver_locations.find(
    { driver_id: driverId },
    { _id: 0 }
).sort({ timestamp: -1 }).limit(1).toArray();

show("M5 - Last known location (driver " + driverId + ")", m5);

const latest = db.driver_locations.aggregate([
    { $match: { driver_id: driverId } },
    { $group: { _id: null, latest: { $max: "$timestamp" } } }
]).toArray()[0].latest;

check(
    "M5",
    m5.length === 1 && m5[0].timestamp.getTime() === latest.getTime()
);

// ==========================================
// W1 - Record a driver location (write: insertOne)
// Purpose: periodic GPS update sent by the driver app.
// Expected: document accepted by the validator and readable.
// Reverted: the document is deleted.
// ==========================================

print("");
print("=== W1 - Record driver location ===");

const w1 = db.driver_locations.insertOne({
    driver_id: driverId,
    location: { type: "Point", coordinates: [-8.6291, 41.1579] },
    availability: "AVAILABLE",
    timestamp: new Date()
});

check(
    "W1",
    w1.acknowledged &&
    db.driver_locations.countDocuments({ _id: w1.insertedId }) === 1
);

db.driver_locations.deleteOne({ _id: w1.insertedId });

// ==========================================
// W2 - Mark the inbox as read (write: updateMany)
// Purpose: user opens the notification list.
// Expected: every UNREAD notification of the recipient becomes READ
// with read_at >= created_at (enforced by the validator).
// Reverted: the same documents are set back to UNREAD.
// ==========================================

print("");
print("=== W2 - Mark notifications as read ===");

const unreadIds = db.notifications.find(inboxFilter, { _id: 1 })
    .toArray().map(n => n._id);

const readAt = new Date();

const w2 = db.notifications.updateMany(
    inboxFilter,
    { $set: { status: "READ", read_at: readAt } }
);

print("Modified: " + w2.modifiedCount);

check(
    "W2",
    w2.modifiedCount === unreadIds.length &&
    db.notifications.countDocuments(inboxFilter) === 0 &&
    db.notifications.countDocuments({
        _id: { $in: unreadIds }, status: "READ", read_at: readAt
    }) === unreadIds.length
);

db.notifications.updateMany(
    { _id: { $in: unreadIds } },
    { $set: { status: "UNREAD" }, $unset: { read_at: "" } }
);

// ==========================================
// W3 - Append a trip event (write: insertOne)
// Purpose: event emitted when the trip state changes.
// Expected: event accepted and visible in the trip timeline.
// Reverted: the event is deleted.
// ==========================================

print("");
print("=== W3 - Append trip event ===");

const w3 = db.trip_events.insertOne({
    trip_id: tripId,
    event_type: "DRIVER_ARRIVING",
    timestamp: new Date(),
    location: { type: "Point", coordinates: [-8.6291, 41.1579] },
    metadata: { source: "04_operations.js" }
});

check(
    "W3",
    db.trip_events.countDocuments({ trip_id: tripId }) === m1.length + 1
);

db.trip_events.deleteOne({ _id: w3.insertedId });

// ------------------------------------------
// Summary
// ------------------------------------------

print("");
print("Checks passed: " + results.filter(Boolean).length +
      " / " + results.length);
print("All write operations were reverted.");

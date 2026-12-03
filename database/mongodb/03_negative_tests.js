
// ADMBD 2026/2027
// Group 17
// TVDE - MongoDB Negative Integrity Tests

db = db.getSiblingDB("tvde_operations");

const results = [];

function expectRejection(
    testName,
    collection,
    document
) {
    const testId = new ObjectId();

    document._id = testId;

    try {

        collection.insertOne(document);

        print(testName + " | FAIL | Document accepted");

        results.push(false);

    } catch (error) {

        if (error.code === 121) {

            print(testName + " | PASS");
            print("Error code: " + error.code);
            print("Error message: " + error.message);

            results.push(true);

        } else {

            print(testName + " | FAIL");
            print("Unexpected error: " + error.message);

            results.push(false);

        }

    } finally {

        // Remove the test document if it was inserted.

        collection.deleteOne({
            _id: testId
        });

    }
}


// ==========================================
// T09 - Missing driver_id
// ==========================================

expectRejection(
    "T09 - Missing driver identifier",
    db.driver_locations,
    {
        location: {
            type: "Point",
            coordinates: [-8.62, 41.15]
        },
        availability: "AVAILABLE",
        timestamp: new Date()
    }
);


// ==========================================
// T10 - Invalid availability
// ==========================================

expectRejection(
    "T10 - Invalid availability",
    db.driver_locations,
    {
        driver_id: NumberInt(1),
        location: {
            type: "Point",
            coordinates: [-8.62, 41.15]
        },
        availability: "INVALID",
        timestamp: new Date()
    }
);


// ==========================================
// T11 - Missing trip_id
// ==========================================

expectRejection(
    "T11 - Missing trip identifier",
    db.trip_events,
    {
        event_type: "TRIP_REQUESTED",
        timestamp: new Date(),
        metadata: {}
    }
);


// ==========================================
// T12 - Missing notification recipient
// ==========================================

expectRejection(
    "T12 - Missing notification recipient",
    db.notifications,
    {
        type: "TRIP_REQUESTED",
        message: "Integrity test notification",
        status: "UNREAD",
        created_at: new Date(),
        read_at: null
    }
);


// ==========================================
// Test summary
// ==========================================

const passed = results.filter(
    result => result === true
).length;

const failed = results.length - passed;

print("==============================");
print("MongoDB Negative Test Summary");
print("Tests executed: " + results.length);
print("Tests passed: " + passed);
print("Tests failed: " + failed);
print("==============================");

if (failed > 0) {
    throw new Error(
        "One or more integrity tests failed."
    );
}
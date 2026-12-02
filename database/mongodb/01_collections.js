// ADMBD 2026/2027
// Group 17
// Ride-Hailing Platform (TVDE)
// MongoDB Collection Schema
// Iteration 2

db = db.getSiblingDB("tvde_operations");

// ==========================================
// Collection 1: Driver Locations
// ==========================================

db.createCollection("driver_locations", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "driver_id",
                "location",
                "availability",
                "timestamp"
            ],
            properties: {
                driver_id: {
                    bsonType: ["int", "long"]
                },
                location: {
                    bsonType: "object",
                    required: ["type", "coordinates"],
                    properties: {
                        type: {
                            enum: ["Point"]
                        },
                        coordinates: {
                            bsonType: "array",
                            minItems: 2,
                            maxItems: 2,
                            items: {
                                bsonType: [
                                    "double", "int", "long"
                                ]
                            }
                        }
                    }
                },
                availability: {
                    enum: [
                        "AVAILABLE",
                        "BUSY",
                        "OFFLINE"
                    ]
                },
                timestamp: {
                    bsonType: "date"
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

// ==========================================
// Collection 2: Trip Events
// ==========================================

db.createCollection("trip_events", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "trip_id",
                "event_type",
                "timestamp"
            ],
            properties: {
                trip_id: {
                    bsonType: ["int", "long"]
                },
                event_type: {
                    bsonType: "string"
                },
                timestamp: {
                    bsonType: "date"
                },
                location: {
                    bsonType: ["object", "null"]
                },
                metadata: {
                    bsonType: "object"
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

// ==========================================
// Collection 3: Notifications
// ==========================================

db.createCollection("notifications", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "recipient_type",
                "recipient_id",
                "type",
                "message",
                "status",
                "created_at"
            ],
            properties: {
                recipient_type: {
                    enum: ["PASSENGER", "DRIVER"]
                },
                recipient_id: {
                    bsonType: ["int", "long"]
                },
                type: {
                    bsonType: "string"
                },
                message: {
                    bsonType: "string"
                },
                related_trip_id: {
                    bsonType: ["int", "long", "null"]
                },
                status: {
                    enum: ["UNREAD", "READ"]
                },
                created_at: {
                    bsonType: "date"
                },
                read_at: {
                    bsonType: ["date", "null"]
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

print("MongoDB collection creation completed.");
printjson(db.getCollectionNames().sort());
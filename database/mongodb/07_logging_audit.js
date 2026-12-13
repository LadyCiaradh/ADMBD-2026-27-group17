use tvde_operations

if (!db.getCollectionNames().includes("audit_records")) {
    db.createCollection("audit_records", {
        validator: {
            $jsonSchema: {
                bsonType: "object",
                required: ["timestamp", "actor", "operation", "database", "resource", "outcome"],
                properties: {
                    timestamp: { bsonType: "date" },
                    actor: { bsonType: "string" },
                    operation: { bsonType: "string" },
                    database: { bsonType: "string" },
                    resource: { bsonType: "string" },
                    outcome: { bsonType: "string" },
                    request_id: { bsonType: "string" },
                    details: { bsonType: "object" }
                }
            }
        },
        validationLevel: "strict",
        validationAction: "error"
    });
}

db.audit_records.createIndex(
    { timestamp: -1, actor: 1, operation: 1 },
    { name: "idx_audit_timeline" }
);

db.runCommand({ profile: 1, slowms: 100, sampleRate: 1.0 });
print("MongoDB audit collection and profiler configured");

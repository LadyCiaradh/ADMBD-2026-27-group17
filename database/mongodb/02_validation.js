// ADMBD 2026/2027
// Group 17
// Ride-Hailing Platform (TVDE)
// MongoDB Additional Validation Rules
// Iteration 2

db = db.getSiblingDB("tvde_operations");

// ==========================================
// Rule 1: Geographic coordinate validation
// ==========================================

function validCoordinates(path) {
    return {
        $cond: [
            { $isArray: path },
            {
                $cond: [
                    { $eq: [{ $size: path }, 2] },
                    {
                        $let: {
                            vars: {
                                longitude: {
                                    $arrayElemAt: [path, 0]
                                },
                                latitude: {
                                    $arrayElemAt: [path, 1]
                                }
                            },
                            in: {
                                $and: [
                                    { $isNumber: "$$longitude" },
                                    { $isNumber: "$$latitude" },

                                    { $gte: ["$$longitude", -180] },
                                    { $lte: ["$$longitude", 180] },

                                    { $gte: ["$$latitude", -90] },
                                    { $lte: ["$$latitude", 90] }
                                ]
                            }
                        }
                    },
                    false
                ]
            },
            false
        ]
    };
}

// ==========================================
// Helper: Extend existing collection validator
// ==========================================

function extendValidator(collectionName, additionalRule) {

    const info = db.getCollectionInfos({
        name: collectionName
    })[0];

    if (!info || !info.options.validator) {
        throw new Error(
            "Existing validator not found: " + collectionName
        );
    }

    const result = db.runCommand({
        collMod: collectionName,

        validator: {
            $and: [
                info.options.validator,
                additionalRule
            ]
        },

        validationLevel: "strict",
        validationAction: "error"
    });

    if (result.ok !== 1) {
        throw new Error(
            "Failed to update validator: " + collectionName
        );
    }

    print("Validator updated: " + collectionName);
}

// ==========================================
// Rule 2: Driver location coordinate limits
// ==========================================

extendValidator("driver_locations", {
    $expr: validCoordinates(
        "$location.coordinates"
    )
});

// ==========================================
// Rule 3: Optional trip event location
// ==========================================

extendValidator("trip_events", {
    $expr: {
        $cond: [
            {
                $eq: [
                    { $ifNull: ["$location", null] },
                    null
                ]
            },
            true,
            {
                $and: [
                    {
                        $eq: [
                            "$location.type",
                            "Point"
                        ]
                    },
                    validCoordinates(
                        "$location.coordinates"
                    )
                ]
            }
        ]
    }
});

// ==========================================
// Rule 4: Notification status and timestamps
// ==========================================

extendValidator("notifications", {
    $expr: {
        $or: [

            {
                $and: [
                    {
                        $eq: [
                            "$status",
                            "UNREAD"
                        ]
                    },
                    {
                        $eq: [
                            { $ifNull: ["$read_at", null] },
                            null
                        ]
                    }
                ]
            },

            {
                $and: [
                    {
                        $eq: [
                            "$status",
                            "READ"
                        ]
                    },
                    {
                        $eq: [
                            { $type: "$read_at" },
                            "date"
                        ]
                    },
                    {
                        $gte: [
                            "$read_at",
                            "$created_at"
                        ]
                    }
                ]
            }
        ]
    }
});

print("Additional MongoDB validation completed.");

from uuid import uuid4

from utils.database import (
    test_connection,
    candidates_collection
)


def run_database_test():

    print("\n========== HIREMATCH AI ==========")

    # Test connection
    if not test_connection():
        return

    # Create a temporary test candidate
    test_email = f"database_test_{uuid4().hex[:8]}@example.com"

    candidate = {
        "name": "Test Candidate",
        "email": test_email,
        "phone": "+91 9876543210",
        "skills": [
            "python",
            "java",
            "machine learning",
            "sql"
        ],
        "experience": "Fresher"
    }

    try:
        # Insert candidate
        result = candidates_collection.insert_one(candidate)

        print("\nCandidate inserted successfully!")
        print("Inserted ID:", result.inserted_id)

        # Retrieve candidate
        saved_candidate = candidates_collection.find_one(
            {"_id": result.inserted_id}
        )

        print("\nRetrieved Candidate:")
        print("Name:", saved_candidate["name"])
        print("Email:", saved_candidate["email"])
        print("Skills:", saved_candidate["skills"])

        # Remove temporary test record
        candidates_collection.delete_one(
            {"_id": result.inserted_id}
        )

        print("\nTest candidate deleted successfully!")
        print("Database test completed!")

    except Exception as error:
        print("\nDatabase test failed:", error)


if __name__ == "__main__":
    run_database_test()

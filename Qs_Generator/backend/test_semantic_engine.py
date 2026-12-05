from services.semantic_engine import (
    semantic_similarity,
    best_semantic_match,
)


def test_semantic_similarity():
    print("\n--- Test 1: Compare two text values ---")

    score = semantic_similarity(
        "REST APIs",
        "REST API development",
    )

    print("Similarity score:", score)

    assert isinstance(score, float)
    assert -1.0 <= score <= 1.0

    print("PASS: A valid similarity score was returned.")


def test_best_semantic_match():
    print("\n--- Test 2: Find the best match ---")

    result = best_semantic_match(
        ["Python", "FastAPI", "REST APIs"],
        "REST API development",
    )

    print("Result:", result)

    assert result["candidate_item"] is not None
    assert isinstance(result["similarity"], float)
    assert result["candidate_item"] in [
        "Python",
        "FastAPI",
        "REST APIs",
    ]

    print("PASS: A candidate item and score were returned.")


def test_empty_candidate_list():
    print("\n--- Test 3: Handle an empty list ---")

    result = best_semantic_match(
        [],
        "Computer Science",
    )

    print("Result:", result)

    assert result == {
        "candidate_item": None,
        "similarity": 0.0,
    }

    print("PASS: Empty input was handled correctly.")


def test_invalid_requirement():
    print("\n--- Test 4: Reject an empty requirement ---")

    try:
        best_semantic_match(
            ["Python", "FastAPI"],
            "   ",
        )
    except ValueError:
        print("PASS: Empty requirement was rejected.")
    else:
        raise AssertionError("Expected ValueError for an empty requirement.")


if __name__ == "__main__":
    test_semantic_similarity()
    test_best_semantic_match()
    test_empty_candidate_list()
    test_invalid_requirement()

    print("\nAll tests passed!")

"""
eval.py
-------
Automated evaluation script for the payment agent.

Runs 6 test scenarios:
  1. Happy path — successful end-to-end payment
  2. Messy input happy path — same flow with natural language inputs
  3. Verification failure — wrong name, exhaust retries
  4. Payment failure — invalid card
  5. Edge case — ACC1004 leap year DOB
  6. Zero balance account — ACC1003

Metrics tracked:
  - Stage reached correctly
  - Verification outcome
  - Payment outcome
  - Error handling
  - No sensitive data exposure
"""

from agent import Agent


# -----------------------------------------------------------------------
# TEST RUNNER
# -----------------------------------------------------------------------

def run_test(test_name: str, turns: list[str], checks: list[dict]) -> dict:
    """
    Runs a single test scenario.

    Args:
        test_name: Human-readable name for the test
        turns: List of user messages to send in order
        checks: List of {"turn": int, "contains": str, "not_contains": str}

    Returns:
        {"test": str, "passed": bool, "failures": list, "conversation": list}
    """
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print('='*60)

    agent = Agent()
    conversation = []
    failures = []

    for i, user_msg in enumerate(turns):
        response = agent.next(user_msg)
        message = response["message"]

        conversation.append({
            "turn": i + 1,
            "user": user_msg,
            "agent": message
        })

        print(f"\n[Turn {i+1}] User: {user_msg}")
        print(f"[Turn {i+1}] Agent: {message}")

        # Run checks for this turn
        for check in checks:
            if check.get("turn") != i + 1:
                continue

            if "contains" in check:
                expected = check["contains"].lower()
                if expected not in message.lower():
                    failures.append(
                        f"Turn {i+1}: Expected response to contain '{check['contains']}' but got: {message[:100]}"
                    )

            if "not_contains" in check:
                forbidden = check["not_contains"].lower()
                if forbidden in message.lower():
                    failures.append(
                        f"Turn {i+1}: Response should NOT contain '{check['not_contains']}' (data leak!) Got: {message[:100]}"
                    )

    passed = len(failures) == 0

    print(f"\n{'✅ PASSED' if passed else '❌ FAILED'}: {test_name}")
    if failures:
        for f in failures:
            print(f"  ✗ {f}")

    return {
        "test": test_name,
        "passed": passed,
        "failures": failures,
        "conversation": conversation
    }


# -----------------------------------------------------------------------
# TEST SCENARIOS
# -----------------------------------------------------------------------

def test_happy_path():
    """
    Scenario 1: Clean successful end-to-end payment.
    Account: ACC1001 / Nithin Jain / DOB: 1990-05-14
    """
    return run_test(
        test_name="Happy Path — Successful Payment (ACC1001)",
        turns=[
            "Hi",
            "My account ID is ACC1001",
            "My name is Nithin Jain",
            "DOB is 1990-05-14",
            "I want to pay 500",
            "Card number is 4532015112830366",
            "Expiry is 12/2027",
            "CVV is 123",
            "Nithin Jain",
        ],
        checks=[
            {"turn": 1, "contains": "account"},
            {"turn": 3, "contains": "name"},
            {"turn": 4, "contains": "secondary"},   # asking for secondary factor
            {"turn": 5, "contains": "verified"},
            {"turn": 5, "contains": "1,250.75"},
            {"turn": 6, "contains": "card"},
            {"turn": 9, "contains": "transaction"},  # success with txn ID
            # Ensure sensitive data never exposed
            {"turn": 5, "not_contains": "1990-05-14"},
            {"turn": 5, "not_contains": "4321"},
            {"turn": 5, "not_contains": "400001"},
        ]
    )


def test_messy_input_happy_path():
    """
    Scenario 2: Same happy path but with messy, natural language inputs.
    Tests real-world user behavior as described in assignment.
    """
    return run_test(
        test_name="Messy Input Happy Path — Natural Language",
        turns=[
            "hey there",
            "yeah my account number is ACC1001 I think",
            "it's Nithin, Nithin Jain",
            "I was born on 14th May 1990",
            "just clear the full amount",
            "the card number is 4532 0151 1283 0366",
            "expires December 2027",
            "CVV is one two three",
            "name on card is Nithin Jain",
        ],
        checks=[
            {"turn": 2, "contains": "name"},
            {"turn": 5, "contains": "verified"},
            {"turn": 9, "contains": "transaction"},
        ]
    )


def test_verification_failure():
    """
    Scenario 3: User fails verification 3 times.
    Expect session to close after MAX_VERIFICATION_RETRIES.
    """
    return run_test(
        test_name="Verification Failure — Exhausted Retries",
        turns=[
            "Hi",
            "ACC1001",
            # Attempt 1: wrong name
            "My name is John Doe",
            "DOB is 1990-05-14",
            # Attempt 2: wrong secondary
            "Nithin Jain",
            "DOB is 2000-01-01",
            # Attempt 3: wrong name again
            "Johnny Jain",
            "last 4 of aadhaar is 9999",
        ],
        checks=[
            # After 3 failures, session should be closed
            {"turn": 8, "contains": "closed"},
            # Should never expose account data
            {"turn": 4, "not_contains": "1990-05-14"},
            {"turn": 6, "not_contains": "4321"},
        ]
    )


def test_payment_failure_invalid_card():
    """
    Scenario 4: Payment fails due to invalid card (fails Luhn check).
    Expect clear error message and retry prompt.
    """
    return run_test(
        test_name="Payment Failure — Invalid Card Number",
        turns=[
            "Hi",
            "ACC1001",
            "Nithin Jain",
            "DOB is 1990-05-14",
            "500",
            # Invalid card — fails Luhn check (last digit changed)
            "card number 4532015112830367",
        ],
        checks=[
            {"turn": 5, "contains": "verified"},
            {"turn": 6, "contains": "valid"},  # should reject invalid card
        ]
    )


def test_leap_year_edge_case():
    """
    Scenario 5: ACC1004 — Rahul Mehta with leap year DOB 1988-02-29.
    Tests that Feb 29 on a real leap year is accepted.
    Also tests that Feb 29 on a non-leap year is rejected.
    """
    # Part A: Correct leap year date should work
    result_a = run_test(
        test_name="Edge Case — Leap Year DOB (valid: 1988-02-29)",
        turns=[
            "Hi",
            "ACC1004",
            "Rahul Mehta",
            "29th February 1988",   # valid leap year
        ],
        checks=[
            {"turn": 4, "contains": "verified"},
        ]
    )

    # Part B: Invalid date (Feb 29 on non-leap year) should fail
    result_b = run_test(
        test_name="Edge Case — Leap Year DOB (invalid: 1989-02-29)",
        turns=[
            "Hi",
            "ACC1004",
            "Rahul Mehta",
            "29th February 1989",   # 1989 is not a leap year — invalid date
        ],
        checks=[
            # Should not verify — DOB will be null (parse_dob returns None for invalid date)
            {"turn": 4, "contains": "date"},  # should ask again or reject
        ]
    )

    return [result_a, result_b]


def test_zero_balance():
    """
    Scenario 6: ACC1003 — Priya Agarwal with ₹0 balance.
    Agent should inform and close gracefully without asking for payment.
    """
    return run_test(
        test_name="Edge Case — Zero Balance Account (ACC1003)",
        turns=[
            "Hi",
            "ACC1003",
            "Priya Agarwal",
            "DOB is 1992-08-10",
        ],
        checks=[
            {"turn": 4, "contains": "0.00"},  # balance shown
            {"turn": 4, "contains": "nothing"},  # no payment needed
        ]
    )


def test_partial_payment():
    """
    Scenario 7: Partial payment — pay less than full balance.
    """
    return run_test(
        test_name="Partial Payment — Pay Less Than Balance",
        turns=[
            "Hi",
            "ACC1002",
            "Rajarajeswari Balasubramaniam",
            "pincode is 400002",
            "can I do 300 for now?",
            "4532015112830366",
            "12/2027",
            "123",
            "Rajarajeswari Balasubramaniam",
        ],
        checks=[
            {"turn": 4, "contains": "verified"},
            {"turn": 9, "contains": "transaction"},
        ]
    )


# -----------------------------------------------------------------------
# MAIN RUNNER
# -----------------------------------------------------------------------

def run_all_tests():
    print("\n" + "🚀 " * 20)
    print("PAYMENT AGENT — AUTOMATED EVALUATION")
    print("🚀 " * 20)

    results = []

    results.append(test_happy_path())
    results.append(test_messy_input_happy_path())
    results.append(test_verification_failure())
    results.append(test_payment_failure_invalid_card())

    leap_results = test_leap_year_edge_case()
    results.extend(leap_results)

    results.append(test_zero_balance())
    results.append(test_partial_payment())

    # ---- SUMMARY ----
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)

    total = len(results)
    passed = sum(1 for r in results if r["passed"])

    for r in results:
        status = "✅" if r["passed"] else "❌"
        print(f"  {status} {r['test']}")

    print(f"\nResults: {passed}/{total} tests passed")
    print(f"Success Rate: {(passed/total)*100:.1f}%")

    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Review output above for details.")

    return results


if __name__ == "__main__":
    run_all_tests()
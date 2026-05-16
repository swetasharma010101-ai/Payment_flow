"""
tools.py
--------
Handles all external API calls to the payment backend.
Two functions:
  1. lookup_account  - fetches account details by account ID
  2. process_payment - submits card payment against an account
"""

import requests

BASE_URL = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"


def lookup_account(account_id: str) -> dict:
    """
    Calls POST /api/lookup-account with the given account_id.

    Returns on success (200):
        {
            "account_id": "ACC1001",
            "full_name": "Nithin Jain",
            "dob": "1990-05-14",
            "aadhaar_last4": "4321",
            "pincode": "400001",
            "balance": 1250.75
        }

    Returns on failure:
        {
            "error": True,
            "error_code": "account_not_found" | "network_error" | "server_error",
            "message": "<human readable message>"
        }

    Edge cases handled:
        - Network timeouts (10s timeout set)
        - Non-200 HTTP responses
        - Malformed JSON responses
    """
    url = f"{BASE_URL}/api/lookup-account"
    payload = {"account_id": account_id}

    try:
        response = requests.post(url, json=payload, timeout=10)

        # Account found
        if response.status_code == 200:
            return response.json()

        # Account not found
        if response.status_code == 404:
            return {
                "error": True,
                "error_code": "account_not_found",
                "message": "No account found with the provided account ID."
            }

        # Any other HTTP error (500, 503, etc.)
        return {
            "error": True,
            "error_code": "server_error",
            "message": f"Server returned an unexpected error (HTTP {response.status_code}). Please try again later."
        }

    except requests.exceptions.Timeout:
        return {
            "error": True,
            "error_code": "network_error",
            "message": "The request timed out. Please check your connection and try again."
        }

    except requests.exceptions.ConnectionError:
        return {
            "error": True,
            "error_code": "network_error",
            "message": "Could not connect to the server. Please check your internet connection."
        }

    except Exception as e:
        return {
            "error": True,
            "error_code": "unknown_error",
            "message": f"An unexpected error occurred: {str(e)}"
        }


def process_payment(account_id: str, amount: float, card: dict) -> dict:
    """
    Calls POST /api/process-payment with full card and account details.

    card dict must contain:
        {
            "cardholder_name": str,
            "card_number": str,       # 16 digits, no spaces
            "cvv": str,               # 3 or 4 digits
            "expiry_month": int,      # 1-12
            "expiry_year": int        # e.g. 2027
        }

    Returns on success (200):
        {
            "success": True,
            "transaction_id": "txn_xxxx"
        }

    Returns on failure (422 or other):
        {
            "success": False,
            "error_code": "insufficient_balance" | "invalid_card" |
                          "invalid_cvv" | "invalid_expiry" | "invalid_amount",
            "message": "<human readable message>"
        }

    Edge cases handled:
        - Network timeouts
        - Unexpected HTTP status codes
        - Missing fields in response
    """
    url = f"{BASE_URL}/api/process-payment"

    payload = {
        "account_id": account_id,
        "amount": amount,
        "payment_method": {
            "type": "card",
            "card": {
                "cardholder_name": card["cardholder_name"],
                "card_number": card["card_number"],
                "cvv": card["cvv"],
                "expiry_month": card["expiry_month"],
                "expiry_year": card["expiry_year"]
            }
        }
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        data = response.json()

        # Payment successful
        if response.status_code == 200 and data.get("success"):
            return {
                "success": True,
                "transaction_id": data.get("transaction_id", "N/A")
            }

        # Payment failed with known error code
        if response.status_code == 422 or not data.get("success", True):
            error_code = data.get("error_code", "unknown_error")

            # Map error codes to human-friendly messages
            error_messages = {
                "insufficient_balance": "The payment amount exceeds the outstanding balance.",
                "invalid_amount": "The payment amount is invalid (must be positive with max 2 decimal places).",
                "invalid_card": "The card number is invalid. Please check and re-enter.",
                "invalid_cvv": "The CVV entered is incorrect. Please re-enter.",
                "invalid_expiry": "The card expiry is invalid or the card has expired."
            }

            return {
                "success": False,
                "error_code": error_code,
                "message": error_messages.get(error_code, f"Payment failed: {error_code}")
            }

        # Unexpected response
        return {
            "success": False,
            "error_code": "server_error",
            "message": f"Unexpected server response (HTTP {response.status_code}). Please try again."
        }

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error_code": "network_error",
            "message": "Payment request timed out. Please try again."
        }

    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error_code": "network_error",
            "message": "Could not reach the payment server. Please check your connection."
        }

    except Exception as e:
        return {
            "success": False,
            "error_code": "unknown_error",
            "message": f"An unexpected error occurred during payment: {str(e)}"
        }
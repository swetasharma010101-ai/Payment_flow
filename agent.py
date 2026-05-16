"""
agent.py
--------
Core payment collection AI agent.

Architecture:
  - Gemini Flash handles natural language understanding (extracting structured
    data from messy user input, and generating friendly responses)
  - A deterministic state machine drives the conversation flow
  - validator.py handles all input parsing and business logic validation
  - tools.py handles all external API calls

Conversation Stages (state machine):
  greeting          → ask for account ID
  account_lookup    → call lookup API, handle errors
  verification      → collect name + secondary factor, verify identity
  balance_share     → show balance, ask for payment amount
  card_collection   → collect card number, expiry, CVV, cardholder name
  payment           → call payment API, show result
  closed            → conversation ended

Guardrails:
  - Max 3 verification retries before terminating
  - Never expose DOB, Aadhaar, or Pincode to user
  - Never skip verification before payment
  - Validate all inputs before API calls
  - Handle all API error codes with clear messages
"""

import os
import json
import re
from dotenv import load_dotenv
import google.generativeai as genai

from tools import lookup_account, process_payment
from validator import (
    parse_account_id, parse_dob, parse_aadhaar_last4, parse_pincode,
    parse_amount, parse_card_number, parse_cvv, parse_expiry,
    clean_name, verify_identity, validate_amount, luhn_check
)

# Load environment variables from .env file
load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Max verification attempts before closing conversation
MAX_VERIFICATION_RETRIES = 3

# Max card entry retries
MAX_CARD_RETRIES = 3


class Agent:
    """
    Payment collection agent implementing the required interface.

    Usage:
        agent = Agent()
        response = agent.next("Hi there")
        print(response["message"])
    """

    def __init__(self):
        """Initialize agent with empty state and Gemini model."""
        self.model = genai.GenerativeModel("gemini-1.5-flash")
        self._reset_state()

    def _reset_state(self):
        """Reset all conversation state to initial values."""
        self.state = {
            # Current stage of the conversation
            "stage": "greeting",

            # Account info (from user input)
            "account_id": None,

            # Account data (from API — never expose to user)
            "account_data": None,

            # Verification tracking
            "verified": False,
            "verification_retries": 0,
            "provided_name": None,
            "provided_dob": None,
            "provided_aadhaar": None,
            "provided_pincode": None,

            # Payment info
            "payment_amount": None,
            "card": {
                "card_number": None,
                "cvv": None,
                "expiry_month": None,
                "expiry_year": None,
                "cardholder_name": None,
            },
            "card_retries": 0,

            # Transaction result
            "transaction_id": None,

            # Full conversation history for Gemini context
            "history": []
        }

    # -----------------------------------------------------------------------
    # PUBLIC INTERFACE
    # -----------------------------------------------------------------------

    def next(self, user_input: str) -> dict:
        """
        Process one turn of the conversation.

        Args:
            user_input: The user's message as a plain string.

        Returns:
            {"message": str}
        """
        # Add user message to history
        self.state["history"].append({
            "role": "user",
            "content": user_input
        })

        # Route to correct stage handler
        stage = self.state["stage"]

        if stage == "greeting":
            response = self._handle_greeting(user_input)
        elif stage == "account_lookup":
            response = self._handle_account_lookup(user_input)
        elif stage == "verification":
            response = self._handle_verification(user_input)
        elif stage == "balance_share":
            response = self._handle_balance_share(user_input)
        elif stage == "card_collection":
            response = self._handle_card_collection(user_input)
        elif stage == "payment":
            response = self._handle_payment(user_input)
        elif stage == "closed":
            response = self._handle_closed()
        else:
            response = "I'm sorry, something went wrong. Please start a new conversation."

        # Add agent response to history
        self.state["history"].append({
            "role": "agent",
            "content": response
        })

        return {"message": response}

    # -----------------------------------------------------------------------
    # STAGE HANDLERS
    # -----------------------------------------------------------------------

    def _handle_greeting(self, user_input: str) -> str:
        """
        Stage: greeting
        Goal: Welcome user and ask for account ID.
        Immediately try to extract account ID if provided in first message.
        """
        # Try to extract account ID even from first message
        # (user might say "Hi, my account is ACC1001")
        account_id = self._extract_account_id_with_llm(user_input)

        if account_id:
            # User already gave account ID in greeting
            self.state["account_id"] = account_id
            self.state["stage"] = "account_lookup"
            return self._do_account_lookup()

        # No account ID yet — welcome and ask
        self.state["stage"] = "account_lookup"
        return (
            "Hello! Welcome to the payment collection service. 👋\n\n"
            "I'm here to help you view your outstanding balance and make a payment.\n\n"
            "To get started, could you please share your **account ID**?"
        )

    def _handle_account_lookup(self, user_input: str) -> str:
        """
        Stage: account_lookup
        Goal: Extract account ID from user input and call lookup API.
        """
        account_id = self._extract_account_id_with_llm(user_input)

        if not account_id:
            return (
                "I couldn't find a valid account ID in your message. "
                "Account IDs usually look like ACC1001 or ACC1002. "
                "Could you please share your account ID?"
            )

        self.state["account_id"] = account_id
        return self._do_account_lookup()

    def _do_account_lookup(self) -> str:
        """Calls the lookup API and transitions to verification stage."""
        account_id = self.state["account_id"]
        result = lookup_account(account_id)

        if result.get("error"):
            error_code = result.get("error_code")
            if error_code == "account_not_found":
                # Reset account ID so user can retry
                self.state["account_id"] = None
                return (
                    f"I couldn't find an account with ID **{account_id}**. "
                    "Please double-check and share your account ID again."
                )
            else:
                # Network or server error
                self.state["account_id"] = None
                return (
                    f"I ran into a technical issue while looking up your account: "
                    f"{result.get('message')} Please try again."
                )

        # Account found — store data securely (never expose to user)
        self.state["account_data"] = result
        self.state["stage"] = "verification"

        return (
            f"I found your account. For security, I need to verify your identity before proceeding.\n\n"
            f"Could you please tell me your **full name** as registered on the account?"
        )

    def _handle_verification(self, user_input: str) -> str:
        """
        Stage: verification
        Goal: Collect name + one secondary factor (DOB, Aadhaar last 4, or Pincode).
        Enforce max retry limit.
        Never expose account data to user.
        """
        # Check retry limit
        if self.state["verification_retries"] >= MAX_VERIFICATION_RETRIES:
            self.state["stage"] = "closed"
            return (
                "I'm sorry, but I've been unable to verify your identity after multiple attempts. "
                "For your security, this session has been closed. "
                "Please contact customer support if you need further assistance."
            )

        account_data = self.state["account_data"]

        # Use LLM to extract structured verification data from messy input
        extracted = self._extract_verification_data_with_llm(user_input)

        # Update state with any newly provided info (don't overwrite existing)
        if extracted.get("name") and not self.state["provided_name"]:
            self.state["provided_name"] = clean_name(extracted["name"])

        if extracted.get("dob") and not self.state["provided_dob"]:
            parsed_dob = parse_dob(extracted["dob"])
            if parsed_dob:
                self.state["provided_dob"] = parsed_dob

        if extracted.get("aadhaar_last4") and not self.state["provided_aadhaar"]:
            parsed_aadhaar = parse_aadhaar_last4(extracted["aadhaar_last4"])
            if parsed_aadhaar:
                self.state["provided_aadhaar"] = parsed_aadhaar

        if extracted.get("pincode") and not self.state["provided_pincode"]:
            parsed_pincode = parse_pincode(extracted["pincode"])
            if parsed_pincode:
                self.state["provided_pincode"] = parsed_pincode

        # Also run direct parsers on raw input as fallback
        if not self.state["provided_name"]:
            raw_name = clean_name(user_input)
            if len(raw_name.split()) >= 2:  # at least first + last name
                self.state["provided_name"] = raw_name

        if not self.state["provided_dob"]:
            dob = parse_dob(user_input)
            if dob:
                self.state["provided_dob"] = dob

        if not self.state["provided_aadhaar"]:
            aadhaar = parse_aadhaar_last4(user_input)
            if aadhaar:
                self.state["provided_aadhaar"] = aadhaar

        if not self.state["provided_pincode"]:
            pincode = parse_pincode(user_input)
            if pincode:
                self.state["provided_pincode"] = pincode

        # Check if we have enough to attempt verification
        has_name = bool(self.state["provided_name"])
        has_secondary = any([
            self.state["provided_dob"],
            self.state["provided_aadhaar"],
            self.state["provided_pincode"]
        ])

        if not has_name:
            return "Could you please share your **full name** as registered on the account?"

        if not has_secondary:
            return (
                f"Thank you, I have your name. Now I need one more piece of information to verify your identity.\n\n"
                f"Could you provide one of the following:\n"
                f"• Your **date of birth**\n"
                f"• The **last 4 digits** of your Aadhaar\n"
                f"• Your **pincode**"
            )

        # Attempt verification
        result = verify_identity(
            account_data=account_data,
            provided_name=self.state["provided_name"],
            provided_dob=self.state["provided_dob"],
            provided_aadhaar=self.state["provided_aadhaar"],
            provided_pincode=self.state["provided_pincode"]
        )

        if result["verified"]:
            # SUCCESS — handle zero balance immediately or move to payment prompt
            self.state["verified"] = True
            balance = account_data["balance"]
            if balance == 0:
                self.state["stage"] = "closed"
                return (
                    "Your account has an outstanding balance of **₹0.00**. "
                    "There is nothing to pay at this time. "
                    "Thank you for using our service! Have a great day. 😊"
                )

            self.state["stage"] = "balance_share"
            return (
                f"✅ Identity verified successfully with your secondary factor!\n\n"
                f"Your outstanding balance is **₹{balance:,.2f}**.\n\n"
                f"How much would you like to pay? "
                f"You can pay the full amount or a partial amount."
            )

        # Verification failed — increment retry count
        self.state["verification_retries"] += 1
        retries_left = MAX_VERIFICATION_RETRIES - self.state["verification_retries"]

        # Reset provided data for fresh retry
        self.state["provided_name"] = None
        self.state["provided_dob"] = None
        self.state["provided_aadhaar"] = None
        self.state["provided_pincode"] = None

        reason = result["reason"]

        if retries_left <= 0:
            self.state["stage"] = "closed"
            return (
                "I'm sorry, but I've been unable to verify your identity. "
                "For your security, this session has been closed. "
                "Please contact customer support if you need further assistance."
            )

        if reason == "name_mismatch":
            return (
                f"I wasn't able to verify your identity. The name provided doesn't match our records. "
                f"Please try again ({retries_left} attempt{'s' if retries_left > 1 else ''} remaining).\n\n"
                f"Could you please provide your **full name** as it appears on your account?"
            )

        return (
            f"I wasn't able to verify your identity with the information provided. "
            f"Please try again ({retries_left} attempt{'s' if retries_left > 1 else ''} remaining).\n\n"
            f"Please share your **full name** and one of: date of birth, Aadhaar last 4, or pincode."
        )

    def _handle_balance_share(self, user_input: str) -> str:
        """
        Stage: balance_share
        Goal: Parse payment amount from user input, validate it.
        """
        # Safety check — should never reach here without verification
        if not self.state["verified"]:
            self.state["stage"] = "verification"
            return "I need to verify your identity first. Could you please provide your full name?"

        balance = self.state["account_data"]["balance"]

        # Edge case: zero balance
        if balance == 0:
            self.state["stage"] = "closed"
            return (
                "Your account has an outstanding balance of **₹0.00**. "
                "There is nothing to pay at this time. "
                "Thank you for using our service! Have a great day. 😊"
            )

        amount = parse_amount(user_input, balance)

        if amount is None:
            return (
                f"I couldn't understand the amount. Your outstanding balance is **₹{balance:,.2f}**.\n"
                f"How much would you like to pay? For example: '500', 'full amount', or '₹1000'."
            )

        validation = validate_amount(amount, balance)
        if not validation["valid"]:
            return f"⚠️ {validation['reason']} Please enter a valid amount."

        self.state["payment_amount"] = amount
        self.state["stage"] = "card_collection"

        return (
            f"Your identity has been verified. You'd like to pay **₹{amount:,.2f}** against your outstanding balance of **₹{balance:,.2f}**.\n\n"
            f"Now I'll need your card details to process the payment.\n\n"
            f"Please share your **card number** (the 16-digit number on the front of your card)."
        )

    def _handle_card_collection(self, user_input: str) -> str:
        """
        Stage: card_collection
        Goal: Collect card number, expiry, CVV, cardholder name.
        Validate each field before accepting.
        """
        card = self.state["card"]

        # Use LLM to extract card fields from messy input
        extracted = self._extract_card_data_with_llm(user_input)

        # ---- CARD NUMBER ----
        if not card["card_number"]:
            raw = extracted.get("card_number") or user_input
            card_number = parse_card_number(raw)

            if card_number:
                # Validate with Luhn check
                if not luhn_check(card_number):
                    self.state["card_retries"] += 1
                    if self.state["card_retries"] >= MAX_CARD_RETRIES:
                        self.state["stage"] = "closed"
                        return (
                            "I've been unable to process your card details after multiple attempts. "
                            "Please try again later or use a different payment method."
                        )
                    return (
                        "⚠️ That card number doesn't appear to be valid. "
                        "Please double-check and re-enter your 16-digit card number."
                    )
                card["card_number"] = card_number

        # ---- EXPIRY ----
        if card["card_number"] and not card["expiry_month"]:
            raw = extracted.get("expiry") or user_input
            expiry = parse_expiry(raw)

            if expiry:
                card["expiry_month"], card["expiry_year"] = expiry
            else:
                # Check if user tried to give expiry but it's expired or invalid
                if re.search(r'\b(expir|expiry|expires)\b|exp[:\s]', user_input.lower()):
                    return (
                        "⚠️ I couldn't read that expiry date, or the card may be expired. "
                        "Please enter the expiry as MM/YYYY (e.g., 12/2027)."
                    )
                return "What is the **expiry date** on your card? (e.g., 12/2027 or December 2027)"

        # ---- CVV ----
        if card["expiry_month"] and not card["cvv"]:
            raw = extracted.get("cvv") or user_input
            cvv = parse_cvv(raw)

            if cvv:
                if len(cvv) not in (3, 4):
                    return "⚠️ CVV should be 3 digits (4 for Amex). Please re-enter your CVV."
                card["cvv"] = cvv
            else:
                return "What is the **CVV** on your card? (the 3-digit security code on the back)"

        # ---- CARDHOLDER NAME ----
        if card["cvv"] and not card["cardholder_name"]:
            raw = extracted.get("cardholder_name") or user_input
            if extracted.get("cardholder_name"):
                name = clean_name(raw).strip()
                if name and len(name) >= 2:
                    card["cardholder_name"] = name
                else:
                    return "What is the **name on your card**? (as printed on the front)"
            else:
                # Accept a plain name if it looks like a real cardholder name
                if re.search(r'\b(name on card|cardholder|full name|as printed|my name is)\b', user_input, re.IGNORECASE) \
                        or (len(user_input.split()) >= 2 and re.search(r'[A-Za-z]', user_input) \
                            and not re.search(r'\b(cvv|cvc|expiry|expir|card number|number|pay|amount|₹|\d{3,4})\b', user_input.lower())):
                    name = clean_name(raw).strip()
                    if name and len(name) >= 2:
                        card["cardholder_name"] = name
                    else:
                        return "What is the **name on your card**? (as printed on the front)"
                else:
                    return "What is the **name on your card**? (as printed on the front)"

        # ---- CHECK IF ALL FIELDS COLLECTED ----
        all_collected = all([
            card["card_number"],
            card["expiry_month"],
            card["cvv"],
            card["cardholder_name"]
        ])

        if all_collected:
            # Move to payment stage
            self.state["stage"] = "payment"
            return self._do_payment()

        # Ask for next missing field
        if not card["card_number"]:
            return "Please share your **16-digit card number**."
        if not card["expiry_month"]:
            return "What is the **expiry date** on your card? (e.g., 12/2027)"
        if not card["cvv"]:
            return "What is the **CVV** on your card?"
        if not card["cardholder_name"]:
            return "What is the **name on your card**?"

        return "I need a few more card details. Could you please share your card number?"

    def _do_payment(self) -> str:
        """Calls the payment API and returns result message."""
        account_id = self.state["account_id"]
        amount = self.state["payment_amount"]
        card = self.state["card"]

        result = process_payment(account_id, amount, card)

        if result["success"]:
            txn_id = result["transaction_id"]
            self.state["transaction_id"] = txn_id
            self.state["stage"] = "closed"
            balance = self.state["account_data"]["balance"]

            return (
                f"✅ **Payment Successful!**\n\n"
                f"**Amount Paid:** ₹{amount:,.2f}\n"
                f"**Transaction ID:** {txn_id}\n\n"
                f"Thank you for your payment! Here's a summary:\n"
                f"• Account: {account_id}\n"
                f"• Amount: ₹{amount:,.2f}\n"
                f"• Status: Successful\n"
                f"• Reference: {txn_id}\n\n"
                f"Please save your transaction ID for your records. "
                f"Have a great day! 😊"
            )

        # Payment failed
        error_code = result.get("error_code")
        message = result.get("message", "Payment failed.")

        # Determine if error is user-fixable or terminal
        fixable_errors = {"invalid_card", "invalid_cvv", "invalid_expiry"}
        terminal_errors = {"insufficient_balance", "network_error", "server_error"}

        if error_code in fixable_errors:
            self.state["card_retries"] += 1
            if self.state["card_retries"] >= MAX_CARD_RETRIES:
                self.state["stage"] = "closed"
                return (
                    f"⚠️ Payment failed: {message}\n\n"
                    "I've been unable to process your payment after multiple attempts. "
                    "Please try again later or contact support."
                )

            # Reset card data for retry
            self.state["card"] = {
                "card_number": None, "cvv": None,
                "expiry_month": None, "expiry_year": None,
                "cardholder_name": None
            }
            self.state["stage"] = "card_collection"
            return (
                f"⚠️ Payment failed: {message}\n\n"
                "Let's try again. Please re-enter your **card number**."
            )

        if error_code == "insufficient_balance":
            # Let user try a different amount
            self.state["stage"] = "balance_share"
            balance = self.state["account_data"]["balance"]
            return (
                f"⚠️ {message}\n\n"
                f"Your outstanding balance is **₹{balance:,.2f}**. "
                f"Please enter an amount equal to or less than this."
            )

        # Terminal error
        self.state["stage"] = "closed"
        return (
            f"⚠️ Payment could not be completed: {message}\n\n"
            "We're sorry for the inconvenience. Please try again later or contact customer support."
        )

    def _handle_payment(self, user_input: str) -> str:
        """Stage: payment — trigger payment (usually auto-called)."""
        return self._do_payment()

    def _handle_closed(self) -> str:
        """Stage: closed — conversation has ended."""
        return (
            "This session has been closed. "
            "If you need further assistance, please start a new conversation. "
            "Thank you! 😊"
        )

    # -----------------------------------------------------------------------
    # LLM HELPERS — Gemini Flash for natural language extraction
    # -----------------------------------------------------------------------

    def _call_gemini(self, prompt: str) -> str:
        """
        Calls Gemini Flash with a prompt and returns the text response.
        Falls back to empty string on any error.
        """
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            # Fail silently — fallback to deterministic parsers
            return ""

    def _extract_account_id_with_llm(self, user_input: str) -> str | None:
        """
        Uses Gemini to extract account ID from messy input.
        Falls back to regex parser if LLM fails.
        """
        # First try fast regex
        account_id = parse_account_id(user_input)
        if account_id:
            return account_id

        # Ask Gemini
        prompt = f"""Extract the account ID from this message. 
Account IDs follow the pattern: letters followed by numbers (e.g., ACC1001, ACC1002).
Message: "{user_input}"

Reply with ONLY the account ID in uppercase (e.g., ACC1001), or reply with "NONE" if no account ID is present.
Do not include any other text."""

        result = self._call_gemini(prompt)
        if result and result != "NONE" and re.match(r'^[A-Z]+\d+$', result):
            return result

        return None

    def _extract_verification_data_with_llm(self, user_input: str) -> dict:
        """
        Uses Gemini to extract name, DOB, Aadhaar last 4, and pincode
        from a single messy message. Returns a dict with available fields.
        """
        prompt = f"""Extract identity verification information from this message.
Message: "{user_input}"

Return a JSON object with these fields (include only what is present):
{{
  "name": "full name if mentioned, else null",
  "dob": "date of birth in any format if mentioned, else null",
  "aadhaar_last4": "last 4 digits of Aadhaar if mentioned, else null",
  "pincode": "6-digit pincode if mentioned, else null"
}}

Rules:
- For name: extract the full name as-is, including if they say "my name is X" or "I am X"
- For dob: include the raw date text (e.g., "14th May 1990", "1990-05-14")
- For aadhaar_last4: only the 4-digit number
- For pincode: only the 6-digit number
- Return null for any field not mentioned
- Return ONLY valid JSON, no markdown, no explanation"""

        result = self._call_gemini(prompt)

        try:
            # Strip markdown code blocks if present
            result = re.sub(r'```json|```', '', result).strip()
            return json.loads(result)
        except Exception:
            return {}

    def _extract_card_data_with_llm(self, user_input: str) -> dict:
        """
        Uses Gemini to extract card details from messy input.
        Returns dict with available card fields.
        """
        prompt = f"""Extract payment card information from this message.
Message: "{user_input}"

Return a JSON object with these fields (include only what is present):
{{
  "card_number": "16-digit card number with no spaces if mentioned, else null",
  "expiry": "expiry date in any format if mentioned, else null",
  "cvv": "3 or 4 digit CVV if mentioned, else null",
  "cardholder_name": "name on card if mentioned, else null"
}}

Rules:
- card_number: remove all spaces and dashes, return 16 digits only
- expiry: return raw text (e.g., "12/2027", "December 2027", "12/27")
- cvv: numbers only, e.g. if user says "one two three" convert to "123"
- cardholder_name: full name as given
- Return null for any field not mentioned
- Return ONLY valid JSON, no markdown, no explanation"""

        result = self._call_gemini(prompt)

        try:
            result = re.sub(r'```json|```', '', result).strip()
            return json.loads(result)
        except Exception:
            return {}
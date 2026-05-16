"""
validator.py
------------
Handles all messy natural language input parsing and strict validation.
No LLM used here — pure deterministic logic for reliability.

Covers:
  - Account ID extraction
  - Date of birth parsing (many formats)
  - Aadhaar last 4 digits extraction
  - Pincode extraction
  - Card number parsing
  - CVV parsing
  - Expiry date parsing
  - Payment amount parsing
  - Identity verification logic
  - Luhn check for card numbers
"""

import re
from datetime import datetime, date


# ---------------------------------------------------------------------------
# ACCOUNT ID
# ---------------------------------------------------------------------------

def parse_account_id(text: str) -> str | None:
    """
    Extracts account ID from messy input.
    Handles: "acc1001", "ACC 1001", "account id: acc1001", "it's ACC 1001"

    Returns normalized uppercase ID like "ACC1001" or None if not found.
    """
    # Remove common filler phrases
    text = text.lower()

    # Match pattern: letters followed by digits (with optional space between)
    # e.g. acc1001, acc 1001, acc-1001
    match = re.search(r'\b([a-z]{2,5})\s*[-]?\s*(\d{3,6})\b', text)
    if match:
        return (match.group(1) + match.group(2)).upper()

    return None


# ---------------------------------------------------------------------------
# DATE OF BIRTH
# ---------------------------------------------------------------------------

def parse_dob(text: str) -> str | None:
    """
    Parses date of birth from many natural language formats.

    Handles:
      - "14th May 1990"
      - "May 14, 90"
      - "14-05-1990"
      - "1990-05-14"
      - "DOB is May 14, 90"
      - "14/05/1990"
      - "born on 14 may 1990"

    Returns ISO format "YYYY-MM-DD" or None if unparseable.

    Edge case: validates that the date actually exists
    (e.g. Feb 29 only on leap years — handles ACC1004 Rahul Mehta case)
    """
    text = text.lower().strip()

    # Remove common filler words
    for filler in ["dob is", "dob:", "date of birth is", "date of birth:", 
                   "born on", "i was born on", "my dob is", "it's", "it is"]:
        text = text.replace(filler, "").strip()

    month_map = {
        "january": 1, "jan": 1,
        "february": 2, "feb": 2,
        "march": 3, "mar": 3,
        "april": 4, "apr": 4,
        "may": 5,
        "june": 6, "jun": 6,
        "july": 7, "jul": 7,
        "august": 8, "aug": 8,
        "september": 9, "sep": 9, "sept": 9,
        "october": 10, "oct": 10,
        "november": 11, "nov": 11,
        "december": 12, "dec": 12,
    }

    day, month, year = None, None, None

    # Try ISO format: YYYY-MM-DD
    m = re.search(r'\b(\d{4})-(\d{1,2})-(\d{1,2})\b', text)
    if m:
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))

    # Try DD-MM-YYYY or DD/MM/YYYY
    if not year:
        m = re.search(r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b', text)
        if m:
            day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))

    # Try DD/MM/YY or DD-MM-YY
    if not year:
        m = re.search(r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{2})\b', text)
        if m:
            day, month = int(m.group(1)), int(m.group(2))
            yr = int(m.group(3))
            year = 1900 + yr if yr >= 50 else 2000 + yr

    # Try "14th May 1990" or "May 14, 1990" or "May 14 90"
    if not year:
        # Named month with day and year
        for mon_name, mon_num in month_map.items():
            # "14 may 1990" or "14th may 1990"
            m = re.search(rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{mon_name}\s+(\d{{2,4}})\b', text)
            if m:
                day, month, year = int(m.group(1)), mon_num, int(m.group(2))
                break
            # "may 14, 1990" or "may 14 1990" or "may 14, 90"
            m = re.search(rf'\b{mon_name}\s+(\d{{1,2}}),?\s+(\d{{2,4}})\b', text)
            if m:
                day, month, year = int(m.group(1)), mon_num, int(m.group(2))
                break

    if not all([day, month, year]):
        return None

    # Fix 2-digit year
    if year < 100:
        year = 1900 + year if year >= 50 else 2000 + year

    # Validate the date actually exists (critical for leap year edge case)
    try:
        parsed_date = date(year, month, day)
        # Reject future dates
        if parsed_date > date.today():
            return None
        return parsed_date.strftime("%Y-%m-%d")
    except ValueError:
        # e.g. Feb 29 on non-leap year — invalid date
        return None


# ---------------------------------------------------------------------------
# AADHAAR LAST 4
# ---------------------------------------------------------------------------

def parse_aadhaar_last4(text: str) -> str | None:
    """
    Extracts last 4 digits of Aadhaar from natural language.

    Handles:
      - "last four of my Aadhaar is 4321"
      - "Aadhaar ends with 9876"
      - "4321"
      - "aadhaar: 4321"

    Returns 4-digit string or None.
    """
    text = text.lower()

    # Look for exactly 4 consecutive digits
    matches = re.findall(r'\b(\d{4})\b', text)

    if matches:
        # If multiple 4-digit numbers, prefer one after keywords
        for keyword in ["aadhaar", "aadhar", "last four", "last 4", "ends with"]:
            kw_pos = text.find(keyword)
            if kw_pos != -1:
                # Find 4-digit number after keyword
                after = text[kw_pos:]
                m = re.search(r'\b(\d{4})\b', after)
                if m:
                    return m.group(1)
        # Fallback: return first 4-digit number found
        return matches[0]

    return None


# ---------------------------------------------------------------------------
# PINCODE
# ---------------------------------------------------------------------------

def parse_pincode(text: str) -> str | None:
    """
    Extracts 6-digit pincode from natural language.

    Handles:
      - "pincode is 400001"
      - "it's 4 0 0 0 0 1" (spaced digits)
      - "pin: 400001"

    Returns 6-digit string or None.
    """
    text = text.lower()

    # Handle spaced digits: "4 0 0 0 0 1" → "400001"
    spaced = re.search(r'\b(\d)\s+(\d)\s+(\d)\s+(\d)\s+(\d)\s+(\d)\b', text)
    if spaced:
        return ''.join(spaced.groups())

    # Look for exactly 6 consecutive digits
    matches = re.findall(r'\b(\d{6})\b', text)
    if matches:
        return matches[0]

    return None


# ---------------------------------------------------------------------------
# PAYMENT AMOUNT
# ---------------------------------------------------------------------------

def parse_amount(text: str, balance: float) -> float | None:
    """
    Parses payment amount from natural language.

    Handles:
      - "I want to pay a thousand rupees" → 1000.0
      - "just clear the full amount" → balance
      - "can I do 500 for now?" → 500.0
      - "pay 1,250.75" → 1250.75
      - "full", "all", "everything", "total" → balance

    Returns float or None if unparseable.
    """
    text = text.lower().strip()

    # Full payment keywords
    full_keywords = ["full", "all", "everything", "total", "complete", 
                     "entire", "clear", "whole", "full amount", "clear the full"]
    for kw in full_keywords:
        if kw in text:
            return round(balance, 2)

    # Word-to-number mapping for common amounts
    word_numbers = {
        "hundred": 100, "thousand": 1000, "lakh": 100000,
        "one hundred": 100, "two hundred": 200, "five hundred": 500,
        "one thousand": 1000, "two thousand": 2000, "three thousand": 3000,
    }
    for word, val in word_numbers.items():
        if word in text:
            # Check if there's a multiplier before it
            m = re.search(rf'(\d+)\s+{word}', text)
            if m:
                return float(int(m.group(1)) * val)
            return float(val)

    # Extract numeric value (handles commas, decimals)
    # Remove currency symbols
    text = re.sub(r'[₹$€£,]', '', text)
    m = re.search(r'\b(\d+(?:\.\d{1,2})?)\b', text)
    if m:
        return float(m.group(1))

    return None


# ---------------------------------------------------------------------------
# CARD NUMBER
# ---------------------------------------------------------------------------

def parse_card_number(text: str) -> str | None:
    """
    Extracts and cleans card number from natural language.

    Handles:
      - "4532 0151 1283 0366"
      - "the card number is 4532015112830366"
      - "4532-0151-1283-0366"

    Returns 16-digit string (no spaces) or None.
    """
    # Remove all non-digit characters and then look for a 16-digit sequence
    digits_only = re.sub(r'\D', '', text)

    m = re.search(r'(\d{16})', digits_only)
    if m:
        return m.group(1)

    return None


def luhn_check(card_number: str) -> bool:
    """
    Validates card number using the Luhn algorithm.
    This is what the API uses to validate cards (error: invalid_card).

    Returns True if valid, False if not.
    """
    digits = [int(d) for d in card_number]
    digits.reverse()
    total = 0
    for i, digit in enumerate(digits):
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


# ---------------------------------------------------------------------------
# CVV
# ---------------------------------------------------------------------------

def parse_cvv(text: str) -> str | None:
    """
    Extracts CVV from natural language.

    Handles:
      - "CVV is 123"
      - "cvv: one two three" → "123"  (not handled — LLM extracts this)
      - "security code is 456"

    Returns 3 or 4 digit string or None.
    """
    text = text.lower()

    # Look for 3 or 4 digit number after cvv keywords
    for keyword in ["cvv", "cvc", "security code", "card verification"]:
        m = re.search(rf'{keyword}[:\s]+(\d{{3,4}})', text)
        if m:
            return m.group(1)

    # Handle CVV written as words, e.g. "one two three"
    word_map = {
        "zero": "0", "one": "1", "two": "2", "three": "3",
        "four": "4", "five": "5", "six": "6", "seven": "7",
        "eight": "8", "nine": "9"
    }
    word_digits = re.findall(r'\b(zero|one|two|three|four|five|six|seven|eight|nine)\b', text.lower())
    if word_digits:
        digits = ''.join(word_map[word] for word in word_digits)
        if len(digits) in (3, 4):
            return digits

    # Fallback: find any standalone 3 or 4 digit number
    if re.search(r'\b(expir|expiry|expires|month|year)\b|[/\-]', text.lower()):
        return None

    matches = re.findall(r'\b(\d{3,4})\b', text)
    if matches:
        return matches[0]

    return None


# ---------------------------------------------------------------------------
# EXPIRY DATE
# ---------------------------------------------------------------------------

def parse_expiry(text: str) -> tuple[int, int] | None:
    """
    Parses card expiry date from natural language.

    Handles:
      - "12/2027" or "12/27"
      - "expires December 2027"
      - "exp: 12-27"

    Returns (month: int, year: int) as 4-digit year, or None.

    Edge case: rejects already-expired cards before even calling API.
    """
    text = text.lower()

    month_map = {
        "january": 1, "jan": 1, "february": 2, "feb": 2,
        "march": 3, "mar": 3, "april": 4, "apr": 4,
        "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
        "august": 8, "aug": 8, "september": 9, "sep": 9,
        "october": 10, "oct": 10, "november": 11, "nov": 11,
        "december": 12, "dec": 12,
    }

    month, year = None, None

    # Try MM/YY or MM/YYYY
    m = re.search(r'\b(\d{1,2})[/\-](\d{2,4})\b', text)
    if m:
        month = int(m.group(1))
        yr = int(m.group(2))
        year = 2000 + yr if yr < 100 else yr

    # Try "December 2027" or "dec 27"
    if not month:
        for mon_name, mon_num in month_map.items():
            m = re.search(rf'\b{mon_name}\s+(\d{{2,4}})\b', text)
            if m:
                month = mon_num
                yr = int(m.group(1))
                year = 2000 + yr if yr < 100 else yr
                break

    if not month or not year:
        return None

    if not (1 <= month <= 12):
        return None

    # Reject expired cards
    now = datetime.now()
    if year < now.year or (year == now.year and month < now.month):
        return None  # expired

    return (month, year)


# ---------------------------------------------------------------------------
# FULL NAME
# ---------------------------------------------------------------------------

def clean_name(text: str) -> str:
    """
    Extracts the actual name from a conversational response.

    Handles:
      - "my name is Nithin Jain" → "Nithin Jain"
      - "it's Nithin, Nithin Jain" → "Nithin Jain" (takes last full name)
      - "you can call me Raja but my full name is Rajarajeswari Balasubramaniam"

    Returns cleaned name string.
    Note: Final name matching is STRICT (exact match) as per requirements.
    """
    text = text.strip()

    # Extract after "full name is"
    m = re.search(r'full name is\s+([A-Za-z\s]+)', text, re.IGNORECASE)
    if m:
        return m.group(1).strip()

    # Extract after "name is" or "I am" or "I'm"
    for pattern in [r"name is\s+([A-Za-z\s]+)", r"i am\s+([A-Za-z\s]+)", r"i'm\s+([A-Za-z\s]+)"]:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()

    # Handle "it's Nithin, Nithin Jain" — take the part after the comma
    if ',' in text:
        parts = text.split(',')
        return parts[-1].strip()

    # Return as-is if no pattern matched (LLM will have pre-cleaned it)
    return text.strip()


# ---------------------------------------------------------------------------
# IDENTITY VERIFICATION
# ---------------------------------------------------------------------------

def verify_identity(account_data: dict, provided_name: str,
                    provided_dob: str | None = None,
                    provided_aadhaar: str | None = None,
                    provided_pincode: str | None = None) -> dict:
    """
    Verifies user identity against account data.

    Rules (from assignment):
      - Full name MUST match exactly (case-sensitive, strict)
      - At least ONE of: DOB, Aadhaar last 4, or Pincode must match

    Returns:
        {
            "verified": True/False,
            "reason": "success" | "name_mismatch" | "no_secondary_match" | "incomplete"
        }

    IMPORTANT: Never expose account data (DOB, Aadhaar, pincode) to user.
    """
    # Step 1: Check name (strict, exact match)
    if provided_name != account_data["full_name"]:
        return {
            "verified": False,
            "reason": "name_mismatch"
        }

    # Step 2: Check at least one secondary factor
    has_secondary = any([provided_dob, provided_aadhaar, provided_pincode])
    if not has_secondary:
        return {
            "verified": False,
            "reason": "incomplete"
        }

    # Check DOB
    if provided_dob and provided_dob == account_data["dob"]:
        return {"verified": True, "reason": "success"}

    # Check Aadhaar last 4
    if provided_aadhaar and provided_aadhaar == account_data["aadhaar_last4"]:
        return {"verified": True, "reason": "success"}

    # Check Pincode
    if provided_pincode and provided_pincode == account_data["pincode"]:
        return {"verified": True, "reason": "success"}

    # Secondary factor provided but none matched
    return {
        "verified": False,
        "reason": "no_secondary_match"
    }


# ---------------------------------------------------------------------------
# AMOUNT VALIDATION
# ---------------------------------------------------------------------------

def validate_amount(amount: float, balance: float) -> dict:
    """
    Validates payment amount before calling API.

    Rules:
      - Must be > 0
      - Must not exceed balance
      - Must have at most 2 decimal places

    Returns {"valid": True} or {"valid": False, "reason": str}
    """
    if amount <= 0:
        return {"valid": False, "reason": "Amount must be greater than zero."}

    if amount > balance:
        return {"valid": False, "reason": f"Amount ₹{amount} exceeds your outstanding balance of ₹{balance:.2f}."}

    # Check max 2 decimal places
    if round(amount, 2) != amount:
        return {"valid": False, "reason": "Amount cannot have more than 2 decimal places."}

    return {"valid": True}
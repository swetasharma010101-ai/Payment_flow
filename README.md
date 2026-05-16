# Payment Collection Agent

A conversational AI payment collection agent that handles account verification, payment processing, and error management for outstanding bill payments.

## 🚀 Quick Start (5 Minutes)

If you just want to get it running quickly:

```powershell
# 1. Navigate to project folder
cd C:\Pyament_flow

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
.\venv\Scripts\Activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create .env file with your Gemini API key
# (See "Setup" section below for details)

# 6. Run automated tests
python eval.py

# 7. Or run interactive CLI
python cli.py
```

Expected output: `🎉 All tests passed! Results: 8/8 tests passed`

---

**Need help?** Jump to [Troubleshooting](#troubleshooting) section below.

**First time?** Read the [Setup](#setup) section for detailed step-by-step instructions.

---

## Overview

This project implements a payment collection system using:
- **Gemini Flash 1.5** for natural language understanding and response generation
- **Deterministic state machine** for conversation flow control
- **Strict validation logic** for security and data integrity
- **Comprehensive error handling** for API failures and edge cases

## Features

✅ **Account Verification**
- Multi-factor identity verification (name + DOB/Aadhaar/Pincode)
- Strict name matching with flexible secondary factor options
- Max 3 verification retries before session termination

✅ **Payment Processing**
- Card number validation using Luhn algorithm
- Support for partial and full payments
- Transaction ID generation and confirmation
- Smart expiry date validation (rejects expired cards)

✅ **Natural Language Input**
- Flexible parsing for messy, conversational input
- Handles spaced digits, word numbers, multiple date formats
- Leap year date validation
- Word-based CVV input (e.g., "one two three" → "123")

✅ **Edge Cases**
- Zero balance accounts (no payment needed)
- Leap year date-of-birth handling (Feb 29)
- Multiple retry limits (verification and card entry)
- Network error recovery

## Project Structure

```
Pyament_flow/
├── agent.py          # Main agent logic (state machine, handlers)
├── tools.py          # External API calls (lookup_account, process_payment)
├── validator.py      # Input parsing and validation logic
├── cli.py            # Interactive CLI for manual testing
├── eval.py           # Automated test scenarios (8 test cases)
├── requirements.txt  # Python dependencies
├── .env              # API keys (create this file)
└── README.md         # This file
```

## Setup

### Prerequisites
- **Windows PowerShell** or Command Prompt (or any terminal)
- **Python 3.10+** (check with: `python --version`)
- **Internet connection** (for Gemini API)
- **Gemini API key** from Google

### Step-by-Step Installation

#### Step 1: Verify Python Installation
Open PowerShell and check if Python is installed:
```powershell
python --version
```

**Expected output:**
```
Python 3.10.x (or higher)
```

If Python is not found, download from: https://www.python.org/downloads/

---

#### Step 2: Navigate to Project Directory
```powershell
cd C:\Pyament_flow
```

**Verify you see these files in the directory:**
```
agent.py, validator.py, tools.py, cli.py, eval.py, requirements.txt
```

---

#### Step 3: Create Virtual Environment
A virtual environment isolates project dependencies so they don't conflict with other Python projects.

```powershell
python -m venv venv
```

**What this does:**
- Creates a `venv` folder in your project
- Sets up an isolated Python environment

**Expected output:**
- No output (this is normal)
- New `venv/` folder created in the directory

---

#### Step 4: Activate Virtual Environment
```powershell
.\venv\Scripts\Activate
```

**Expected output:**
- PowerShell prompt changes to show `(venv)` prefix
- Example: `(venv) PS C:\Pyament_flow>`

**If this fails:**
- On older Windows: try `venv\Scripts\Activate.bat`
- Alternative: `python -m venv venv --upgrade-deps`

---

#### Step 5: Install Dependencies
`requirements.txt` lists all Python packages needed for this project:
- `google-generativeai` — API client for Gemini
- `python-dotenv` — Load environment variables
- `requests` — HTTP client

Install all dependencies:
```powershell
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed google-generativeai-0.x.x python-dotenv-1.x.x requests-2.x.x
```

**Verify installation:**
```powershell
pip list
```

You should see all three packages listed.

---

#### Step 6: Create `.env` Configuration File

The `.env` file stores your Gemini API key securely (never commit to git).

**Step 6a: Get Gemini API Key**
1. Go to: https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the generated key
4. Keep it private (do not share)

**Step 6b: Create `.env` File**

Using PowerShell, create the file:
```powershell
New-Item -Path ".env" -ItemType File
```

Or manually:
1. Open Notepad
2. Paste the following:
```env
GEMINI_API_KEY=your-api-key-here
```
3. Replace `your-api-key-here` with your actual API key
4. Save as `.env` in the project root (C:\Pyament_flow\.env)

**Verify:**
```powershell
ls -Name
```
You should see `.env` in the file list.

---

#### Step 7: Verify Setup
Test that everything works:

```powershell
python -c "import google.generativeai; print('✅ Gemini API installed')"
```

**Expected output:**
```
✅ Gemini API installed
```

If you get an error, run `pip install -r requirements.txt` again.

## Usage

### Interactive CLI (Manual Testing)

The interactive CLI lets you test the agent manually by typing messages.

#### Step 1: Activate Environment (if not already active)
```powershell
.\venv\Scripts\Activate
```

You should see `(venv)` in your prompt.

#### Step 2: Run the CLI
```powershell
python cli.py
```

**Expected output:**
```
============================================================
   Payment Collection Agent — Interactive Mode
   Type 'quit' or 'exit' to end the session
   Type 'reset' to start a new conversation
============================================================

Agent: Hello! Welcome to the payment collection service. 👋

I'm here to help you view your outstanding balance and make a payment.

To get started, could you please share your **account ID**?

You:
```

#### Step 3: Have a Conversation

**Test Account Details** (for manual testing):
- Account ID: `ACC1001`
- Name: `Nithin Jain`
- DOB: `1990-05-14`
- Card: `4532015112830366`
- Expiry: `12/2027`
- CVV: `123`

**Example conversation:**
```
You: ACC1001
Agent: I found your account...

You: Nithin Jain
Agent: Thank you, I have your name...

You: 1990-05-14
Agent: ✅ Identity verified successfully!

You: 500
Agent: Your identity has been verified. You'd like to pay...

You: 4532015112830366
Agent: What is the expiry date on your card?

You: 12/2027
Agent: What is the CVV on your card?

You: 123
Agent: What is the name on your card?

You: Nithin Jain
Agent: ✅ **Payment Successful!**
```

#### Step 4: Exit the Session
Type one of:
- `quit` — End session and exit
- `exit` — End session and exit
- `reset` — Start a new conversation with same agent

---

### Automated Evaluation (Test Suite)

Run all 8 test scenarios automatically. Tests verify:
- Happy path payments
- Edge cases (zero balance, leap year dates)
- Error handling (invalid cards, failed verification)

#### Step 1: Activate Environment (if not already active)
```powershell
.\venv\Scripts\Activate
```

#### Step 2: Run the Test Suite
```powershell
python eval.py
```

#### Step 3: Check Output

**While tests run, you'll see:**
```
🚀 🚀 🚀 🚀 🚀 ...
PAYMENT AGENT — AUTOMATED EVALUATION

============================================================
TEST: Happy Path — Successful Payment (ACC1001)
============================================================

[Turn 1] User: Hi
[Turn 1] Agent: Hello! Welcome to the payment collection service...

[Turn 2] User: My account ID is ACC1001
[Turn 2] Agent: I found your account...

... (continues for each turn)
```

**Final summary at the end:**
```
============================================================
EVALUATION SUMMARY
============================================================
  ✅ Happy Path — Successful Payment (ACC1001)
  ✅ Messy Input Happy Path — Natural Language
  ✅ Verification Failure — Exhausted Retries
  ✅ Payment Failure — Invalid Card Number
  ✅ Edge Case — Leap Year DOB (valid: 1988-02-29)
  ✅ Edge Case — Leap Year DOB (invalid: 1989-02-29)
  ✅ Edge Case — Zero Balance Account (ACC1003)
  ✅ Partial Payment — Pay Less Than Balance

Results: 8/8 tests passed
Success Rate: 100.0%

🎉 All tests passed!
```

#### Step 4: Interpret Results

| Output | Meaning |
|--------|---------|
| `✅ PASSED` | Test scenario completed successfully |
| `❌ FAILED` | Test scenario failed (check output details) |
| `Results: 8/8 tests passed` | All tests passed (perfect score) |
| `Success Rate: 100.0%` | No failures |

---

### What to Do If Tests Fail

**If you see failures:**

1. **Check `.env` file:**
   ```powershell
   cat .env
   ```
   Should show: `GEMINI_API_KEY=your-key`

2. **Check API key validity:**
   - Log in to https://makersuite.google.com
   - Regenerate key if needed

3. **Check internet connection:**
   ```powershell
   ping google.com
   ```

4. **Check Python dependencies:**
   ```powershell
   pip list
   ```
   Should show `google-generativeai`, `requests`, `python-dotenv`

5. **Re-run tests:**
   ```powershell
   python eval.py
   ```

## Conversation Flow

The agent follows a deterministic state machine with 7 stages:

### Stage 1: Greeting
**What happens:**
- Agent welcomes the user
- Asks for account ID

**What to provide:**
- Your account ID (e.g., `ACC1001`, `ACC1002`, `ACC1003`, `ACC1004`)
- Can be written as: `ACC 1001`, `acc1001`, `account ACC1001`

**Agent response:**
```
"Could you please share your **account ID**?"
```

**Your input example:**
```
My account ID is ACC1001
```

---

### Stage 2: Account Lookup
**What happens:**
- Agent validates your account ID with the API
- Fetches your account data (name, balance, DOB, etc.)

**What you'll see:**
- If account found: "I found your account..."
- If not found: "I couldn't find an account with ID..."

**Agent response:**
```
"I found your account. For security, I need to verify your identity before proceeding.
Could you please tell me your **full name** as registered on the account?"
```

---

### Stage 3: Identity Verification
**What happens:**
- Agent asks for your name (must match account exactly)
- Agent asks for ONE secondary factor:
  - Date of birth (e.g., "1990-05-14" or "14 May 1990")
  - Aadhaar last 4 digits (e.g., "4321")
  - Pincode (e.g., "400001")

**Important:**
- Name must match EXACTLY (case-sensitive)
- You need at least ONE secondary factor
- Max 3 attempts before session closes

**Agent asks:**
```
"Could you please tell me your **full name** as registered on the account?"

Then:

"Could you provide one of the following:
• Your **date of birth**
• The **last 4 digits** of your Aadhaar
• Your **pincode**"
```

**Your input examples:**
```
Name: Nithin Jain
Secondary: 1990-05-14
```

**Agent response on success:**
```
"✅ Identity verified successfully with your secondary factor!"
```

---

### Stage 4: Balance Share
**What happens:**
- Agent shows your outstanding balance
- Asks how much you want to pay

**What you'll see:**
- Your exact balance (e.g., "₹1,250.75")
- If balance is ₹0, session ends (nothing to pay)

**Agent response:**
```
"Your outstanding balance is **₹1,250.75**.

How much would you like to pay? You can pay the full amount or a partial amount."
```

**Your input examples:**
- `500` (fixed amount)
- `full amount` (pay entire balance)
- `clear the balance` (same as full)
- `all` or `everything` (same as full)

---

### Stage 5: Card Collection
**What happens:**
- Agent asks for 4 pieces of card information in sequence
- Each field is validated before moving to the next

**Fields collected:**
1. **Card number** (16 digits)
   - Can include spaces: `4532 0151 1283 0366`
   - Or dashes: `4532-0151-1283-0366`
   - Validated with Luhn algorithm
   
2. **Expiry date**
   - Format: `12/2027` or `December 2027`
   - Rejects expired cards automatically
   
3. **CVV** (3 or 4 digits)
   - Back of card
   - Supports word form: `one two three` → `123`
   
4. **Cardholder name**
   - Name printed on card (not account name)

**Agent asks:**
```
"Please share your **card number** (16-digit number on front)?"
"What is the **expiry date** on your card? (e.g., 12/2027)"
"What is the **CVV** on your card? (3-digit security code on back)"
"What is the **name on your card**? (as printed on front)"
```

**Your input examples:**
```
Card: 4532015112830366
Expiry: 12/2027
CVV: 123
Name: Nithin Jain
```

---

### Stage 6: Payment
**What happens:**
- Agent sends payment request to API
- Shows success or specific error

**Success response:**
```
"✅ **Payment Successful!**

**Amount Paid:** ₹500.00
**Transaction ID:** txn_1778906232383_6ylpxra

Thank you for your payment! Here's a summary:
• Account: ACC1001
• Amount: ₹500.00
• Status: Successful
• Reference: txn_1778906232383_6ylpxra"
```

**Error responses:**
- `invalid_card` → Card failed Luhn check
- `invalid_cvv` → CVV incorrect
- `invalid_expiry` → Card expired
- `insufficient_balance` → Amount exceeds balance

---

### Stage 7: Closed
**What happens:**
- Session ends after successful payment or too many failures

**Agent response:**
```
"This session has been closed. If you need further assistance, please start a new conversation. Thank you!"
```

**To restart:**
Type `reset` in interactive CLI

## Test Scenarios

All test cases pass with 100% success rate:

| Test | Description |
|------|-------------|
| ✅ Happy Path | Successful end-to-end payment (clean input) |
| ✅ Messy Input | Same flow with natural language inputs |
| ✅ Verification Failure | Wrong name/secondary, exhaust retries |
| ✅ Invalid Card | Card fails Luhn check |
| ✅ Leap Year Valid | Feb 29 on 1988 (valid leap year) |
| ✅ Leap Year Invalid | Feb 29 on 1989 (invalid non-leap year) |
| ✅ Zero Balance | Account with ₹0 balance (no payment needed) |
| ✅ Partial Payment | Pay less than full balance |

## Key Design Decisions

### Security
- **No data exposure**: Account data (DOB, Aadhaar, Pincode) never shown to user
- **Strict name matching**: Exact case-sensitive match required
- **Luhn validation**: Card numbers validated before API call
- **Expiry check**: Expired cards rejected pre-flight

### Robustness
- **Deterministic parsing**: regex + word lists, no LLM for critical parsing
- **LLM fallback**: Gemini used for flexible extraction, validators handle edge cases
- **Retry limits**: Max 3 verification attempts, max 3 card entry attempts
- **Timeout handling**: 10-second timeouts on all API calls

### User Experience
- **Natural language**: Handles "14 May 1990", "may 14, 90", "1990-05-14", etc.
- **Smart defaults**: Full payment keywords ("all", "clear", "everything")
- **Clear errors**: Specific failure messages (e.g., "card expired", "insufficient balance")
- **Graceful degradation**: Continues with fallback parsers if LLM fails

## File Details

### What Does Each File Do?

#### agent.py (Main Controller)
**What it does:** Controls the conversation flow using a state machine. Think of it as the "brain" of the agent.

**Contains:**
- `Agent` class — Runs conversation stages (greeting → verification → payment → closed)
- `_handle_*` methods — Handle each stage of conversation
- Gemini integration — Uses LLM for flexible input understanding

**You call it indirectly through:**
- `cli.py` — Interactive CLI
- `eval.py` — Automated tests

**Key methods beginners should know:**
- `Agent.next(user_input)` — Sends a message, gets agent response

---

#### validator.py (Input Checker)
**What it does:** Validates and parses messy user input into structured data. Deterministic logic (no LLM here).

**Contains:**
- `parse_*` functions — Extract specific data:
  - `parse_account_id()` — Get account ID from text
  - `parse_dob()` — Parse date of birth (handles many formats)
  - `parse_card_number()` — Extract 16-digit card
  - `parse_cvv()` — Get CVV (even as words: "one two three")
- `verify_identity()` — Check if provided data matches account
- `luhn_check()` — Validate card using Luhn algorithm
- `validate_amount()` — Check if payment amount is valid

**Why it's important:**
- Guarantees consistent behavior (no AI hallucination)
- Handles edge cases like leap years
- Pre-validates data before API calls

---

#### tools.py (API Caller)
**What it does:** Makes calls to the payment backend API.

**Contains:**
- `lookup_account(account_id)` — Fetch account details from API
  - Returns: name, balance, DOB, Aadhaar last 4, pincode
  - Or error if account not found
  
- `process_payment(account_id, amount, card)` — Submit payment
  - Returns: transaction ID if successful
  - Or error if card invalid, insufficient balance, etc.

**You don't call these directly** — the agent calls them automatically.

---

#### cli.py (Interactive Interface)
**What it does:** Provides a simple text-based chat interface for manual testing.

**How to use:**
```powershell
python cli.py
```

**Features:**
- Type messages and get instant responses
- Type `quit` or `exit` to end
- Type `reset` to start new conversation
- See full conversation flow

**Good for:** Testing specific scenarios, understanding agent behavior

---

#### eval.py (Test Suite)
**What it does:** Automatically runs 8 predefined test scenarios and checks if agent behaves correctly.

**How to use:**
```powershell
python eval.py
```

**What tests do:**
1. Happy path (clean, successful payment)
2. Messy input (natural language, unconventional format)
3. Verification failure (too many wrong attempts)
4. Invalid card (fails Luhn check)
5. Leap year DOB valid (Feb 29 on 1988)
6. Leap year DOB invalid (Feb 29 on 1989)
7. Zero balance (no payment needed)
8. Partial payment (pay less than full balance)

**Expected output:**
```
✅ Happy Path — Successful Payment (ACC1001)
✅ Messy Input Happy Path — Natural Language
... (all 8 tests) ...
Results: 8/8 tests passed
Success Rate: 100.0%
🎉 All tests passed!
```

**Good for:** Verifying everything works, regression testing

---

#### requirements.txt (Dependencies List)
**What it does:** Lists all Python packages needed to run this project.

**Contains:**
- `google-generativeai` — Gemini API client
- `python-dotenv` — Load environment variables from .env
- `requests` — HTTP library for API calls

**How to use:**
```powershell
pip install -r requirements.txt
```

---

#### .env (Configuration File)
**What it does:** Stores secret API keys safely (not committed to git).

**Create manually:**
```env
GEMINI_API_KEY=sk-... (your key here)
```

**Important:**
- Never share this file
- Never commit to version control
- Keep API key private

---

#### README.md (This File)
**What it does:** Documentation explaining how to use the project.

---

### How Files Connect

```
┌─────────────────────────────────────┐
│  User Input (CLI or Test)           │
└──────────────┬──────────────────────┘
               │
               ▼
        ┌──────────────┐
        │   agent.py   │ ← Orchestrates conversation
        │  (state      │
        │   machine)   │
        └─────┬────┬───┘
              │    │
              ▼    ▼
         ┌────────────┐    ┌──────────────┐
         │validator.py│    │  tools.py    │
         │(parse &    │    │(API calls)   │
         │validate)   │    └──────────────┘
         └────────────┘
              │
              ▼
        ┌──────────────┐
        │  Response    │
        │  to User     │
        └──────────────┘
```

**Flow:**
1. `cli.py` or `eval.py` sends message to `agent.py`
2. `agent.py` uses `validator.py` to parse input
3. `agent.py` calls `tools.py` to fetch/update account data
4. `agent.py` generates response
5. Response sent back to user

## Dependencies

- `google-generativeai` — Gemini API client
- `python-dotenv` — Environment variable management
- `requests` — HTTP client for API calls

See `requirements.txt` for pinned versions.

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: "python: command not found" or "python is not recognized"

**Cause:** Python is not installed or not in system PATH.

**Solution:**
1. Download Python 3.10+: https://www.python.org/downloads/
2. **Important:** Check "Add Python to PATH" during installation
3. Restart PowerShell
4. Verify: `python --version`

---

#### Issue 2: "ModuleNotFoundError: No module named 'google'"

**Cause:** Dependencies not installed or virtual environment not activated.

**Solution:**

Check if virtual environment is active:
```powershell
# Should show (venv) prefix in prompt
# If not, activate:
.\venv\Scripts\Activate
```

Reinstall dependencies:
```powershell
pip install -r requirements.txt
```

Verify installation:
```powershell
pip list | grep google-generativeai
```

---

#### Issue 3: "GEMINI_API_KEY not found" or "Invalid API key"

**Cause:** Missing or incorrect `.env` file.

**Solution:**

Step 1: Verify `.env` file exists:
```powershell
ls .env
```

Should output: `.env`

Step 2: Check contents:
```powershell
cat .env
```

Should show:
```
GEMINI_API_KEY=sk-... (your actual key)
```

Step 3: If file is missing, create it:
```powershell
# Using PowerShell
"GEMINI_API_KEY=your-key-here" | Out-File -Encoding UTF8 .env

# Or using Notepad:
# 1. Open Notepad
# 2. Type: GEMINI_API_KEY=your-key-here
# 3. Save as .env in C:\Pyament_flow\
```

Step 4: Regenerate API key:
- Go to: https://makersuite.google.com/app/apikey
- Delete old key, create new one
- Update `.env` file

---

#### Issue 4: "Connection timeout" or "Could not connect to server"

**Cause:** Network issue or API downtime.

**Solution:**

Check internet connection:
```powershell
ping google.com
```

Check API status:
- Visit: https://status.cloud.google.com/
- Look for "Generative AI API" status

Wait a moment and try again:
```powershell
python eval.py
```

If persistent, check firewall:
- Disable firewall temporarily to test
- Or add Python to firewall whitelist

---

#### Issue 5: `.env` file created as `.env.txt`

**Cause:** Windows Notepad auto-added `.txt` extension.

**Solution:**

Rename the file:
```powershell
# Check current files
ls

# Rename .env.txt to .env
Rename-Item ".env.txt" ".env"

# Verify
cat .env
```

---

#### Issue 6: "No module named 'dotenv'" after pip install

**Cause:** Requirements not fully installed or pip cache issue.

**Solution:**

Clear pip cache and reinstall:
```powershell
pip cache purge
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

---

#### Issue 7: Virtual environment won't activate

**Cause:** Execution policy issue on Windows.

**Solution:**

Option 1: Change execution policy:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate
```

Option 2: Use batch file instead:
```powershell
.\venv\Scripts\Activate.bat
```

Option 3: Run Python directly without venv:
```powershell
python -m pip install -r requirements.txt
python eval.py
```

---

#### Issue 8: Tests fail with "Invalid card"

**Cause:** Using wrong card number in manual testing.

**Solution:**

Use the correct test card:
- Card Number: `4532015112830366`
- Expiry: `12/2027`
- CVV: `123`

This card passes Luhn validation. Any other card will fail.

---

#### Issue 9: "Account not found" error

**Cause:** Using non-existent account ID.

**Solution:**

Use one of the valid test accounts:
| Account ID | Name | Balance | DOB |
|---|---|---|---|
| ACC1001 | Nithin Jain | ₹1,250.75 | 1990-05-14 |
| ACC1002 | Rajarajeswari Balasubramaniam | ₹540.00 | 1991-03-22 |
| ACC1003 | Priya Agarwal | ₹0.00 | 1992-08-10 |
| ACC1004 | Rahul Mehta | ₹3,200.50 | 1988-02-29 |

---

#### Issue 10: CLI doesn't accept input

**Cause:** CLI running but stdin not available.

**Solution:**

Try running with explicit Python path:
```powershell
c:\python314\python.exe cli.py
```

Or check if (venv) is in prompt:
```powershell
# If no (venv), activate:
.\venv\Scripts\Activate
python cli.py
```

---

#### Issue 11: Tests show "Test Failed" but code looks correct

**Cause:** Response text doesn't match expected keywords.

**Solution:**

Check the exact error message in eval.py output:
```
❌ FAILED: Test Name
  ✗ Turn X: Expected response to contain 'keyword' but got: 'actual response...'
```

This shows:
- Which turn failed
- What keyword was expected
- What was actually returned

Most common cause: Agent is in wrong state. Restart eval.py:
```powershell
python eval.py
```

---

### How to Get Help

If issues persist:

1. **Check API key validity** (most common issue)
2. **Check internet connection**
3. **Verify Python version:** `python --version`
4. **Check installed packages:** `pip list`
5. **Look at full error message** - scroll up in terminal
6. **Try with clean environment:**
   ```powershell
   # Remove and recreate venv
   Remove-Item venv -Recurse
   python -m venv venv
   .\venv\Scripts\Activate
   pip install -r requirements.txt
   python eval.py
   ```

## Guardrails

The agent enforces strict rules:

1. **Never expose sensitive data** (DOB, Aadhaar, Pincode) to user
2. **Always verify identity** before processing payment
3. **Enforce verification retry limit** (max 3 attempts)
4. **Validate all inputs** before API calls
5. **Handle all API error codes** gracefully
6. **Reject expired cards** before submission
7. **Prevent double-charging** with transaction ID tracking

## Example Conversations

### Scenario 1: Happy Path
```
You: ACC1001
Agent: I found your account. Could you please tell me your full name?
You: Nithin Jain
Agent: Thank you. Could you provide one of: DOB, Aadhaar last 4, or Pincode?
You: 1990-05-14
Agent: ✅ Identity verified! Balance: ₹1,250.75. How much to pay?
You: 500
Agent: Card number?
You: 4532015112830366
Agent: Expiry?
You: 12/2027
Agent: CVV?
You: 123
Agent: Name on card?
You: Nithin Jain
Agent: ✅ Payment successful! Transaction ID: txn_...
```

### Scenario 2: Messy Input
```
You: yeah my account is ACC1001 I think
Agent: Great! Full name?
You: it's Nithin, Nithin Jain
Agent: Secondary info?
You: I was born on 14th May 1990
Agent: ✅ Verified! Pay ₹1,250.75?
You: just clear the full amount
Agent: Card with spaces?
You: 4532 0151 1283 0366
Agent: Expiry?
You: expires December 2027
Agent: CVV as words?
You: one two three
Agent: Name?
You: name on card is Nithin Jain
Agent: ✅ Success! Txn: txn_...
```

## Future Enhancements

- [ ] Multi-language support
- [ ] Payment history tracking
- [ ] Refund processing
- [ ] Voice input integration
- [ ] SMS notifications
- [ ] Dashboard for payment analytics

## License

This project is provided as-is for educational and demonstration purposes.

## Support

For issues or questions, refer to the test output in `eval.py` or review the inline code comments in `agent.py`, `validator.py`, and `tools.py`.

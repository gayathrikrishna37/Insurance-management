"""Input guardrail: hide personal ID numbers in free text BEFORE it is sent to an AI model.

The AI never needs a client's Aadhaar, PAN, card or mobile number to answer a coverage question, so these numbers
should not leave our server. Only the last 4 characters stay visible (like a bank statement), so a message such as
"my Aadhaar 2345 6789 0123" becomes "my Aadhaar XXXX XXXX 0123".
Plain Python regular expressions (text search patterns); no library and no AI involved.
"""
import re

# Order matters: a 16-digit card number also contains 12 digits, so cards are masked before Aadhaar numbers.
_CARD = re.compile(r"(?<!\d)(?:\d{4}[ -]?){3}\d{4}(?!\d)")              # 4111 1111 1111 1111 / 4111-1111-...
_AADHAAR = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")       # 2345 6789 0123 / 234567890123
_MOBILE = re.compile(r"(?<![\d+])(?:\+91[ -]?|0)?[6-9]\d{9}(?!\d)")    # 9876543210 / +91 9876543210
_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE)            # ABCDE1234F


def _keep_last_four_digits(match: re.Match) -> str:
    """Replace every digit except the last 4 with X; spaces and dashes stay, so the text still reads naturally."""
    text = match.group(0)
    digits_to_hide = sum(ch.isdigit() for ch in text) - 4
    out = []
    for ch in text:
        if ch.isdigit() and digits_to_hide > 0:
            out.append("X")
            digits_to_hide -= 1
        else:
            out.append(ch)
    return "".join(out)


def _mask_pan(match: re.Match) -> str:
    """ABCDE1234F -> XXXXX1234X (the letters identify the person, so they are hidden)."""
    pan = match.group(0)
    return "XXXXX" + pan[5:9] + "X"


def mask_personal_numbers(text: str) -> tuple[str, int]:
    """Return (masked text, how many numbers were masked). Text without such numbers is returned unchanged."""
    count = 0
    for pattern, replace in ((_CARD, _keep_last_four_digits), (_AADHAAR, _keep_last_four_digits),
                             (_MOBILE, _keep_last_four_digits), (_PAN, _mask_pan)):
        text, found = pattern.subn(replace, text)
        count += found
    return text, count

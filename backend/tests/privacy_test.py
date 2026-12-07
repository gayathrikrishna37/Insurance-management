"""Tests the input guardrail in app/core/privacy.py (no server, database or AI needed).
Run from the backend folder:  .venv\\Scripts\\python tests\\privacy_test.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "app" can be imported from the tests folder

from app.core.privacy import mask_personal_numbers

# (text the client types, what the AI should receive)
MASKED = [
    ("My Aadhaar is 2345 6789 0123", "My Aadhaar is XXXX XXXX 0123"),
    ("aadhaar 234567890123 please", "aadhaar XXXXXXXX0123 please"),
    ("card 4111 1111 1111 1111 was charged", "card XXXX XXXX XXXX 1111 was charged"),
    ("card 4111-1111-1111-1111", "card XXXX-XXXX-XXXX-1111"),
    ("PAN ABCDE1234F", "PAN XXXXX1234X"),
    ("pan abcde1234f", "pan XXXXX1234X"),
    ("call me on 9876543210", "call me on XXXXXX3210"),
    ("call +91 9876543210 today", "call +XX XXXXXX3210 today"),
]

# Text that must NOT change: amounts, dates, policy numbers, pincodes, ordinary words
UNCHANGED = [
    "My mother was hospitalised 4 days for dengue",
    "The bill was 45000 rupees, cover is 1,00,000",
    "Policy SL-2025-000001 started on 2026-12-03",
    "We live at pincode 600042",
    "Claim amount 38000 for accident damage",
]


def main() -> None:
    passed = 0
    for text, expected in MASKED:
        result, count = mask_personal_numbers(text)
        assert result == expected and count == 1, f"{text!r} -> {result!r} (expected {expected!r})"
        passed += 1
    for text in UNCHANGED:
        result, count = mask_personal_numbers(text)
        assert result == text and count == 0, f"{text!r} was changed to {result!r}"
        passed += 1
    both, count = mask_personal_numbers("Aadhaar 2345 6789 0123 and PAN ABCDE1234F, dengue for 4 days")
    assert both == "Aadhaar XXXX XXXX 0123 and PAN XXXXX1234X, dengue for 4 days" and count == 2, both
    passed += 1
    print(f"All {passed} privacy guardrail checks passed.")


if __name__ == "__main__":
    main()

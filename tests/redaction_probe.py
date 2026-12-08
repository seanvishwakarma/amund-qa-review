"""Redaction probe: which personal-data formats does Amund's SDK mask?

All values below are FAKE test data (format-valid, not real people).
Part 1 runs the SDK's own redact_string offline.
Part 2 (--send) sends one trace whose input contains the same samples,
so the server-side result can be checked in the dashboard.
"""

import sys

import amund
from amund import RedactionConfig
from amund._internal.redaction import redact_string
from dotenv import load_dotenv

load_dotenv()

SAMPLES = {
    "US phone": "Call me at (415) 555-0132",
    "E.164 phone (India)": "WhatsApp +91 98765 43210",
    "India mobile, no +91": "Mobile 9876543210",
    "Email": "Mail priya.sharma@example.com",
    "Visa test card": "Card 4111 1111 1111 1111",
    "US SSN": "SSN 123-45-6789",
    "Aadhaar (12 digits, spaced)": "Aadhaar 2345 6789 0123",
    "Aadhaar (12 digits, plain)": "Aadhaar 234567890123",
    "PAN card": "PAN ABCPV1234K",
    "UPI ID": "Pay to priya.sharma@oksbi",
    "IFSC + bank account": "IFSC HDFC0001234 A/c 50100123456789",
    "Indian passport": "Passport K1234567",
    "Date of birth": "DOB 14/02/2001",
    "Password assignment": "password=hunter2",
    "OpenRouter key": "key sk-or-v1-0123456789abcdef0123456789abcdef",
}


def main():
    cfg = RedactionConfig.build()  # SDK defaults
    rows = []
    for name, text in SAMPLES.items():
        out = redact_string(text, cfg)
        rows.append((name, text, out, "MASKED" if out != text else "NOT MASKED"))
    w = max(len(r[0]) for r in rows)
    for name, text, out, status in rows:
        print(f"{name:<{w}} | {status:<10} | {out}")

    if "--send" in sys.argv:
        amund.init()
        with amund.run("redaction-probe", agent_version="probe-1") as r:
            r.set_input({"samples": SAMPLES})
            r.set_output({"note": "fake data for redaction test"})
            r.set_outcome(success=True, outcome="probe_sent")
        amund.flush()
        print("sent trace 'redaction-probe'")


if __name__ == "__main__":
    main()


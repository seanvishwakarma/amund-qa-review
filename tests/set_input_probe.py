"""Repro: does TracedRun.set_input() show up in the dashboard?

Sends 3 traces (agent 'input-probe'):
  A: set_input(str)  + set_output(str)
  B: set_input(dict) + set_output(dict)
  C: child span with input_data=dict (control) + set_output
Also carries the redaction samples in the OUTPUT and in a span input, so
server-side masking can be checked even if set_input is dropped.
"""

import amund
from dotenv import load_dotenv

from redaction_probe import SAMPLES

load_dotenv()
amund.init()
text = " ; ".join(SAMPLES.values())

with amund.run("input-probe", agent_version="A-str") as r:
    r.set_input("INPUT-A " + text)
    r.set_output("OUTPUT-A " + text)
    r.set_outcome(success=True, outcome="probe_sent")

with amund.run("input-probe", agent_version="B-dict") as r:
    r.set_input({"probe": "INPUT-B", "samples": SAMPLES})
    r.set_output({"probe": "OUTPUT-B", "samples": SAMPLES})
    r.set_outcome(success=True, outcome="probe_sent")

with amund.run("input-probe", agent_version="C-span") as r:
    with amund.span(
        "tool_with_pii",
        span_type="tool",
        input_data={"probe": "SPAN-C", "samples": SAMPLES},
    ):
        pass
    r.set_output("OUTPUT-C " + text)
    r.set_outcome(success=True, outcome="probe_sent")

amund.flush()
print("sent A, B, C")

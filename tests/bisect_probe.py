"""Bisect: which sample makes a dict payload disappear?"""
import amund
from dotenv import load_dotenv
from redaction_probe import SAMPLES
load_dotenv(); amund.init()
for i, (name, text) in enumerate(SAMPLES.items()):
    with amund.run("bisect-probe", agent_version=f"{i:02d}") as r:
        r.set_input({"sample": {name: text}}); r.set_output({"sample": {name: text}})
        r.set_outcome(success=True, outcome="probe_sent")
amund.flush(); print("sent", len(SAMPLES))

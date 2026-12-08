"""Minimal repro: nested dict passed to set_input/set_output is not shown."""
import amund
from dotenv import load_dotenv
load_dotenv(); amund.init()
cases = {
    "D-flat": {"a": "hello"},
    "E-nested": {"a": {"b": "hello"}},
    "F-list": {"a": ["hello", "world"]},
}
for ver, data in cases.items():
    with amund.run("nested-probe", agent_version=ver) as r:
        r.set_input(data); r.set_output(data)
        r.set_outcome(success=True, outcome="probe_sent")
amund.flush(); print("sent", list(cases))

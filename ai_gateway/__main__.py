from .core import demo_gateway, Principal, Request
import json
if __name__ == "__main__":
    gateway, audit = demo_gateway()
    print(json.dumps(gateway.handle(Request("Summarize synthetic policy", "internal", 64), Principal("demo-tenant", "demo-subject", ("AI.Invoke",))),indent=2))
    print(json.dumps(audit,indent=2))

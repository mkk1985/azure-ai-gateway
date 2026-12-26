import json
from pathlib import Path
from ai_gateway.core import *
def fail(_): raise TransientBackendError()
def evaluate(cases):
    rows=[]
    for c in cases:
        provider=fail if c.get("failure") else (lambda _: BackendResult("api_key=fictional",1)) if c.get("unsafe") else (lambda _: BackendResult("answer",99999)) if c.get("bad_usage") else None
        g,log=demo_gateway(limit=c.get("limit",1000),primary=provider)
        p=Principal("fictional-tenant","subject",("AI.Invoke",) if c.get("role",True) else ())
        try: outcome=g.handle(Request(c.get("prompt","question"),c.get("classification","public"),c.get("max_output",16)),p)["route"]
        except Denied as e: outcome=e.code
        rows.append({"id":c["id"],"expected":c["expected"],"actual":outcome,"passed":outcome==c["expected"]})
    return {"total":len(rows),"passed":sum(r["passed"] for r in rows),"cases":rows}
if __name__=="__main__":
    result=evaluate(json.loads(Path("evals/cases.json").read_text())); print(json.dumps(result,indent=2)); raise SystemExit(result["passed"]!=result["total"])

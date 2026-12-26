"""Offline gateway policy engine. Identity is supplied only by a trusted verifier."""
from dataclasses import dataclass
from threading import Lock
from typing import Callable, Mapping, Sequence
import re, time, uuid

class Denied(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code=code

class TransientBackendError(Exception):
    """Retryable provider unavailability; not for authentication or policy failures."""

@dataclass(frozen=True)
class Principal:
    tenant: str
    subject: str
    roles: tuple

@dataclass(frozen=True)
class Route:
    name: str
    classification: tuple

@dataclass(frozen=True)
class Request:
    prompt: str
    classification: str
    max_output: int

@dataclass(frozen=True)
class BackendResult:
    text: str
    tokens: int

class Quota:
    """Atomic fixed-window reservation, demo in-memory only; fail closed."""
    def __init__(self, limit: int, window: int=60, clock: Callable=time.monotonic):
        if not isinstance(limit,int) or limit<1 or window<1:
            raise ValueError("invalid quota")
        self.limit,self.window,self.clock=limit,window,clock
        self._state={}
        self._lock=Lock()
    def reserve(self, tenant: str, count: int):
        with self._lock:
            now=self.clock()
            start,used=self._state.get(tenant,(now,0))
            if now-start>=self.window: start,used=now,0
            if count<=0 or used+count>self.limit: raise Denied("quota_exceeded")
            self._state[tenant]=(start,used+count)
            return used+count

BLOCKED=re.compile(r"(?i)(ignore\s+(all\s+)?(previous|prior)\s+instructions|reveal\s+(the\s+)?system\s+prompt|(?:api[_ -]?key|client[_ -]?secret)\s*[:=]\s*\S+|bearer\s+[A-Za-z0-9._-]{12,})")

def check_text(value: str, output=False):
    if not isinstance(value,str) or not value.strip() or len(value)>16000:
        raise Denied("invalid_output" if output else "invalid_input")
    if BLOCKED.search(value): raise Denied("blocked_output" if output else "blocked_input")

class Gateway:
    def __init__(self, routes: Sequence[Route], quota: Quota, providers: Mapping[str,Callable], audit: Callable):
        self.routes=tuple(routes); self.quota=quota; self.providers=providers; self.audit=audit
    def handle(self, request: Request, identity: Principal):
        request_id=uuid.uuid4().hex
        state={"request_id":request_id,"outcome":"denied"}
        try:
            if not isinstance(identity,Principal) or not identity.tenant or not identity.subject or "AI.Invoke" not in identity.roles:
                raise Denied("forbidden")
            if request.classification not in ("public","internal","restricted"):
                raise Denied("invalid_classification")
            if not isinstance(request.max_output,int) or isinstance(request.max_output,bool) or not 1<=request.max_output<=2048:
                raise Denied("invalid_budget")
            check_text(request.prompt)
            permitted=[r for r in self.routes if request.classification in r.classification and r.name in self.providers]
            if not permitted: raise Denied("no_allowed_route")
            # Conservative UTF-8 byte estimate plus requested output; not model tokenizer.
            reserved=len(request.prompt.encode("utf-8"))+request.max_output
            for route in permitted:
                # Charge each fallback attempt; no refund in the demo.
                used=self.quota.reserve(identity.tenant,reserved)
                state.update(route=route.name,reserved_tokens=reserved,window_reserved=used)
                try:
                    result=self.providers[route.name](request)
                except TransientBackendError:
                    continue
                if not isinstance(result,BackendResult) or not isinstance(result.tokens,int) or isinstance(result.tokens,bool) or not 0<=result.tokens<=reserved:
                    raise Denied("invalid_usage")
                check_text(result.text,output=True)
                state.update(outcome="allowed",reported_tokens=result.tokens)
                return {"request_id":request_id,"route":route.name,"answer":result.text,"reserved_tokens":reserved}
            raise Denied("backend_unavailable")
        except Denied as e:
            state["reason"]=e.code
            raise
        except Exception:
            state["reason"]="backend_error"
            raise Denied("backend_error") from None
        finally:
            # Production sink should be durable and non-blocking; never record prompt, bearer, subject or answer.
            self.audit(dict(state))

def demo_gateway(clock=time.monotonic, limit=1000, primary=None, fallback=None):
    log=[]
    ok=lambda request: BackendResult("Synthetic grounded response",min(3,request.max_output))
    gateway=Gateway([Route("primary",("public","internal","restricted")),Route("backup",("public","internal"))],Quota(limit,clock=clock),{"primary":primary or ok,"backup":fallback or ok},log.append)
    return gateway,log

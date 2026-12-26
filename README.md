# Azure Enterprise AI Gateway

[![Test and evaluate](https://github.com/mkk1985/azure-ai-gateway/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mkk1985/azure-ai-gateway/actions/workflows/ci.yml)

A reference implementation of an enterprise AI gateway for governed access to Azure OpenAI deployments. Demonstrates request authorization, per-tenant reservations, allowlisted routes, bounded fallback, prompt/credential guardrails and redacted audit events.

## Run locally (no credentials)

```bash
python -m ai_gateway
python -m unittest discover -s tests -v
python -m evals.run
```

The demonstration principal is constructed in-process; it is not an authentication endpoint. The optional Entra JWT verifier requires `pip install 'PyJWT[crypto]'` and tenant/audience configuration; never accept a client-supplied identity object or classification in production.

## Request flow

1. Authenticate at the trusted identity boundary and require the AI.Invoke role.
2. Validate request size, classification, and output budget; reject injection/credential patterns.
3. Choose only policy-approved routes; reserve estimated tokens atomically before each provider attempt.
4. Fail over only on a typed transient failure, never to unauthorized regions or on policy errors.
5. Validate provider usage and response; return a correlated response and record redacted audit metadata.

Review [architecture and ADRs](docs/architecture.md), [APIM policy template](apim/policy.xml), [security](SECURITY.md), [tests](tests/), and [evaluation harness](evals/). The runnable engine is offline. No Azure service is provisioned and the APIM policy has not been deployed. Heuristic guards, fixed-window memory quota, and byte estimates must be replaced/hardened for a production rollout.

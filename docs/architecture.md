# Gateway architecture

```mermaid
flowchart LR
 U[Client] -->|Entra bearer| A[API Management]
 A --> V[Validate audience / issuer / role]
 V --> Q[Rate and token quota]
 Q --> R[Trusted backend routing]
 R -->|Managed identity| M[Azure OpenAI]
 R -->|Transient only / allowed class| F[Approved fallback]
 R --> T[Redacted metrics]
```

The runnable Python gateway models the policy decision point; `apim/policy.xml` is an illustrative API-level APIM fragment, not a deployed APIM instance. A real application must derive classification from trusted policy/data labels, not client claims. The service-level APIM token quota is a separate enforcement layer from the local reservation engine.

| Decision | Alternative | Rationale |
|---|---|---|
| Entra token validation | Shared API key | Bound audience, issuer, expiry and role |
| Managed identity to model | Static model key | Avoid long-lived shared credentials |
| Classification-aware fallback | Any available deployment | Keep restricted data within approved boundaries |
| Atomic reservations | Count after completion only | Prevent oversubscription; each attempted call consumes allowance |
| Redacted events | Prompt logs | Capture operation metadata without sensitive text |

## Production checklist

Configure tenant, audience and named trusted backend in APIM; bind managed identity with least privilege (Cognitive Services OpenAI User on the target account). Restrict policy editor access and egress; use private endpoints where required. Distributed quotas need a durable, atomic store and tokenizer-aware estimates. Propagate correlation IDs, capture model usage, latency, routing failures, and per-tenant aggregation without content. Test real issuer keys, identity rotation, regional failover, APIM policy deployment and content-safety integration. Use formal threat model and load testing before rollout.

References: [Entra token validation](https://learn.microsoft.com/en-us/azure/api-management/validate-azure-ad-token-policy), [managed identity](https://learn.microsoft.com/en-us/azure/api-management/authentication-managed-identity-policy), [Azure OpenAI token limit](https://learn.microsoft.com/en-us/azure/api-management/azure-openai-token-limit-policy).

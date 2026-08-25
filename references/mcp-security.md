# MCP / control-plane R3 checklist

Record evidence or a blocker for every applicable item:

- Authentication establishes the caller identity and fails closed.
- Per-tool and per-resource authorization occurs server-side, not merely in UI/prompt policy.
- Tool exposure defaults deny; least privilege applies to credentials, filesystem, network, and downstream APIs.
- Parameters are type/shape/range/path validated with size, time, concurrency, and resource limits.
- URLs and redirects prevent SSRF; outbound egress is explicitly bounded.
- Responses, errors, logs, traces, and schemas do not expose secrets or unnecessary private data.
- Mutations define replay, idempotency, confirmation, and destructive-action boundaries.
- The server cannot be used as a confused deputy or compose apparently safe tools to bypass approval.
- Upstream data and tool output are untrusted prompt-injection sources.
- Cross-user, tenant, session, and resource isolation is enforced and tested.
- Rate limits and exhaustion controls cover CPU, memory, disk, connections, queues, and downstream quotas.
- Audit records identify actor, action, target, decision, result, and correlation ID without leaking secrets.
- Rollback/recovery is tested and does not require the MCP/control plane itself to be healthy.
- Apparently read-only tools are assessed for data leakage that enables later privileged writes.
- Tailnet/private placement is not treated as authentication or authorization.

Also test negative paths: missing/invalid identity, unauthorized tool and resource, boundary sizes, malicious URL/path, repeated mutation, concurrent mutation, injected upstream content, cross-user identifier, downstream timeout, audit failure, and out-of-band recovery.


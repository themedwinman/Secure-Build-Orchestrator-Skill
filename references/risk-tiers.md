# Risk classification

Classify from concrete capabilities and transitions, not project labels. The highest matching characteristic controls the entire bounded phase. Private/tailnet placement reduces reachability, not authorization risk.

## R0 — Disposable

Throwaway experiments, static test content, or scripts with no secrets, persistent sensitive data, privilege, or irreversible action. Use a cheap worker and deterministic verification. Omit model review only where deterministic evidence fully covers the acceptance boundary.

## R1 — Standard

Ordinary internal applications with bounded privileges, no unusually sensitive data, and no control-plane capability. Terra or Sonnet normally implements. Run deterministic checks and use lightweight independent review where judgment adds evidence.

## R2 — Sensitive

Any authentication, secrets, persistent/private data, external API writes, public backend, or meaningful authorization boundary. Sol scopes the phase; Terra/Sonnet usually implements; fresh Sol and explicit security reviews are required. `SECURITY.md` is required.

## R3 — Critical

Any MCP or agent-actuated tool server, deployment infrastructure, Docker/root/system control, credential management, identity infrastructure, security tooling, destructive remote operation, or capability to control another system. Sol controls each bounded phase. Require isolated implementation, deterministic evidence, fresh Sol security review, cross-provider adversarial review when available, applicable owner drills, deployment/exposure gates, and `SECURITY.md`.

## Mechanical questions

Answer yes/no and retain the reasons in the packet:

1. Can it access secrets or private/persistent data?
2. Can it authenticate, authorize, or act for another identity?
3. Can it write externally, expose a service, or cause irreversible effects?
4. Can it control hosts, containers, deployments, credentials, tools, or other systems?
5. Does failure impair an independent recovery path?

Any yes selects at least R2; questions 4 or 5 select R3. MCP selects R3 unconditionally.


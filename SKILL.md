---
name: xihu-yizhan-backend-ops
description: "Use this skill for 溪湖驿站 backend operations through the agent API: exchange `AGENT_CLIENT_ID` and `AGENT_CLIENT_SECRET` for a short-lived token, then read dashboard summaries and weekly trends, inspect pending guild reviews, fetch guild verification details, run AI-assisted guild review, approve or reject guild reviews, send operational messages, publish announcements, and perform other remote management actions through `/api/v1/agent/**` without a human admin password. Trigger this skill when the task mentions 溪湖驿站 backend, backend operations, agent clients, agent token exchange, dashboard data, weekly trend, guild review, guild approval, guild rejection, AI review, message sending, announcement publishing, remote admin automation, or skill-based access to the management backend."
---

# 溪湖驿站后台运营能力

Use this skill to operate the 溪湖驿站 backend's agent-facing admin API safely from a remote environment.

## Quick Start

1. Confirm the runtime can reach the backend over the network.
2. Require these environment variables before making any request:
   `AGENT_API_BASE_URL`
   `AGENT_CLIENT_ID`
   `AGENT_CLIENT_SECRET`
3. Never use a human admin password. Always exchange client credentials for a short-lived token first.
4. Use `scripts/agent_api.py` for deterministic calls when Python is available.
5. Read [references/agent-api.md](./references/agent-api.md) when you need endpoint details, scopes, or troubleshooting guidance.
6. Assume user-visible content created through Agent routes may be stamped by the backend with `Agent:<name> <timestamp>` for auditability.

## Workflow

### 1. Validate connectivity

- Reject `localhost`, `127.0.0.1`, or other machine-local base URLs unless the agent is running on the same host as the backend.
- Prefer a full remote base URL such as `https://admin.example.com/api/v1`.
- If the user says the backend is remote but the configured base URL is local-only, stop and explain that the agent cannot reach it from another machine.

### 2. Exchange credentials for a token

- Request `POST /agent/auth/token`.
- Ask only for the scopes needed by the current task.
- Treat the returned access token as short-lived session state, not long-term configuration.

### 3. Call the scoped API

- Include `Authorization: Bearer <token>` on each request.
- Prefer the dedicated agent routes under `/agent/**`.
- Do not fall back to `/admin/**` unless the user explicitly wants a backend change and understands the security impact.

### 4. Report clearly

- Tell the user which scope was used.
- Include the exact endpoint path you called.
- If a request fails, report whether the problem is network reachability, bad credentials, missing scope, or backend validation.

## Preferred Tooling

### Python available

Use `scripts/agent_api.py`:

```bash
python scripts/agent_api.py token --scope dashboard.read
python scripts/agent_api.py request GET /agent/dashboard/summary --scope dashboard.read
python scripts/agent_api.py request POST /agent/announcements --scope content.publish --body-file payload.json
```

### Python unavailable

Use shell-native HTTP tools and follow the request patterns in [references/agent-api.md](./references/agent-api.md).

## Safety Rules

- Never store `AGENT_CLIENT_SECRET` in the skill itself.
- Never log plaintext secrets in normal output.
- If a secret was pasted into chat or another unsafe place, recommend rotating it.
- Keep requested scopes minimal.
- Assume remote execution by default. Do not hardcode local development addresses.

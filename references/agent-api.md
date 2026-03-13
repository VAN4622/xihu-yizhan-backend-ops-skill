# 溪湖驿站后台运营 API 参考

## Required environment variables

- `AGENT_API_BASE_URL`
  Example: `https://admin.example.com/api/v1`
- `AGENT_CLIENT_ID`
- `AGENT_CLIENT_SECRET`

Optional:

- `AGENT_DEFAULT_SCOPE`
  Used only when no `--scope` is passed to the helper script.

## Reachability rule

If the backend runs on your local machine but the agent runs on a remote machine, `localhost` will not work.

Bad example:

```text
AGENT_API_BASE_URL=http://localhost:8000/api/v1
```

Good example:

```text
AGENT_API_BASE_URL=https://your-remote-host.example.com/api/v1
```

## Token exchange

Request:

```http
POST /agent/auth/token
Content-Type: application/json

{
  "client_id": "your-client-id",
  "client_secret": "your-client-secret",
  "scope": "dashboard.read"
}
```

Response shape:

```json
{
  "code": 0,
  "message": "Token签发成功",
  "data": {
    "access_token": "jwt...",
    "token_type": "Bearer",
    "expires_in": 900,
    "scope": "dashboard.read",
    "agent": {
      "id": 1,
      "name": "huajin",
      "client_id": "huajin-b7333bb6",
      "status": "active",
      "granted_scopes": ["dashboard.read"],
      "allowed_scopes": ["dashboard.read", "content.publish"]
    }
  }
}
```

## Current scopes

- `dashboard.read`
  Read dashboard summary data.
- `guild.review.read`
  Read pending guild review items.
- `guild.review.write`
  Approve or reject pending guild review items.
- `content.publish`
  Create announcements through the agent facade.
- `game.manage`
  Reserved for game and parser configuration workflows.
- `message.send`
  Reserved for message-sending workflows.
- `user.manage`
  Reserved for user-management workflows.

## Current agent routes

- `POST /agent/auth/token`
- `GET /agent/me`
- `GET /agent/dashboard/summary`
- `GET /agent/dashboard/weekly-trend`
- `GET /agent/guilds/pending`
- `GET /agent/guilds/{guild_id}/verify-detail`
- `POST /agent/guilds/{guild_id}/ai-review`
- `POST /agent/guilds/{guild_id}/approve`
- `POST /agent/guilds/{guild_id}/reject`
- `POST /agent/messages/send`
- `POST /agent/announcements`

## Agent signature rule

For user-visible content created through Agent routes, the backend appends an audit footer:

```text
Agent:<agent-name> YYYY-MM-DD HH:MM:SS +0800
```

Currently this applies to:

- `POST /agent/messages/send`
- `POST /agent/announcements`

## Example payloads

### Read dashboard summary

Scope:

```text
dashboard.read
```

Request:

```http
GET /agent/dashboard/summary
Authorization: Bearer <token>
```

### Read weekly trend

Scope:

```text
dashboard.read
```

Request:

```http
GET /agent/dashboard/weekly-trend?type=users
Authorization: Bearer <token>
```

### Read pending guilds

Scope:

```text
guild.review.read
```

Request:

```http
GET /agent/guilds/pending?limit=20
Authorization: Bearer <token>
```

### Read guild verify detail

Scope:

```text
guild.review.read
```

Request:

```http
GET /agent/guilds/123/verify-detail
Authorization: Bearer <token>
```

### Run AI guild review

Scope:

```text
guild.review.read
```

Request:

```http
POST /agent/guilds/123/ai-review
Authorization: Bearer <token>
```

### Approve a guild

Scope:

```text
guild.review.write
```

Request:

```http
POST /agent/guilds/123/approve
Authorization: Bearer <token>
```

### Reject a guild

Scope:

```text
guild.review.write
```

Request:

```http
POST /agent/guilds/123/reject
Authorization: Bearer <token>
```

Request body example:

```json
{
  "remark": "截图信息不完整，请补充成员页和角色主页凭证。"
}
```

### Create announcement

Scope:

```text
content.publish
```

Request body example:

```json
{
  "title": "系统维护通知",
  "content": "今晚 22:00 - 23:00 进行系统维护。",
  "type": "important",
  "display_position": "all",
  "priority": 100,
  "is_active": true,
  "start_time": "2026-03-13T22:00:00Z",
  "end_time": "2026-03-13T23:00:00Z"
}
```

The backend will append an `Agent:<name> <timestamp>` signature line to `content`.

### Send a system message

Scope:

```text
message.send
```

Request body example:

```json
{
  "receiver_id": 1001,
  "title": "审核提醒",
  "content": "你的帮派申请已通过，请前往查看。",
  "type": "system",
  "data": {
    "guild_id": 123
  }
}
```

The backend will append an `Agent:<name> <timestamp>` signature line to `content`.

## Troubleshooting

### Connection refused

Usually means the agent cannot reach the configured host or port.

Check:

- Is `AGENT_API_BASE_URL` a remote-reachable address?
- Is the backend process listening on the remote host?
- Are firewall, reverse proxy, or ingress rules open?

### 401 invalid credentials

Usually means:

- `AGENT_CLIENT_ID` is wrong
- `AGENT_CLIENT_SECRET` is wrong
- the secret was rotated
- the client status is `disabled`

### 403 missing scope

The client exists, but the requested scope is not granted or the token was issued for a different scope set.

### Secret exposure

If the secret was pasted into a chat, ticket, or log, rotate it immediately from the admin UI.

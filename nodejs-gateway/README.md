# nodejs-gateway

**Monorepo overview:** [../README.md](../README.md)

Node.js / Express gateway that receives Feishu webhook events and, when `USE_PYTHON_AGENT=true`, forwards them to the [python-agent](../python-agent/README.md) for AI-powered routing and labelling.

## Stack

| Layer | Technology |
|-------|-----------|
| Runtime | Node.js 20 |
| Framework | Express 4 |
| Language | TypeScript 5 |
| HTTP client | Axios 1 |
| Tests | Jest + ts-jest + supertest |

## Quick start

```bash
cp .env.example .env
npm install
npm run dev          # dev server (ts-node)
npm run build        # compile TypeScript → dist/
npm start            # run compiled output
```

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `3000` | Port the gateway listens on |
| `USE_PYTHON_AGENT` | `false` | Set `true` to forward to python-agent |
| `PYTHON_AGENT_URL` | `http://localhost:8000` | Python Agent base URL |

## API endpoints

### `GET /health`

Returns gateway status.  When `USE_PYTHON_AGENT=true`, also probes `/health` on
the Python Agent and reports `python_agent: "up"` or `"down"`.

**Response (flag off)**
```json
{ "status": "ok", "gateway": "nodejs-gateway", "python_agent": "disabled" }
```

### `POST /internal/feishu/message`

Receives Feishu chat message events.

- Flag **off**: returns `{ "ok": true, "mode": "stub" }`
- Flag **on**: calls `POST /routing/decide` on Python Agent

### `POST /internal/feishu/interactive`

Receives Feishu card interactive callbacks.

- Flag **off**: stub
- Flag **on**: calls `POST /jd/label` on Python Agent

### `GET /internal/feishu/auth`

Handles Feishu OAuth challenge / URL verification.  Passes `challenge` query
param back immediately (required by Feishu webhook setup).

## Testing

```bash
npm test             # run Jest with coverage report
```

Coverage thresholds: **80% branches, functions, lines, statements**.

## Feature flag pattern

```typescript
import { usePythonAgent } from './middleware/feature-flag';

if (usePythonAgent()) {
  // delegate to Python Agent
} else {
  // legacy no-op stub
}
```

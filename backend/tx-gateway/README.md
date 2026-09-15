# tx-gateway (Container C — Go 1.22 + Fiber v2)
**Port:** `:8006` (internal) | **Status:** 🔨 To build

## What goes here
| File | Description |
|------|-------------|
| `Dockerfile` | Multi-stage: `golang:1.22-alpine` → `scratch` (~10 MB image) |
| `go.mod` | Module: `schrodingdx/tx-gateway` |
| `main.go` | Fiber app init + graceful shutdown (SIGINT/SIGTERM) |
| `config/config.go` | Env config (PORT, upstream URLs, CB thresholds) |
| `middleware/ratelimit.go` | 30 req/min sliding-window rate limiter |
| `middleware/circuitbreaker.go` | 3-state CB wrapping `tx-langgraph-engine:8008` |
| `middleware/validate.go` | JSON schema validation for `TherapeuticDesignRequest` |
| `proxy/proxy.go` | Reverse proxy → `tx-langgraph-engine:8008` |
| `routes/tx_routes.go` | Route table wiring with CB + validation |

## Routes
- `POST /api/tx/design`
- `GET  /api/tx/status/:task_id`
- `GET  /api/tx/candidates/:task_id`
- `GET  /health`

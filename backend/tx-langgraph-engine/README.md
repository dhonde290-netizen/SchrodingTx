# tx-langgraph-engine (Container E — Python 3.11 + LangGraph + FastAPI)
**Port:** `:8008` (exposed to host for SSE streaming) | **Status:** 🔨 To build

## What goes here
| File | Description |
|------|-------------|
| `Dockerfile` | `python:3.11-slim`, non-root (`txuser`), port 8008 |
| `requirements.txt` | langgraph, fastapi, uvicorn, httpx, redis, asyncpg, pydantic[v2], sse-starlette |
| `main.py` | FastAPI entry — `/api/tx/orchestrate`, `/api/tx/stream/:task_id`, `/api/tx/result/:task_id`, `/health` |
| `config.py` | All upstream URLs (crispr-engine, tx-quantum-engine, delivery-optimizer), Redis URL, DB URL |
| `schemas.py` | `TherapeuticDesignRequest`, `TherapeuticDesignResponse` |
| `state.py` | `TherapeuticState` TypedDict (the pipeline state bag) |
| `src/therapeutic_client.py` | HTTP client for downstream services (from SchrodingTx) |
| `src/pipeline/tx_state_machine.py` | `TxLangGraphPipeline` — 9-node LangGraph state machine |

## Node Pipeline (T1 → T9)
| Node | Calls |
|------|-------|
| T1 TxIngestionAgent | Internal |
| T2 PAMScanNode | `crispr-engine:8002` |
| T3 gRNADesignNode | `crispr-engine:8002` |
| T4 QuantumScoringNode | `tx-quantum-engine:8009` |
| T5 OffTargetFilterNode | `crispr-engine:8002` |
| T6 RepairOutcomeNode | `tx-quantum-engine:8009` |
| T7 DeliveryOptimizationNode | `delivery-optimizer:8007` |
| T8 TxRankerNode | `crispr-engine:8002` → PostgreSQL |
| T9 TxReportNode | Redis SSE `done` event |

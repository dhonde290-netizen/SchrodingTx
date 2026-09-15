# delivery-optimizer (Container D — Python 3.11 + XGBoost + FastAPI)
**Port:** `:8007` (internal) | **Status:** 🔨 To build

## What goes here
| File | Description |
|------|-------------|
| `Dockerfile` | `python:3.11-slim`, non-root (`deliveryuser`), port 8007 |
| `requirements.txt` | xgboost, scikit-learn, fastapi, uvicorn, pydantic[v2], numpy |
| `main.py` | FastAPI entry — `/api/delivery/optimize`, `/api/delivery/vehicles`, `/health` |
| `config.py` | Env config: MODEL_PATH, PORT, LOG_LEVEL, DATA_DIR |
| `schemas.py` | `DeliveryOptimizeRequest`, `DeliveryVehicle`, `DeliveryOptimizeResponse` |
| `src/delivery_optimizer.py` | Rule + XGBoost hybrid; graceful fallback if model .pkl absent |
| `src/train_delivery_model.py` | Synthetic data gen + XGBoost training → `/data/checkpoints/delivery_model.pkl` |

## Delivery Vehicles
LNP (Liver/HDR) · AAV (CNS/Muscle) · RNP (Ex vivo) · Electroporation (NHEJ/KO)

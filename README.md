# SANAD Inventory Optimization System

Aerospace inventory optimization system with React frontend and FastAPI backend.

## Quick Start

Run `start.bat` to launch both backend and frontend automatically.

Or manually:

### 1. Start the Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

Backend runs at: **http://localhost:8000**

### 2. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: **http://localhost:5173**

---

## Features

| Tab | Description |
|-----|-------------|
| **Dashboard** | Real-time KPIs, stock status, criticality charts, alerts |
| **Inventory Browser** | Browse, filter, search all components with detail drawer |
| **ML Forecast** | Machine learning predictions (Random Forest, Exponential Smoothing) |
| **Optimization** | Calculate EOQ, safety stock, reorder points, service levels |
| **Reorder** | Reorder recommendations with urgency levels |
| **ABC Analysis** | Classify inventory by criticality and value |
| **AI Assistant** | Ask questions about your inventory |
| **Settings** | Theme (light/dark) and notification preferences |

---

## Tech Stack

### Frontend
- React 18 + TypeScript
- Tailwind CSS v4
- Framer Motion (animations)
- Recharts (charts)
- Lucide React (icons)
- React Router v7

### Backend
- FastAPI
- Pandas, NumPy, SciPy
- Scikit-learn (ML models)

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard` | GET | Dashboard KPIs and charts |
| `/api/data` | GET | All component data |
| `/api/forecast` | POST | Run demand forecast |
| `/api/ml-forecast` | POST | Run ML forecast |
| `/api/optimization` | POST | Run optimization |
| `/api/reorder` | POST | Calculate reorder recommendations |
| `/api/abc` | POST | Run ABC analysis |
| `/api/ai` | POST | AI assistant query |

---

## Mathematical Models

### Safety Stock
```
SS = Z × σ × √(Lead Time)
```

### Reorder Point
```
ROP = (Daily Demand × Lead Time) + Safety Stock
```

### Economic Order Quantity (EOQ)
```
EOQ = √(2 × Annual Demand × Order Cost / Holding Cost)
```

### Stockout Risk
```
P(Demand > Stock) during lead time
```

### Weibull Failure Rate
```
F(t) = 1 - exp(-(t/η)^β)
```

---

## Criticality Weights

| Level | Weight | Target Service Level |
|-------|--------|---------------------|
| Flight Critical | 4.0 | 99% |
| Mission Critical | 3.0 | 97% |
| Essential | 2.0 | 95% |
| Non-Essential | 1.0 | 90% |

---

## Data

The system loads data from `data/components.csv` with columns:
- `component_id`, `part_name`, `model`
- `criticality` (Flight Critical, Mission Critical, Essential, Non-Essential)
- `current_stock`, `min_stock_level`, `max_stock_level`
- `reorder_point`, `reorder_quantity`
- `unit_cost`, `lead_time_days`
- `avg_monthly_demand`, `demand_cv`, `demand_trend`
- `mtbf_hours`, `weibull_shape_beta`, `weibull_scale_eta_hours`
- `failure_impact_score`

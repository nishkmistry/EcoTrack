# EcoTrack Frontend

React (Vite) dashboard for EcoTrack. Visualizes MongoDB geo-temporal pollution data,
DBSCAN hotspots, Isolation Forest anomalies, and Copernicus CAMS PM2.5 forecasts.

## Stack
- **React 19** + **Vite**
- **react-leaflet** + Leaflet (hotspot map)
- **Recharts** (trends & city comparison)
- **lucide-react** (icons)

## Run

```powershell
npm.cmd install
npm.cmd run dev
```

The dev server proxies to the FastAPI backend at `http://localhost:8000` (see the
`API_BASE` constant in `src/App.jsx`). Start the backend first with:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { Activity, AlertTriangle, Cpu, MapPin, Wind } from "lucide-react";

const API_BASE = "http://localhost:8000/api";

const POLLUTANT_OPTIONS = [
  { key: "pm25", label: "PM2.5" },
  { key: "pm10", label: "PM10" },
  { key: "no2", label: "NO₂" },
  { key: "so2", label: "SO₂" },
  { key: "co", label: "CO" },
  { key: "o3", label: "O₃" },
];

export default function App() {
  const [locations, setLocations] = useState([]);
  const [selectedLoc, setSelectedLoc] = useState("LOC003");
  const [selectedPollutant, setSelectedPollutant] = useState("pm25");
  const [latestPollutants, setLatestPollutants] = useState([]);
  const [hotspots, setHotspots] = useState([]);
  const [summary, setSummary] = useState([]);
  const [trends, setTrends] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [allPredictions, setAllPredictions] = useState([]);
  const [apiError, setApiError] = useState(null);
  const [cityQuery, setCityQuery] = useState("");
  const [addingCity, setAddingCity] = useState(false);

  const handleAddCity = async (e) => {
    e.preventDefault();
    if (!cityQuery.trim()) return;
    setAddingCity(true);
    try {
      const res = await fetch(`${API_BASE}/locations/add?name=${encodeURIComponent(cityQuery.trim())}`, { method: "POST" });
      if (!res.ok) throw new Error("City not found");
      const data = await res.json();
      setLocations((prev) => (prev.some((l) => l._id === data.location._id) ? prev : [...prev, data.location]));
      setAllPredictions((prev) => [data.forecast, ...prev.filter((p) => p.location_id !== data.location._id)]);
      setSelectedLoc(data.location._id);
      setCityQuery("");
    } catch (err) {
      setApiError(err.message);
    } finally {
      setAddingCity(false);
    }
  };

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE}/locations`).then((r) => r.json()),
      fetch(`${API_BASE}/hotspots`).then((r) => r.json()),
      fetch(`${API_BASE}/pollution/summary`).then((r) => r.json()),
      fetch(`${API_BASE}/predictions/all`).then((r) => r.json()),
    ])
      .then(([locs, hs, sum, allPreds]) => {
        setLocations(locs);
        setHotspots(hs);
        setSummary(sum);
        setAllPredictions(allPreds);
        setApiError(null);
      })
      .catch((err) => {
        console.error(err);
        setApiError("Cannot connect to EcoTrack API (http://localhost:8000). Ensure Docker MongoDB and FastAPI uvicorn are running.");
      });
  }, []);

  useEffect(() => {
    if (!selectedLoc) return;
    Promise.all([
      fetch(`${API_BASE}/pollution/trends/${selectedLoc}?pollutant=${selectedPollutant}&limit=120`).then((r) => r.json()),
      fetch(`${API_BASE}/pollution/latest/${selectedLoc}`).then((r) => r.json()),
      fetch(`${API_BASE}/anomalies?location_id=${selectedLoc}&limit=10`).then((r) => r.json()),
      fetch(`${API_BASE}/predict/${selectedLoc}`, { method: "POST" }).then((r) => r.json()),
    ])
      .then(([tr, latest, anom, pred]) => {
        setTrends(
          tr.map((d) => ({
            ...d,
            time: new Date(d.timestamp).toLocaleString([], {
              month: "short",
              day: "numeric",
              hour: "2-digit",
            }),
          }))
        );
        setLatestPollutants(Array.isArray(latest) ? latest : []);
        setAnomalies(anom);
        setPrediction(pred);
      })
      .catch(console.error);
  }, [selectedLoc, selectedPollutant]);

  const activePollutantLabel =
    POLLUTANT_OPTIONS.find((p) => p.key === selectedPollutant)?.label || selectedPollutant.toUpperCase();

  const currentSummary = summary.find((s) => s._id === selectedLoc);

  return (
    <div style={{ minHeight: "100vh", background: "#0f172a", color: "#e2e8f0", padding: "24px", fontFamily: "system-ui, sans-serif" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px", flexWrap: "wrap", gap: "12px" }}>
        <div>
          <h1 style={{ fontSize: "1.85rem", fontWeight: 800, margin: 0, background: "linear-gradient(90deg, #38bdf8, #818cf8)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
            EcoTrack
          </h1>
          <p style={{ margin: "4px 0 8px", color: "#94a3b8", fontSize: "0.9rem" }}>
            Geo-Temporal Environmental Intelligence &amp; Copernicus CAMS Forecasting (MongoDB + ML)
          </p>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            {["OpenAQ v3", "NASA POWER", "Open-Meteo ERA5", "Copernicus CAMS 0.4°"].map((src) => (
              <span key={src} style={{ fontSize: "0.72rem", padding: "3px 10px", borderRadius: "999px", background: "rgba(56, 189, 248, 0.12)", color: "#7dd3fc", border: "1px solid rgba(56, 189, 248, 0.25)" }}>
                ● {src}
              </span>
            ))}
          </div>
        </div>

        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          <form onSubmit={handleAddCity} style={{ display: "flex", gap: "6px" }}>
            <input
              type="text"
              placeholder="Add any city (e.g. Pune)..."
              value={cityQuery}
              onChange={(e) => setCityQuery(e.target.value)}
              style={{
                background: "#1e293b",
                color: "#f8fafc",
                border: "1px solid #334155",
                borderRadius: "8px",
                padding: "8px 12px",
                fontSize: "0.9rem",
              }}
            />
            <button
              type="submit"
              disabled={addingCity}
              style={{
                background: "#0284c7",
                color: "#fff",
                border: "none",
                borderRadius: "8px",
                padding: "8px 14px",
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              {addingCity ? "Adding..." : "Add & Forecast"}
            </button>
          </form>

          <select
            value={selectedLoc}
            onChange={(e) => setSelectedLoc(e.target.value)}
            style={{
              background: "#1e293b",
              color: "#f8fafc",
              border: "1px solid #334155",
              borderRadius: "8px",
              padding: "8px 14px",
              fontSize: "0.95rem",
            }}
          >
            {locations.map((loc) => (
              <option key={loc._id} value={loc._id}>
                {loc.name}, {loc.state}
              </option>
            ))}
          </select>
        </div>
      </header>

      {apiError && (
        <div style={{ background: "rgba(239, 68, 68, 0.15)", border: "1px solid #ef4444", color: "#fca5a5", padding: "12px 16px", borderRadius: "8px", marginBottom: "20px", fontSize: "0.9rem" }}>
          {apiError}
        </div>
      )}

      {/* KPI Cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "16px", marginBottom: "24px" }}>
        <div style={cardStyle}>
          <div style={cardHeader}><Wind size={18} color="#38bdf8" /> Latest PM2.5</div>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <span style={kpiValue}>{prediction ? `${prediction.latest_pm25} µg/m³` : "—"}</span>
            {prediction?.latest_category && (
              <span style={{ background: prediction.latest_category.color, color: "#0f172a", fontWeight: 700, fontSize: "0.75rem", padding: "2px 8px", borderRadius: "999px" }}>
                {prediction.latest_category.category}
              </span>
            )}
          </div>
        </div>
        <div style={cardStyle}>
          <div style={cardHeader}><Cpu size={18} color="#a78bfa" /> Copernicus CAMS (1h / 6h / 24h)</div>
          <div style={kpiValue}>
            {prediction?.forecasts
              ? `${prediction.forecasts["1h"]} / ${prediction.forecasts["6h"]} / ${prediction.forecasts["24h"]}`
              : "—"}
          </div>
        </div>
        <div style={cardStyle}>
          <div style={cardHeader}><Activity size={18} color="#34d399" /> City Mean PM2.5</div>
          <div style={kpiValue}>{currentSummary ? `${currentSummary.avg_pm25} µg/m³` : "—"}</div>
        </div>
        <div style={cardStyle}>
          <div style={cardHeader}><AlertTriangle size={18} color="#fbbf24" /> Recent Anomalies</div>
          <div style={kpiValue}>{anomalies.length}</div>
        </div>
      </div>

      {/* Latest Multi-Pollutant Readings */}
      {latestPollutants.length > 0 && (
        <div style={{ ...cardStyle, marginBottom: "24px" }}>
          <h2 style={sectionTitle}>Latest Observed Pollutants (OpenAQ v3)</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: "12px" }}>
            {latestPollutants.map((item) => {
              const label = POLLUTANT_OPTIONS.find((p) => p.key === item.pollutant)?.label || item.pollutant.toUpperCase();
              return (
                <div
                  key={item.pollutant}
                  onClick={() => setSelectedPollutant(item.pollutant)}
                  style={{
                    background: selectedPollutant === item.pollutant ? "rgba(56, 189, 248, 0.15)" : "#0f172a",
                    border: `1px solid ${selectedPollutant === item.pollutant ? "#38bdf8" : "#334155"}`,
                    borderRadius: "8px",
                    padding: "10px 12px",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: "0.75rem", color: "#94a3b8" }}>{label}</div>
                  <div style={{ fontSize: "1.1rem", fontWeight: 700, color: "#f8fafc" }}>
                    {item.value} <span style={{ fontSize: "0.75rem", fontWeight: 400, color: "#94a3b8" }}>{item.unit}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Main Grid: Trend Chart + Hotspot Map */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(400px, 1fr))", gap: "20px", marginBottom: "24px" }}>
        <div style={cardStyle}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px", gap: "8px" }}>
            <h2 style={{ ...sectionTitle, margin: 0 }}>Hourly {activePollutantLabel} Trend</h2>
            <select
              value={selectedPollutant}
              onChange={(e) => setSelectedPollutant(e.target.value)}
              style={{
                background: "#0f172a",
                color: "#f8fafc",
                border: "1px solid #334155",
                borderRadius: "6px",
                padding: "4px 8px",
                fontSize: "0.85rem",
              }}
            >
              {POLLUTANT_OPTIONS.map((opt) => (
                <option key={opt.key} value={opt.key}>{opt.label}</option>
              ))}
            </select>
          </div>
          <div style={{ width: "100%", height: "300px" }}>
            <ResponsiveContainer>
              <AreaChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="time" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
                <Area type="monotone" dataKey="avg_value" stroke="#38bdf8" fill="#0284c7" fillOpacity={0.3} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div style={cardStyle}>
          <h2 style={sectionTitle}><MapPin size={16} style={{ display: "inline", marginRight: 6 }} />DBSCAN Pollution Hotspots ({hotspots.length} Stations)</h2>
          <div style={{ height: "300px", borderRadius: "8px", overflow: "hidden" }}>
            <MapContainer center={[21.5, 78.0]} zoom={5} style={{ height: "100%", width: "100%" }}>
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              {hotspots.map((st) => {
                const isSelected = st.location_id === selectedLoc;
                return (
                  <CircleMarker
                    key={st.station_id}
                    center={[st.lat, st.lon]}
                    radius={isSelected ? 9 : 6}
                    pathOptions={{ color: st.color, fillColor: st.color, fillOpacity: 0.85 }}
                  >
                    <Popup>
                      <strong>{st.name}</strong><br />
                      Avg PM2.5: {st.avg_pm25} µg/m³ ({st.category})<br />
                      DBSCAN Cluster: {st.cluster_id}
                    </Popup>
                  </CircleMarker>
                );
              })}
            </MapContainer>
          </div>
        </div>
      </div>

      {/* Bottom Grid: City Comparison + Anomalies + Model Metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(340px, 1fr))", gap: "20px" }}>
        <div style={cardStyle}>
          <h2 style={sectionTitle}>City Mean PM2.5 Comparison</h2>
          <div style={{ width: "100%", height: "230px" }}>
            <ResponsiveContainer>
              <BarChart data={summary}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="city" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
                <Bar dataKey="avg_pm25" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div style={cardStyle}>
          <h2 style={sectionTitle}>Detected Pollution Anomalies (Isolation Forest)</h2>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #334155", textAlign: "left", color: "#94a3b8" }}>
                <th style={{ padding: "8px" }}>Timestamp (UTC)</th>
                <th style={{ padding: "8px" }}>Observed</th>
                <th style={{ padding: "8px" }}>Severity</th>
              </tr>
            </thead>
            <tbody>
              {anomalies.slice(0, 5).map((a, idx) => (
                <tr key={idx} style={{ borderBottom: "1px solid #1e293b" }}>
                  <td style={{ padding: "8px" }}>{new Date(a.timestamp).toLocaleString()}</td>
                  <td style={{ padding: "8px" }}>{a.observed_value} µg/m³</td>
                  <td style={{ padding: "8px", color: a.severity === "high" ? "#f87171" : "#fbbf24" }}>{a.severity}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div style={cardStyle}>
          <h2 style={sectionTitle}>All-Cities Copernicus CAMS Forecast (1h / 6h / 24h)</h2>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #334155", textAlign: "left", color: "#94a3b8" }}>
                <th style={{ padding: "8px" }}>City</th>
                <th style={{ padding: "8px" }}>1h</th>
                <th style={{ padding: "8px" }}>6h</th>
                <th style={{ padding: "8px" }}>24h</th>
              </tr>
            </thead>
            <tbody>
              {allPredictions.map((p) => (
                <tr key={p.location_id} style={{ borderBottom: "1px solid #1e293b" }}>
                  <td style={{ padding: "8px", fontWeight: 600 }}>{p.city}</td>
                  <td style={{ padding: "8px" }}>{p.forecasts ? `${p.forecasts["1h"]} µg/m³` : "—"}</td>
                  <td style={{ padding: "8px" }}>{p.forecasts ? `${p.forecasts["6h"]} µg/m³` : "—"}</td>
                  <td style={{ padding: "8px" }}>{p.forecasts ? `${p.forecasts["24h"]} µg/m³` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

const cardStyle = {
  background: "#1e293b",
  border: "1px solid #334155",
  borderRadius: "12px",
  padding: "16px",
};

const cardHeader = {
  display: "flex",
  alignItems: "center",
  gap: "8px",
  fontSize: "0.85rem",
  color: "#94a3b8",
  marginBottom: "8px",
};

const kpiValue = {
  fontSize: "1.35rem",
  fontWeight: 700,
  color: "#f8fafc",
};

const sectionTitle = {
  fontSize: "1rem",
  fontWeight: 600,
  margin: "0 0 12px 0",
  color: "#f1f5f9",
};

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
import {
  Activity,
  AlertTriangle,
  Cpu,
  Globe,
  Layers,
  MapPin,
  Search,
  Wind,
} from "lucide-react";

const API_BASE = "http://localhost:8000/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [locations, setLocations] = useState([]);
  const [selectedLoc, setSelectedLoc] = useState("LOC003");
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
    setApiError(null);
    try {
      const res = await fetch(
        `${API_BASE}/locations/add?name=${encodeURIComponent(cityQuery.trim())}`,
        { method: "POST" }
      );
      if (!res.ok) throw new Error(`City '${cityQuery}' not found.`);
      const data = await res.json();
      setLocations((prev) =>
        prev.some((l) => l._id === data.location._id) ? prev : [...prev, data.location]
      );
      setAllPredictions((prev) => [
        data.forecast,
        ...prev.filter((p) => p.location_id !== data.location._id),
      ]);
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
        setApiError(
          "Cannot connect to EcoTrack API (http://localhost:8000). Run .\\start_ecotrack.ps1 or start Docker MongoDB + FastAPI."
        );
      });
  }, []);

  useEffect(() => {
    if (!selectedLoc) return;
    Promise.all([
      fetch(`${API_BASE}/pollution/trends/${selectedLoc}?limit=168`).then((r) => r.json()),
      fetch(`${API_BASE}/anomalies?location_id=${selectedLoc}&limit=20`).then((r) => r.json()),
      fetch(`${API_BASE}/predict/${selectedLoc}`, { method: "POST" }).then((r) => r.json()),
    ])
      .then(([tr, anom, pred]) => {
        setTrends(
          Array.isArray(tr)
            ? tr.map((d) => ({
                ...d,
                time: new Date(d.timestamp).toLocaleString([], {
                  month: "short",
                  day: "numeric",
                  hour: "2-digit",
                }),
              }))
            : []
        );
        setAnomalies(Array.isArray(anom) ? anom : []);
        setPrediction(pred);
      })
      .catch(console.error);
  }, [selectedLoc]);

  const currentSummary = summary.find((s) => s._id === selectedLoc);
  const currentLocObj = locations.find((l) => l._id === selectedLoc);

  return (
    <div style={pageStyle}>
      {/* Top Navbar */}
      <header style={headerStyle}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <Globe size={26} color="#38bdf8" />
            <h1 style={titleStyle}>EcoTrack</h1>
            <span style={badgeStyle}>v2.0 · Copernicus CAMS</span>
          </div>
          <p style={{ margin: "4px 0 8px", color: "#94a3b8", fontSize: "0.85rem" }}>
            Geo-Temporal Environmental Intelligence &amp; Air Quality Forecasting
          </p>
          <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
            {["OpenAQ v3", "NASA POWER", "Open-Meteo ERA5", "Copernicus CAMS 0.4°"].map((src) => (
              <span key={src} style={pillStyle}>● {src}</span>
            ))}
          </div>
        </div>

        {/* City Search + Selector */}
        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          <form onSubmit={handleAddCity} style={{ display: "flex", gap: "6px" }}>
            <div style={{ position: "relative" }}>
              <Search size={15} color="#94a3b8" style={{ position: "absolute", left: 10, top: 11 }} />
              <input
                type="text"
                placeholder="Search any city (e.g. Pune)..."
                value={cityQuery}
                onChange={(e) => setCityQuery(e.target.value)}
                style={inputStyle}
              />
            </div>
            <button type="submit" disabled={addingCity} style={buttonStyle}>
              {addingCity ? "Adding..." : "Add & Forecast"}
            </button>
          </form>

          <select
            value={selectedLoc}
            onChange={(e) => setSelectedLoc(e.target.value)}
            style={selectStyle}
          >
            {locations.map((loc) => (
              <option key={loc._id} value={loc._id}>
                {loc.name}{loc.state ? `, ${loc.state}` : ""}
              </option>
            ))}
          </select>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav style={navStyle}>
        {[
          { id: "overview", label: "Overview & Forecast", icon: <Activity size={16} /> },
          { id: "map", label: `Hotspots Map (${hotspots.length})`, icon: <MapPin size={16} /> },
          { id: "analytics", label: "All Cities & Anomalies", icon: <Layers size={16} /> },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              ...tabBtnStyle,
              background: activeTab === tab.id ? "#0284c7" : "#1e293b",
              color: activeTab === tab.id ? "#ffffff" : "#94a3b8",
              borderColor: activeTab === tab.id ? "#38bdf8" : "#334155",
            }}
          >
            {tab.icon} {tab.label}
          </button>
        ))}
      </nav>

      {apiError && <div style={errorBannerStyle}>{apiError}</div>}

      {/* TAB 1: OVERVIEW */}
      {activeTab === "overview" && (
        <>
          <div style={kpiGridStyle}>
            <div style={cardStyle}>
              <div style={cardHeader}><Wind size={17} color="#38bdf8" /> Latest PM2.5 ({currentLocObj?.name || selectedLoc})</div>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <span style={kpiValue}>{prediction?.latest_pm25 != null ? `${prediction.latest_pm25} µg/m³` : "—"}</span>
                {prediction?.latest_category && (
                  <span style={{ background: prediction.latest_category.color, color: "#0f172a", fontWeight: 700, fontSize: "0.75rem", padding: "3px 10px", borderRadius: "999px" }}>
                    {prediction.latest_category.category}
                  </span>
                )}
              </div>
            </div>

            <div style={cardStyle}>
              <div style={cardHeader}><Cpu size={17} color="#a78bfa" /> Copernicus CAMS (1h / 6h / 24h)</div>
              <div style={kpiValue}>
                {prediction?.forecasts
                  ? `${prediction.forecasts["1h"]} / ${prediction.forecasts["6h"]} / ${prediction.forecasts["24h"]} µg/m³`
                  : "—"}
              </div>
              <div style={{ fontSize: "0.75rem", color: "#64748b", marginTop: "4px" }}>
                Operational 0.4° Global Forecast
              </div>
            </div>

            <div style={cardStyle}>
              <div style={cardHeader}><Activity size={17} color="#34d399" /> Historical Mean / Max</div>
              <div style={kpiValue}>
                {currentSummary ? `${currentSummary.avg_pm25} / ${currentSummary.max_pm25} µg/m³` : "No station history"}
              </div>
              <div style={{ fontSize: "0.75rem", color: "#64748b", marginTop: "4px" }}>
                {currentSummary ? `${currentSummary.total_readings.toLocaleString()} OpenAQ readings` : "CAMS forecast active"}
              </div>
            </div>

            <div style={cardStyle}>
              <div style={cardHeader}><AlertTriangle size={17} color="#fbbf24" /> Detected Anomalies</div>
              <div style={kpiValue}>{anomalies.length}</div>
              <div style={{ fontSize: "0.75rem", color: "#64748b", marginTop: "4px" }}>
                Isolation Forest (contamination=2%)
              </div>
            </div>
          </div>

          <div style={cardStyle}>
            <h2 style={sectionTitle}>Hourly PM2.5 Concentration Trend — {currentLocObj?.name || selectedLoc}</h2>
            {trends.length > 0 ? (
              <div style={{ width: "100%", height: "340px" }}>
                <ResponsiveContainer>
                  <AreaChart data={trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="time" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                    <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }} />
                    <Area type="monotone" dataKey="avg_pm25" stroke="#38bdf8" fill="#0284c7" fillOpacity={0.3} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p style={{ color: "#94a3b8", padding: "20px 0" }}>
                No historical OpenAQ station readings for this city; live Copernicus CAMS forecast is active above.
              </p>
            )}
          </div>
        </>
      )}

      {/* TAB 2: HOTSPOTS MAP */}
      {activeTab === "map" && (
        <div style={cardStyle}>
          <h2 style={sectionTitle}>DBSCAN Pollution Hotspots ({hotspots.length} Monitoring Stations)</h2>
          <div style={{ height: "480px", borderRadius: "10px", overflow: "hidden" }}>
            <MapContainer center={[21.5, 78.0]} zoom={5} style={{ height: "100%", width: "100%" }}>
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              {hotspots.map((st) => (
                <CircleMarker
                  key={st.station_id}
                  center={[st.lat, st.lon]}
                  radius={st.location_id === selectedLoc ? 10 : 7}
                  pathOptions={{ color: st.color, fillColor: st.color, fillOpacity: 0.85 }}
                >
                  <Popup>
                    <strong>{st.name}</strong><br />
                    Avg PM2.5: {st.avg_pm25} µg/m³ ({st.category})<br />
                    Max PM2.5: {st.max_pm25} µg/m³<br />
                    DBSCAN Cluster: {st.cluster_id}
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        </div>
      )}

      {/* TAB 3: ALL CITIES & ANOMALIES */}
      {activeTab === "analytics" && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(380px, 1fr))", gap: "20px" }}>
          <div style={cardStyle}>
            <h2 style={sectionTitle}>City Mean PM2.5 Comparison</h2>
            <div style={{ width: "100%", height: "260px" }}>
              <ResponsiveContainer>
                <BarChart data={summary}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis dataKey="city" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} />
                  <Bar dataKey="avg_pm25" fill="#38bdf8" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div style={cardStyle}>
            <h2 style={sectionTitle}>All-Cities Copernicus CAMS Forecast (1h / 6h / 24h)</h2>
            <div style={{ overflowX: "auto" }}>
              <table style={tableStyle}>
                <thead>
                  <tr style={thRowStyle}>
                    <th style={cellPad}>City</th>
                    <th style={cellPad}>1h</th>
                    <th style={cellPad}>6h</th>
                    <th style={cellPad}>24h</th>
                  </tr>
                </thead>
                <tbody>
                  {allPredictions.map((p) => (
                    <tr key={p.location_id} style={{ borderBottom: "1px solid #1e293b" }}>
                      <td style={{ ...cellPad, fontWeight: 600 }}>{p.city || p.location_id}</td>
                      <td style={cellPad}>{p.forecasts ? `${p.forecasts["1h"]} µg/m³` : "—"}</td>
                      <td style={cellPad}>{p.forecasts ? `${p.forecasts["6h"]} µg/m³` : "—"}</td>
                      <td style={cellPad}>{p.forecasts ? `${p.forecasts["24h"]} µg/m³` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div style={{ ...cardStyle, gridColumn: "1 / -1" }}>
            <h2 style={sectionTitle}>Detected Pollution Anomalies — {currentLocObj?.name || selectedLoc}</h2>
            <div style={{ overflowX: "auto" }}>
              <table style={tableStyle}>
                <thead>
                  <tr style={thRowStyle}>
                    <th style={cellPad}>Timestamp (UTC)</th>
                    <th style={cellPad}>Station</th>
                    <th style={cellPad}>Observed PM2.5</th>
                    <th style={cellPad}>Expected Range</th>
                    <th style={cellPad}>Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {anomalies.slice(0, 10).map((a, idx) => (
                    <tr key={idx} style={{ borderBottom: "1px solid #1e293b" }}>
                      <td style={cellPad}>{new Date(a.timestamp).toLocaleString()}</td>
                      <td style={cellPad}>{a.station_id}</td>
                      <td style={{ ...cellPad, fontWeight: 600 }}>{a.observed_value} µg/m³</td>
                      <td style={cellPad}>
                        {a.expected_range ? `${a.expected_range.lower} – ${a.expected_range.upper} µg/m³` : "—"}
                      </td>
                      <td style={{ ...cellPad, color: a.severity === "high" ? "#f87171" : "#fbbf24", fontWeight: 600 }}>
                        {a.severity}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const pageStyle = {
  minHeight: "100vh",
  background: "radial-gradient(circle at top right, #1e293b 0%, #0f172a 55%)",
  color: "#e2e8f0",
  padding: "24px 32px",
  fontFamily: "Inter, system-ui, sans-serif",
};

const headerStyle = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
  marginBottom: "20px",
  flexWrap: "wrap",
  gap: "16px",
};

const titleStyle = {
  fontSize: "1.85rem",
  fontWeight: 800,
  margin: 0,
  background: "linear-gradient(90deg, #38bdf8, #818cf8)",
  WebkitBackgroundClip: "text",
  WebkitTextFillColor: "transparent",
};

const badgeStyle = {
  fontSize: "0.72rem",
  padding: "3px 8px",
  borderRadius: "6px",
  background: "#1e293b",
  border: "1px solid #334155",
  color: "#cbd5e1",
};

const pillStyle = {
  fontSize: "0.72rem",
  padding: "3px 10px",
  borderRadius: "999px",
  background: "rgba(56, 189, 248, 0.12)",
  color: "#7dd3fc",
  border: "1px solid rgba(56, 189, 248, 0.25)",
};

const inputStyle = {
  background: "#1e293b",
  color: "#f8fafc",
  border: "1px solid #334155",
  borderRadius: "8px",
  padding: "8px 12px 8px 32px",
  fontSize: "0.9rem",
  width: "220px",
};

const buttonStyle = {
  background: "#0284c7",
  color: "#fff",
  border: "none",
  borderRadius: "8px",
  padding: "8px 14px",
  fontWeight: 600,
  cursor: "pointer",
};

const selectStyle = {
  background: "#1e293b",
  color: "#f8fafc",
  border: "1px solid #334155",
  borderRadius: "8px",
  padding: "8px 14px",
  fontSize: "0.9rem",
};

const navStyle = {
  display: "flex",
  gap: "10px",
  marginBottom: "22px",
  flexWrap: "wrap",
};

const tabBtnStyle = {
  display: "flex",
  alignItems: "center",
  gap: "8px",
  padding: "8px 16px",
  borderRadius: "8px",
  border: "1px solid",
  fontSize: "0.88rem",
  fontWeight: 600,
  cursor: "pointer",
};

const errorBannerStyle = {
  background: "rgba(239, 68, 68, 0.15)",
  border: "1px solid #ef4444",
  color: "#fca5a5",
  padding: "12px 16px",
  borderRadius: "8px",
  marginBottom: "20px",
  fontSize: "0.9rem",
};

const kpiGridStyle = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
  gap: "16px",
  marginBottom: "24px",
};

const cardStyle = {
  background: "rgba(30, 41, 59, 0.85)",
  backdropFilter: "blur(8px)",
  border: "1px solid #334155",
  borderRadius: "14px",
  padding: "18px",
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
  fontSize: "1.05rem",
  fontWeight: 600,
  margin: "0 0 14px 0",
  color: "#f1f5f9",
};

const tableStyle = { width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" };
const thRowStyle = { borderBottom: "1px solid #334155", textAlign: "left", color: "#94a3b8" };
const cellPad = { padding: "9px 10px" };

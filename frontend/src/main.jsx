import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000";
const AREA_COLORS = {
  Residential: "#17a673",
  Commercial: "#4677d9",
  Industrial: "#dc6a42",
  Agriculture: "#c6a037",
};
const DEFAULT_CITIES = ["Mumbai", "Pune", "Nagpur", "Nashik"];

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [theme, setTheme] = useState(() => localStorage.getItem("grid-theme") || "light");
  const [selectedCity, setSelectedCity] = useState("Mumbai");
  const [selectedHour, setSelectedHour] = useState(new Date().getHours());
  const dashboard = useApiData(
    `/api/dashboard?city=${encodeURIComponent(selectedCity)}&hour=${selectedHour}`,
    30000
  );
  const analytics = useApiData(`/api/analytics?city=${encodeURIComponent(selectedCity)}`, 60000);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("grid-theme", theme);
  }, [theme]);

  const cities = dashboard.data?.cities || analytics.data?.cities || DEFAULT_CITIES;

  return (
    <main className="app-shell">
      <Navbar
        activePage={activePage}
        setActivePage={setActivePage}
        theme={theme}
        setTheme={setTheme}
        city={selectedCity}
        setCity={setSelectedCity}
        cities={cities}
        hour={selectedHour}
        setHour={setSelectedHour}
      />

      {activePage === "dashboard" ? (
        <DashboardView state={dashboard} />
      ) : (
        <AnalyticsView state={analytics} />
      )}
    </main>
  );
}

function useApiData(path, refreshMs) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });

  useEffect(() => {
    let isActive = true;
    let timeoutId;
    const controller = new AbortController();

    const load = () => {
      setState((current) => ({ ...current, loading: !current.data, error: "" }));

      fetch(`${API_BASE}${path}`, { signal: controller.signal })
        .then((response) => {
          if (!response.ok) throw new Error("Unable to load smart grid data");
          return response.json();
        })
        .then((payload) => {
          if (isActive) setState({ data: payload, loading: false, error: "" });
        })
        .catch((err) => {
          if (err.name !== "AbortError" && isActive) {
            setState((current) => ({ ...current, loading: false, error: err.message }));
          }
        })
        .finally(() => {
          if (isActive) timeoutId = window.setTimeout(load, refreshMs);
        });
    };

    load();

    return () => {
      isActive = false;
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, [path, refreshMs]);

  return state;
}

function Navbar({ activePage, setActivePage, theme, setTheme, city, setCity, cities, hour, setHour }) {
  return (
    <nav className="navbar">
      <div className="brand-block">
        <span className="brand-mark">SG</span>
        
        <div>
          <strong>Smart Grid Scheduler</strong>
          <small>Electricity demand operations</small>
        </div>
      </div>

      <div className="nav-actions">
        <div className="tabs" role="tablist" aria-label="Application pages">
          <button className={activePage === "dashboard" ? "active" : ""} onClick={() => setActivePage("dashboard")}>
            Dashboard
          </button>
          <button className={activePage === "analytics" ? "active" : ""} onClick={() => setActivePage("analytics")}>
            Analytics
          </button>
        </div>

        <label className="city-picker">
          City
          <select value={city} onChange={(event) => setCity(event.target.value)}>
            {cities.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>

        <label className="hour-picker">
          Hour
          <div className="hour-control">
            <input
              type="range"
              min="0"
              max="23"
              value={hour}
              onChange={(event) => setHour(Number(event.target.value))}
            />
            <strong>{String(hour).padStart(2, "0")}:00</strong>
          </div>
        </label>

        <button className="theme-toggle" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
          {theme === "dark" ? "Light" : "Dark"} mode
        </button>
      </div>
    </nav>
  );
}

function DashboardView({ state }) {
  const data = state.data;
  const totalDemand = useMemo(() => {
    return data?.predictions?.reduce((sum, item) => sum + item.demand, 0) ?? 0;
  }, [data]);

  const peakPrediction = useMemo(() => {
    return data?.predictions?.reduce((peak, item) => (item.demand > peak.demand ? item : peak), {
      area: "-",
      demand: 0,
    });
  }, [data]);

  return (
    <>
      <Header
        eyebrow="Hour-wise demand monitor"
        title="Grid Demand Control Center"
        subtitle="Change the city or hour to reload predictions, scheduling recommendation, and historical comparison for that exact operating window."
        chip={data ? `${data.modelType} | ${String(data.inputs.hour).padStart(2, "0")}:00 | ${data.currentDate}` : "Waiting for API"}
      />

      <StatusBanner state={state} />

      {data && (
        <>
          <section className="metrics-grid">
            <Metric title="Predicted Load" value={`${totalDemand.toFixed(2)} MW`} detail={`Total at ${String(data.inputs.hour).padStart(2, "0")}:00`} />
            <Metric title="Peak Demand Area" value={peakPrediction.area} detail={`${peakPrediction.demand.toFixed(2)} MW at selected hour`} />
            <Metric
              title="Recommended Shift"
              value={`${data.recommendation.shiftAmount.toFixed(2)} MW`}
              detail={`${data.recommendation.lowestArea} to ${data.recommendation.highestArea}`}
            />
          </section>

          <section className="dashboard-grid">
            <Panel title="Predicted Demand by Selected Hour" subtitle={`${data.inputs.city} at ${String(data.inputs.hour).padStart(2, "0")}:00`}>
              <PredictionCards predictions={data.predictions} totalDemand={totalDemand} />
            </Panel>
            <Panel title="Scheduling Action" subtitle="Load balancing recommendation">
              <Recommendation recommendation={data.recommendation} predictions={data.predictions} />
            </Panel>
            <Panel title="Historical Area Pattern" subtitle={`Average hourly demand for ${data.inputs.city}; selected hour is highlighted`} wide>
              <LineChart
                rows={data.historicalDemand}
                areas={data.areas}
                currentHour={data.inputs.hour}
                selectedHourHistory={data.selectedHourHistory}
              />
            </Panel>
          </section>
        </>
      )}
    </>
  );
}

function AnalyticsView({ state }) {
  const data = state.data;
  const bestShiftWindow = data?.summary?.highestDay;

  return (
    <>
      <Header
        eyebrow="Seven-day analytics"
        title="Demand Forecast and Scheduling Outlook"
        subtitle="Use the next seven days of predicted load to plan generation, maintenance, and load balancing windows."
        chip={data ? `${data.modelType} | Updated ${data.currentTime} | ${data.city}` : "Waiting for API"}
      />

      <StatusBanner state={state} />

      {data && (
        <>
          <section className="metrics-grid">
            <Metric title="7-Day Demand" value={`${data.summary.sevenDayDemand.toFixed(0)} MW`} detail="Total predicted hourly demand" />
            <Metric title="Highest Demand Day" value={data.summary.highestDay.label} detail={`${data.summary.highestDay.totalDemand.toFixed(0)} MW`} />
            <Metric title="Lowest Demand Day" value={data.summary.lowestDay.label} detail={`${data.summary.lowestDay.totalDemand.toFixed(0)} MW`} />
          </section>

          <section className="dashboard-grid">
            <Panel title="Next 7 Days Demand" subtitle="Daily predicted demand totals" wide>
              <DailyForecastChart rows={data.dailyForecast} />
            </Panel>
            <Panel title="Planning Signal" subtitle="Scheduling priority">
              <div className="planning-card">
                <span>Highest load window</span>
                <strong>{bestShiftWindow.label}</strong>
                <p>
                  Peak demand is expected near {String(bestShiftWindow.peakHour).padStart(2, "0")}:00 at{" "}
                  <b>{bestShiftWindow.peakDemand.toFixed(2)} MW</b>. Keep reserve capacity and load shifting ready for this window.
                </p>
              </div>
            </Panel>
            <Panel title="168-Hour Forecast Trend" subtitle="Predicted total load across the next week" wide>
              <HourlyForecastChart rows={data.hourlyForecast} />
            </Panel>
            <Panel title="Daily Operating Table" subtitle="Useful values for scheduling decisions" wide>
              <ForecastTable rows={data.dailyForecast} />
            </Panel>
          </section>
        </>
      )}
    </>
  );
}

function Header({ eyebrow, title, subtitle, chip }) {
  return (
    <section className="hero">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="hero-copy">{subtitle}</p>
      </div>
      <div className="live-chip">
        <span className="pulse" />
        {chip}
      </div>
    </section>
  );
}

function StatusBanner({ state }) {
  if (state.error) return <div className="state-banner error">{state.error}</div>;
  if (state.loading) return <div className="state-banner">Loading smart grid data...</div>;
  return null;
}

function Metric({ title, value, detail }) {
  return (
    <article className="metric">
      <span>{title}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}

function Panel({ title, subtitle, children, wide = false }) {
  return (
    <article className={`panel ${wide ? "panel-wide" : ""}`}>
      <div className="panel-heading">
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children}
    </article>
  );
}

function PredictionCards({ predictions, totalDemand }) {
  const max = Math.max(...predictions.map((item) => item.demand), 1);

  return (
    <div className="prediction-grid">
      {predictions.map((item) => {
        const share = (item.demand / totalDemand) * 100;
        return (
          <article className="prediction-card" key={item.area}>
            <div className="card-topline">
              <span className="legend-dot" style={{ background: AREA_COLORS[item.area] }} />
              <strong>{item.area}</strong>
            </div>
            <b>{item.demand.toFixed(2)} MW</b>
            <div className="bar-track">
              <span
                className="bar-fill"
                style={{
                  width: `${(item.demand / max) * 100}%`,
                  background: AREA_COLORS[item.area],
                }}
              />
            </div>
            <small>{share.toFixed(1)}% of current load</small>
          </article>
        );
      })}
    </div>
  );
}

function Recommendation({ recommendation, predictions }) {
  const from = predictions.find((item) => item.area === recommendation.lowestArea);
  const to = predictions.find((item) => item.area === recommendation.highestArea);

  return (
    <div className="recommendation-card">
      <div className="shift-route">
        <div>
          <span>From low load</span>
          <strong>{recommendation.lowestArea}</strong>
          <small>{from?.demand.toFixed(2)} MW</small>
        </div>
        <div className="route-arrow">to</div>
        <div>
          <span>Support peak load</span>
          <strong>{recommendation.highestArea}</strong>
          <small>{to?.demand.toFixed(2)} MW</small>
        </div>
      </div>
      <div className="shift-amount">
        <span>Recommended transfer</span>
        <strong>{recommendation.shiftAmount.toFixed(2)} MW</strong>
      </div>
      <p>
        Move controlled capacity from {recommendation.lowestArea} to {recommendation.highestArea} to reduce the demand gap and
        improve supply balance.
      </p>
    </div>
  );
}

function DailyForecastChart({ rows }) {
  const values = rows.map((row) => row.totalDemand);
  const max = Math.max(...values, 1);
  const min = Math.min(...values);
  const range = Math.max(max - min, 1);
  const peakDate = rows.reduce((peak, row) => (row.totalDemand > peak.totalDemand ? row : peak), rows[0])?.date;
  const lowDate = rows.reduce((low, row) => (row.totalDemand < low.totalDemand ? row : low), rows[0])?.date;

  return (
    <div className="daily-chart">
      {rows.map((row) => {
        const emphasisHeight = 34 + ((row.totalDemand - min) / range) * 66;
        const className = [
          "daily-column",
          row.date === peakDate ? "peak-day" : "",
          row.date === lowDate ? "low-day" : "",
        ].join(" ");

        return (
          <div className={className} key={row.date}>
            <div className="daily-bar-wrap">
              <span className="daily-bar" style={{ height: `${emphasisHeight}%` }} />
            </div>
            <strong>{row.totalDemand.toFixed(0)} MW</strong>
            <small>{row.label.split(",")[0]}</small>
            <em>{String(row.peakHour).padStart(2, "0")}:00 peak</em>
          </div>
        );
      })}
    </div>
  );
}

function HourlyForecastChart({ rows }) {
  return (
    <SimpleAreaChart
      rows={rows}
      valueKey="totalDemand"
      labelKey="label"
      markerIndex={-1}
      formatLabel={(label, index) => (index % 24 === 0 ? label.split(" ")[0] : "")}
      color="#4677d9"
    />
  );
}

function LineChart({ rows, areas, currentHour, selectedHourHistory }) {
  const width = 940;
  const height = 360;
  const padding = 46;
  const maxDemand = Math.max(...rows.map((row) => row.demand), 1);
  const xForHour = (hour) => padding + (hour / 23) * (width - padding * 2);
  const yForDemand = (demand) => height - padding - (demand / maxDemand) * (height - padding * 2);
  const selectedByArea = Object.fromEntries((selectedHourHistory || []).map((item) => [item.area, item]));

  return (
    <div className="history-chart-layout">
      <div className="chart-wrap">
        <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Historical demand line chart">
        {[0, 0.25, 0.5, 0.75, 1].map((step) => {
          const y = padding + step * (height - padding * 2);
          const label = Math.round(maxDemand * (1 - step));
          return (
            <g key={step}>
              <line x1={padding} y1={y} x2={width - padding} y2={y} className="grid-line" />
              <text x={padding - 10} y={y + 5} textAnchor="end" className="axis-label">
                {label}
              </text>
            </g>
          );
        })}
        {[0, 6, 12, 18, 23].map((hour) => (
          <g key={hour}>
            <line x1={xForHour(hour)} y1={padding} x2={xForHour(hour)} y2={height - padding} className="grid-line" />
            <text x={xForHour(hour)} y={height - 10} textAnchor="middle" className="axis-label">
              {String(hour).padStart(2, "0")}:00
            </text>
          </g>
        ))}
        <line
          x1={xForHour(currentHour)}
          y1={padding}
          x2={xForHour(currentHour)}
          y2={height - padding}
          className="current-line"
        />
        {areas.map((area) => {
          const areaRows = rows.filter((row) => row.area === area).sort((a, b) => a.Hour - b.Hour);
          const points = areaRows.map((row) => `${xForHour(row.Hour)},${yForDemand(row.demand)}`).join(" ");
          const selected = areaRows.find((row) => row.Hour === currentHour);
          return (
            <g key={area}>
              <polyline points={points} fill="none" stroke={AREA_COLORS[area]} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
              {selected && (
                <circle
                  cx={xForHour(currentHour)}
                  cy={yForDemand(selected.demand)}
                  r="6"
                  fill="var(--surface-strong)"
                  stroke={AREA_COLORS[area]}
                  strokeWidth="4"
                />
              )}
            </g>
          );
        })}
        </svg>
        <Legend items={areas} />
      </div>
      <div className="selected-hour-detail">
        {areas.map((area) => {
          const detail = selectedByArea[area];
          return (
            <article key={area}>
              <span className="legend-dot" style={{ background: AREA_COLORS[area] }} />
              <div>
                <strong>{area}</strong>
                <small>
                  Avg {detail?.averageDemand?.toFixed(2) || "-"} MW | Range {detail?.minDemand?.toFixed(2) || "-"}-
                  {detail?.maxDemand?.toFixed(2) || "-"} MW
                </small>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}

function SimpleAreaChart({ rows, valueKey, labelKey, markerIndex, formatLabel, color }) {
  const width = 940;
  const height = 310;
  const padding = 38;
  const max = Math.max(...rows.map((row) => row[valueKey]), 1);
  const xForIndex = (index) => padding + (index / Math.max(rows.length - 1, 1)) * (width - padding * 2);
  const yForValue = (value) => height - padding - (value / max) * (height - padding * 2);
  const points = rows.map((row, index) => `${xForIndex(index)},${yForValue(row[valueKey])}`).join(" ");
  const areaPoints = `${padding},${height - padding} ${points} ${xForIndex(rows.length - 1)},${height - padding}`;

  return (
    <div className="chart-wrap">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Demand forecast chart">
        {[0, 0.25, 0.5, 0.75, 1].map((step) => {
          const y = padding + step * (height - padding * 2);
          return <line key={step} x1={padding} y1={y} x2={width - padding} y2={y} className="grid-line" />;
        })}
        <polygon points={areaPoints} className="area-fill" style={{ fill: color }} />
        <polyline points={points} fill="none" stroke={color} strokeWidth="4" strokeLinejoin="round" strokeLinecap="round" />
        {markerIndex >= 0 && rows[markerIndex] && (
          <>
            <line x1={xForIndex(markerIndex)} y1={padding} x2={xForIndex(markerIndex)} y2={height - padding} className="current-line" />
            <circle cx={xForIndex(markerIndex)} cy={yForValue(rows[markerIndex][valueKey])} r="7" className="current-dot" />
          </>
        )}
        {rows.map((row, index) => {
          const label = formatLabel(row[labelKey], index);
          if (!label) return null;
          return (
            <text key={`${row[labelKey]}-${index}`} x={xForIndex(index)} y={height - 10} textAnchor="middle" className="axis-label">
              {label}
            </text>
          );
        })}
      </svg>
    </div>
  );
}

function Legend({ items }) {
  return (
    <div className="chart-legend">
      {items.map((area) => (
        <span key={area}>
          <i style={{ background: AREA_COLORS[area] }} />
          {area}
        </span>
      ))}
    </div>
  );
}

function ForecastTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Day</th>
            <th>Total Demand</th>
            <th>Avg Hourly</th>
            <th>Peak Hour</th>
            <th>Peak Demand</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.date}>
              <td>{row.label}</td>
              <td>{row.totalDemand.toFixed(2)} MW</td>
              <td>{row.averageHourlyDemand.toFixed(2)} MW</td>
              <td>{String(row.peakHour).padStart(2, "0")}:00</td>
              <td>{row.peakDemand.toFixed(2)} MW</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);

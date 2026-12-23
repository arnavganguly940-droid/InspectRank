import { useEffect, useState } from "react";

import {
  LayoutDashboard,
  ClipboardList,
  Users,
  Map,
  Bell,
  Search,
  ChevronRight,
  ShieldCheck,
  Activity,
  MapPin,
  CheckCircle,
  AlertTriangle,
  ArrowLeft,
  CalendarDays,
  RefreshCw,
  PlusCircle,
  X,
  History,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import "./App.css";

import {
  getDashboard,
  getInspectionPlan,
  generateInspectionPlan,
  recordInspection,
} from "./api";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const INSPECTOR_COLORS = [
  "#2563eb", "#e05252", "#16a085", "#9b59b6",
  "#e67e22", "#0891b2", "#db2777", "#65a30d",
  "#7c3aed", "#ca8a04", "#475569", "#0d9488",
];

function getInspectorColor(inspectorId) {
  if (!inspectorId) return "#888888";
  return INSPECTOR_COLORS[(inspectorId - 1) % INSPECTOR_COLORS.length];
}

function getTodayDate() {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [dashboard, setDashboard] = useState(null);
  const [inspectionPlan, setInspectionPlan] = useState(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");

  const [search, setSearch] = useState("");
  const [selectedInspector, setSelectedInspector] = useState(null);
  const [selectedZone, setSelectedZone] = useState("all");

  const [planId, setPlanId] = useState(3);
  const [planDate, setPlanDate] = useState("2026-12-24");

  // RECORD INSPECTION STATES

  const [selectedEstablishment, setSelectedEstablishment] = useState(null);
  const [inspectionDate, setInspectionDate] = useState(getTodayDate());
  const [inspectionType, setInspectionType] = useState("Routine");
  const [inspectionResult, setInspectionResult] = useState("Pass");
  const [violations, setViolations] = useState("");
  const [recording, setRecording] = useState(false);
  const [recordError, setRecordError] = useState("");

  // INSPECTION HISTORY STATES

  const [historyEstablishment, setHistoryEstablishment] = useState(null);
  const [historyData, setHistoryData] = useState(null);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");

  async function loadPlan(id) {
    const dashboardData = await getDashboard(id);
    const planData = await getInspectionPlan(id);

    setDashboard(dashboardData);
    setInspectionPlan(planData);
    setPlanId(id);
    setPlanDate(planData.plan_details.plan_date);
    setSelectedInspector(null);
    setSelectedZone("all");
    setSearch("");
  }

  useEffect(() => {
    async function loadInitialData() {
      try {
        await loadPlan(3);
      } catch (err) {
        setError("Unable to connect to the backend.");
      } finally {
        setLoading(false);
      }
    }

    loadInitialData();
  }, []);

  async function handleGeneratePlan() {
    if (!planDate) {
      setStatusMessage("Please select a planning date.");
      return;
    }

    try {
      setGenerating(true);
      setError("");
      setStatusMessage("Generating predictions and inspection plan...");

      const generatedData = await generateInspectionPlan(planDate);

      const newPlanId = generatedData.plan_details.plan_id;

      await loadPlan(newPlanId);

      setStatusMessage(
        `Inspection plan successfully generated for ${planDate}.`
      );
    } catch (err) {
      setStatusMessage("");
      setError(err.message || "Unable to generate inspection plan.");
    } finally {
      setGenerating(false);
    }
  }

  // OPEN RECORD INSPECTION FORM

  function openRecordForm(item) {
    setSelectedEstablishment(item);
    setInspectionDate(getTodayDate());
    setInspectionType("Routine");
    setInspectionResult("Pass");
    setViolations("");
    setRecordError("");
  }

  // CLOSE RECORD INSPECTION FORM

  function closeRecordForm() {
    if (recording) return;

    setSelectedEstablishment(null);
    setRecordError("");
  }

  // SUBMIT ACTUAL INSPECTION

  async function handleRecordInspection(e) {
    e.preventDefault();

    if (!selectedEstablishment) return;

    try {
      setRecording(true);
      setRecordError("");

      const inspectionData = {
        establishment_id: selectedEstablishment.establishment_id,
        inspection_date: inspectionDate,
        inspection_type: inspectionType,
        result: inspectionResult,
        violations: violations,
      };

      const response = await recordInspection(inspectionData);

      const establishmentName =
        selectedEstablishment.name ||
        selectedEstablishment.establishment_id;

      setSelectedEstablishment(null);

      // Refresh the plan to update the Recorded status.

      await loadPlan(planId);

      setStatusMessage(
        `Inspection successfully recorded for ${establishmentName}. Inspection ID: ${response.inspection_id}`
      );
    } catch (err) {
      setRecordError(
        err.message || "Unable to record inspection."
      );
    } finally {
      setRecording(false);
    }
  }

  // OPEN INSPECTION HISTORY

  async function openInspectionHistory(item) {
    setHistoryEstablishment(item);
    setHistoryData(null);
    setHistoryError("");
    setHistoryLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/establishments/${encodeURIComponent(
          item.establishment_id
        )}/inspection-history`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to retrieve inspection history."
        );
      }

      setHistoryData(data);
    } catch (err) {
      setHistoryError(
        err.message || "Unable to load inspection history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  // CLOSE HISTORY

  function closeInspectionHistory() {
    setHistoryEstablishment(null);
    setHistoryData(null);
    setHistoryError("");
  }

  if (loading) {
    return <div style={{ padding: "40px" }}>Loading InspectRank...</div>;
  }

  if (error && !dashboard) {
    return <div style={{ padding: "40px", color: "red" }}>{error}</div>;
  }

  if (!dashboard || !inspectionPlan) {
    return <div style={{ padding: "40px" }}>No data available.</div>;
  }

  const summary = dashboard.dashboard_summary;
  const inspectors = dashboard.inspectors || [];
  const establishments = inspectionPlan.establishments || [];

  const establishmentsWithCoordinates = establishments.filter(
    (item) =>
      item.latitude !== null &&
      item.longitude !== null &&
      item.latitude !== undefined &&
      item.longitude !== undefined &&
      Number.isFinite(Number(item.latitude)) &&
      Number.isFinite(Number(item.longitude))
  );

  const mapEstablishments =
    selectedZone === "all"
      ? establishmentsWithCoordinates
      : establishmentsWithCoordinates.filter(
          (item) => Number(item.zone_id) === Number(selectedZone)
        );

  const filteredEstablishments = establishments.filter((item) => {
    const name = item.name || "";
    const address = item.address || "";
    const id = item.establishment_id || "";

    return (
      name.toLowerCase().includes(search.toLowerCase()) ||
      address.toLowerCase().includes(search.toLowerCase()) ||
      id.toLowerCase().includes(search.toLowerCase())
    );
  });

  const chartData = inspectors.map((inspector) => ({
    name: inspector.inspector_name.replace("Inspector ", "I"),
    assigned: inspector.assigned_inspections,
    capacity: inspector.daily_capacity,
  }));

  function showOverview() {
    setSelectedInspector(null);
    setActivePage("Overview");
  }

  function showInspector(inspector) {
    setSelectedInspector(inspector);
  }

  const selectedSchedule = selectedInspector
    ? establishments.filter(
        (item) => item.inspector_id === selectedInspector.inspector_id
      )
    : [];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={23} />
          </div>
          <div>
            <h2>InspectRank</h2>
            <span>INTELLIGENT INSPECTION</span>
          </div>
        </div>

        <p className="menu-label">MAIN MENU</p>

        <button
          className={`nav-item ${activePage === "Overview" ? "active" : ""}`}
          onClick={showOverview}
        >
          <LayoutDashboard size={18} />
          Overview
        </button>

        <button
          className={`nav-item ${
            activePage === "Inspection Planner" ? "active" : ""
          }`}
          onClick={() => {
            setSelectedInspector(null);
            setActivePage("Inspection Planner");
          }}
        >
          <ClipboardList size={18} />
          Inspection Planner
        </button>

        <button
          className={`nav-item ${activePage === "Inspectors" ? "active" : ""}`}
          onClick={() => {
            setSelectedInspector(null);
            setActivePage("Inspectors");
          }}
        >
          <Users size={18} />
          Inspectors
        </button>

        <button
          className={`nav-item ${
            activePage === "Geographical Zones" ? "active" : ""
          }`}
          onClick={() => {
            setSelectedInspector(null);
            setActivePage("Geographical Zones");
          }}
        >
          <Map size={18} />
          Geographical Zones
        </button>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            System Operational
            <p>Connected to InspectRank API</p>
          </div>
          <div className="version">INSPECTRANK v1.0</div>
        </div>
      </aside>

      <main className="main">
        <div className="topbar">
          <div>
            <p className="breadcrumb">InspectRank / {activePage}</p>
            <h1>
              {selectedInspector
                ? selectedInspector.inspector_name
                : activePage}
            </h1>
          </div>

          <div className="top-actions">
            <button className="icon-button">
              <Bell size={18} />
            </button>

            <div className="profile">
              <div className="avatar">IR</div>
              <div>
                <strong>Administrator</strong>
                <span>Inspection Manager</span>
              </div>
            </div>
          </div>
        </div>

        {/* DYNAMIC PLAN GENERATOR */}

        <div className="panel" style={{ marginBottom: "24px" }}>
          <div className="panel-heading">
            <div>
              <h3>Inspection Plan Generator</h3>
              <p>Choose a date and generate a new inspection plan.</p>
            </div>
            <span className="badge">PLAN #{planId}</span>
          </div>

          <div
            style={{
              display: "flex",
              gap: "14px",
              alignItems: "center",
              flexWrap: "wrap",
              marginTop: "18px",
            }}
          >
            <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
              <CalendarDays size={19} color="#347ed7" />
              <input
                type="date"
                value={planDate}
                onChange={(e) => setPlanDate(e.target.value)}
                disabled={generating}
                style={{
                  padding: "11px",
                  border: "1px solid #dce3ec",
                  borderRadius: "8px",
                  fontSize: "14px",
                }}
              />
            </div>

            <button
              onClick={handleGeneratePlan}
              disabled={generating}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "9px",
                padding: "12px 20px",
                background: generating ? "#8baed8" : "#347ed7",
                color: "white",
                border: "none",
                borderRadius: "8px",
                cursor: generating ? "not-allowed" : "pointer",
                fontWeight: "600",
              }}
            >
              {generating ? (
                <RefreshCw size={17} />
              ) : (
                <ClipboardList size={17} />
              )}
              {generating ? "Generating..." : "Generate Inspection Plan"}
            </button>
          </div>

          {statusMessage && (
            <p style={{ marginTop: "14px", color: "#16845b" }}>
              <CheckCircle size={15} style={{ verticalAlign: "middle" }} />{" "}
              {statusMessage}
            </p>
          )}

          {error && (
            <p style={{ marginTop: "14px", color: "#d64545" }}>
              {error}
            </p>
          )}
        </div>

        {/* OVERVIEW */}

        {activePage === "Overview" && (
          <>
            <section className="welcome">
              <div>
                <p className="eyebrow">INSPECTION MANAGEMENT SYSTEM</p>
                <h2>Welcome to InspectRank</h2>
                <p>
                  AI-powered food safety inspection planning and allocation.
                </p>
              </div>

              <div className="date-box">
                <span>INSPECTION PLAN DATE</span>
                <strong>{inspectionPlan.plan_details.plan_date}</strong>
              </div>
            </section>

            <section className="stats-grid">
              <div className="stat-card">
                <div className="stat-top">
                  Total Inspections
                  <ClipboardList className="stat-icon" size={20} />
                </div>
                <h2>{summary.total_assigned_inspections}</h2>
                <p>Establishments selected</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  Active Inspectors
                  <Users className="stat-icon" size={20} />
                </div>
                <h2>{summary.total_inspectors}</h2>
                <p>Available inspectors</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  Total Capacity
                  <Activity className="stat-icon" size={20} />
                </div>
                <h2>{summary.total_capacity}</h2>
                <p>Daily inspection capacity</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  Remaining Capacity
                  <CheckCircle className="stat-icon" size={20} />
                </div>
                <h2>{summary.total_remaining_capacity}</h2>
                <p>Unused inspection slots</p>
              </div>
            </section>

            <section className="content-grid">
              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Inspector Workload</h3>
                    <p>Assigned inspections vs daily capacity</p>
                  </div>
                  <span className="badge">DATABASE DATA</span>
                </div>

                <div className="chart">
  <ResponsiveContainer width="100%" height={300}>
    <BarChart
      data={chartData}
      margin={{ top: 15, right: 15, left: 0, bottom: 5 }}
      barGap={8}
    >
      <CartesianGrid
        strokeDasharray="3 3"
        vertical={false}
        stroke="#e8edf4"
      />

      <XAxis
        dataKey="name"
        tick={{ fill: "#64748b", fontSize: 11 }}
        axisLine={{ stroke: "#dce3ec" }}
        tickLine={false}
      />

      <YAxis
        allowDecimals={false}
        tick={{ fill: "#64748b", fontSize: 11 }}
        axisLine={false}
        tickLine={false}
      />

      <Tooltip />

      <Bar
        dataKey="assigned"
        fill="#347ed7"
        name="Assigned Inspections"
        radius={[5, 5, 0, 0]}
        barSize={13}
      />

      <Bar
        dataKey="capacity"
        fill="#b9cce5"
        name="Daily Capacity"
        radius={[5, 5, 0, 0]}
        barSize={13}
      />
    </BarChart>
  </ResponsiveContainer>
</div>
              </div>

              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Inspection Capacity</h3>
                    <p>Overall resource utilization</p>
                  </div>
                  <span className="live-badge">Operational</span>
                </div>

                <div className="capacity-number">
                  <strong>{summary.total_assigned_inspections}</strong>
                  <span> / {summary.total_capacity}</span>
                </div>

                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{
                      width: `${
                        summary.total_capacity > 0
                          ? (summary.total_assigned_inspections /
                              summary.total_capacity) *
                            100
                          : 0
                      }%`,
                    }}
                  ></div>
                </div>

                <div className="capacity-details">
                  <div>
                    <span>Assigned</span>
                    <strong>{summary.total_assigned_inspections}</strong>
                  </div>
                  <div>
                    <span>Remaining</span>
                    <strong>{summary.total_remaining_capacity}</strong>
                  </div>
                </div>

                <div className="success-message">
                  <CheckCircle size={16} />
                  Inspection plan successfully generated.
                </div>
              </div>
            </section>

            <div className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Planning Overview</h3>
                  <p>Current inspection plan details</p>
                </div>
              </div>

              <div className="overview-grid">
                <div>
                  <span>Plan ID</span>
                  <strong>{inspectionPlan.plan_details.plan_id}</strong>
                </div>
                <div>
                  <span>Plan Date</span>
                  <strong>{inspectionPlan.plan_details.plan_date}</strong>
                </div>
                <div>
                  <span>Selected Establishments</span>
                  <strong>{inspectionPlan.total_selected}</strong>
                </div>
                <div>
                  <span>Planning Capacity</span>
                  <strong>
                    {inspectionPlan.plan_details.inspector_capacity}
                  </strong>
                </div>
              </div>
            </div>
          </>
        )}

        {/* INSPECTION PLANNER */}

        {activePage === "Inspection Planner" && (
          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Selected Establishments</h3>
                <p>
                  Priority-based inspection allocation ·{" "}
                  {establishments.length} establishments
                </p>
              </div>
              <span className="badge">
                {inspectionPlan.plan_details.plan_date}
              </span>
            </div>

            <div className="search-box">
              <Search size={17} color="#8793a5" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search establishment..."
              />
            </div>

            <div style={{ overflowX: "auto" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Establishment</th>
                    <th>Address</th>
                    <th>Failure Probability</th>
                    <th>Zone</th>
                    <th>Inspector</th>
                    <th>History</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredEstablishments.map((item) => (
                    <tr key={item.establishment_id}>
                      <td>#{item.priority_rank}</td>

                      <td>
                        <strong>{item.name || item.establishment_id}</strong>
                      </td>

                      <td>{item.address || "Unavailable"}</td>

                      <td>
                        <strong>
                          {(item.failure_probability * 100).toFixed(1)}%
                        </strong>
                      </td>

                      <td>{item.zone_id}</td>

                      <td>
                        {item.inspector_id
                          ? `Inspector ${String(item.inspector_id).padStart(2, "0")}`
                          : "Unassigned"}
                      </td>

                      <td>
                        <button
                          onClick={() => openInspectionHistory(item)}
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "5px",
                            padding: "8px 10px",
                            background: "#eef4ff",
                            color: "#2563eb",
                            border: "1px solid #dbeafe",
                            borderRadius: "6px",
                            cursor: "pointer",
                            whiteSpace: "nowrap",
                          }}
                        >
                          <History size={15} />
                          History
                        </button>
                      </td>

                      <td>
                        {item.is_recorded ? (
                          <span
                            style={{
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "5px",
                              color: "#16845b",
                              fontWeight: "600",
                              fontSize: "13px",
                              whiteSpace: "nowrap",
                            }}
                          >
                            <CheckCircle size={15} />
                            Recorded
                          </span>
                        ) : (
                          <button
                            onClick={() => openRecordForm(item)}
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "6px",
                              padding: "8px 11px",
                              background: "#347ed7",
                              color: "white",
                              border: "none",
                              borderRadius: "6px",
                              cursor: "pointer",
                              whiteSpace: "nowrap",
                            }}
                          >
                            <PlusCircle size={15} />
                            Record
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}

                  {filteredEstablishments.length === 0 && (
                    <tr>
                      <td colSpan="8">No establishments found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* INSPECTORS */}

        {activePage === "Inspectors" && (
          <>
            {selectedInspector ? (
              <>
                <button
                  onClick={() => setSelectedInspector(null)}
                  className="back-button"
                >
                  <ArrowLeft size={16} />
                  Back to all inspectors
                </button>

                <section className="stats-grid" style={{ marginTop: "20px" }}>
                  <div className="stat-card">
                    <div className="stat-top">Assigned Inspections</div>
                    <h2>{selectedInspector.assigned_inspections}</h2>
                    <p>For the selected plan</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Daily Capacity</div>
                    <h2>{selectedInspector.daily_capacity}</h2>
                    <p>Maximum daily workload</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Remaining Capacity</div>
                    <h2>{selectedInspector.remaining_capacity}</h2>
                    <p>Available slots</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Assigned Zone</div>
                    <h2>{selectedInspector.zone_id}</h2>
                    <p>Geographical cluster</p>
                  </div>
                </section>

                <div className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Inspection Schedule</h3>
                      <p>
                        Establishments assigned to{" "}
                        {selectedInspector.inspector_name}
                      </p>
                    </div>

                    <span className="badge">
                      {selectedSchedule.length} ASSIGNED
                    </span>
                  </div>

                  <div style={{ overflowX: "auto", marginTop: "22px" }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Rank</th>
                          <th>Establishment</th>
                          <th>Address</th>
                          <th>Failure Probability</th>
                        </tr>
                      </thead>

                      <tbody>
                        {selectedSchedule.map((item) => (
                          <tr key={item.establishment_id}>
                            <td>#{item.priority_rank}</td>
                            <td>
                              <strong>
                                {item.name || item.establishment_id}
                              </strong>
                            </td>
                            <td>{item.address || "Unavailable"}</td>
                            <td>
                              <strong>
                                {(item.failure_probability * 100).toFixed(1)}%
                              </strong>
                            </td>
                          </tr>
                        ))}

                        {selectedSchedule.length === 0 && (
                          <tr>
                            <td colSpan="4">No establishments assigned.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            ) : (
              <>
                <section className="stats-grid">
                  <div className="stat-card">
                    <div className="stat-top">Total Inspectors</div>
                    <h2>{summary.total_inspectors}</h2>
                    <p>Registered inspectors</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Total Assignments</div>
                    <h2>{summary.total_assigned_inspections}</h2>
                    <p>Inspections allocated</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Total Capacity</div>
                    <h2>{summary.total_capacity}</h2>
                    <p>Combined daily capacity</p>
                  </div>

                  <div className="stat-card">
                    <div className="stat-top">Available Slots</div>
                    <h2>{summary.total_remaining_capacity}</h2>
                    <p>Remaining capacity</p>
                  </div>
                </section>

                <div className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Inspector Directory</h3>
                      <p>
                        Select an inspector to view their individual schedule.
                      </p>
                    </div>
                    <span className="badge">12 INSPECTORS</span>
                  </div>

                  <div className="inspector-grid">
                    {inspectors.map((inspector) => {
                      const percentage =
                        inspector.daily_capacity > 0
                          ? (inspector.assigned_inspections /
                              inspector.daily_capacity) *
                            100
                          : 0;

                      const overloaded =
                        inspector.assigned_inspections >
                        inspector.daily_capacity;

                      return (
                        <div
                          key={inspector.inspector_id}
                          onClick={() => showInspector(inspector)}
                          className="inspector-card"
                        >
                          <div className="inspector-card-top">
                            <div className="inspector-avatar">
                              <Users size={19} />
                            </div>

                            <div>
                              <strong>{inspector.inspector_name}</strong>
                              <p>Inspector ID: {inspector.inspector_id}</p>
                            </div>

                            <ChevronRight size={17} />
                          </div>

                          <div className="inspector-info">
                            <div>
                              <p>Assigned Zone</p>
                              <strong>Zone {inspector.zone_id}</strong>
                            </div>

                            <div>
                              <p>Workload</p>
                              <strong>
                                {inspector.assigned_inspections} /{" "}
                                {inspector.daily_capacity}
                              </strong>
                            </div>
                          </div>

                          <div className="workload-track">
                            <div
                              style={{
                                width: `${Math.min(percentage, 100)}%`,
                                background: overloaded ? "#e05252" : "#347ed7",
                              }}
                            ></div>
                          </div>

                          <div className="inspector-footer">
                            <span className={overloaded ? "overloaded" : "ok"}>
                              {overloaded ? (
                                <AlertTriangle size={12} />
                              ) : (
                                <CheckCircle size={12} />
                              )}
                              {overloaded ? "Over capacity" : "Within capacity"}
                            </span>

                            <span>
                              {inspector.remaining_capacity} slots left
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </>
            )}
          </>
        )}

        {/* GEOGRAPHICAL MAP */}

        {activePage === "Geographical Zones" && (
          <>
            <section className="stats-grid">
              <div className="stat-card">
                <div className="stat-top">Total Zones</div>
                <h2>12</h2>
                <p>Operational geographical clusters</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">Mapped Establishments</div>
                <h2>{establishmentsWithCoordinates.length}</h2>
                <p>Selected establishments with coordinates</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">Inspectors</div>
                <h2>{inspectors.length}</h2>
                <p>Assigned to geographical zones</p>
              </div>

              <div className="stat-card">
                <div className="stat-top">Selected Inspections</div>
                <h2>{establishments.length}</h2>
                <p>Total planned inspections</p>
              </div>
            </section>

            <div className="panel map-panel">
              <div className="panel-heading">
                <div>
                  <h3>Chicago Inspection Map</h3>
                  <p>
                    Each marker represents an establishment selected for
                    inspection.
                  </p>
                </div>

                <span className="badge">INTERACTIVE MAP</span>
              </div>

              <div className="map-controls">
                <label htmlFor="zone-filter">
                  Filter by geographical zone:
                </label>

                <select
                  id="zone-filter"
                  value={selectedZone}
                  onChange={(e) => setSelectedZone(e.target.value)}
                >
                  <option value="all">All zones</option>

                  {Array.from({ length: 12 }, (_, index) => (
                    <option key={index} value={index}>
                      Zone {index}
                    </option>
                  ))}
                </select>

                <span>
                  Showing {mapEstablishments.length} mapped establishments
                </span>
              </div>

              <div className="map-container">
                {mapEstablishments.length > 0 ? (
                  <MapContainer
                    center={[41.8781, -87.6298]}
                    zoom={10}
                    scrollWheelZoom={true}
                    className="inspection-map"
                  >
                    <TileLayer
                      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />

                    {mapEstablishments.map((item) => (
                      <CircleMarker
                        key={item.establishment_id}
                        center={[
                          Number(item.latitude),
                          Number(item.longitude),
                        ]}
                        radius={7}
                        pathOptions={{
                          color: getInspectorColor(item.inspector_id),
                          fillColor: getInspectorColor(item.inspector_id),
                          fillOpacity: 0.85,
                          weight: 1,
                        }}
                      >
                        <Popup>
                          <div className="map-popup">
                            <strong>
                              {item.name || item.establishment_id}
                            </strong>

                            <p>{item.address || "Address unavailable"}</p>

                            <p>
                              Failure probability:{" "}
                              <strong>
                                {(item.failure_probability * 100).toFixed(1)}%
                              </strong>
                            </p>

                            <p>Zone: {item.zone_id}</p>

                            <p>
                              Inspector:{" "}
                              {item.inspector_id
                                ? `Inspector ${String(item.inspector_id).padStart(2, "0")}`
                                : "Unassigned"}
                            </p>
                          </div>
                        </Popup>
                      </CircleMarker>
                    ))}
                  </MapContainer>
                ) : (
                  <p className="no-map-data">
                    No establishments with valid coordinates found.
                  </p>
                )}
              </div>

              <div className="map-legend">
                <h4>Inspector Legend</h4>

                <div className="legend-items">
                  {inspectors.map((inspector) => (
                    <div key={inspector.inspector_id} className="legend-item">
                      <span
                        style={{
                          background: getInspectorColor(inspector.inspector_id),
                        }}
                      ></span>
                      {inspector.inspector_name}
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Geographical Zone Summary</h3>
                  <p>Inspection allocation across the 12 zones.</p>
                </div>
              </div>

              <div className="zone-grid">
                {Array.from({ length: 12 }, (_, index) => {
                  const zoneEstablishments = establishments.filter(
                    (item) => Number(item.zone_id) === index
                  );

                  const zoneInspectors = inspectors.filter(
                    (item) => Number(item.zone_id) === index
                  );

                  return (
                    <div className="zone-card" key={index}>
                      <MapPin size={19} color="#347ed7" />
                      <h3>Zone {index}</h3>
                      <p>{zoneEstablishments.length} planned inspections</p>
                      <p>
                        Inspector:{" "}
                        <strong>
                          {zoneInspectors[0]?.inspector_name || "Not assigned"}
                        </strong>
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </>
        )}

        <footer>
          <span>InspectRank · Intelligent Food Safety Planning</span>
          <span>Data connected to MySQL database</span>
        </footer>
      </main>

      {/* RECORD INSPECTION MODAL */}

      {selectedEstablishment && (
        <div
          onClick={closeRecordForm}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.55)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 2000,
            padding: "20px",
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: "white",
              borderRadius: "14px",
              padding: "28px",
              width: "100%",
              maxWidth: "520px",
              maxHeight: "90vh",
              overflowY: "auto",
              boxShadow: "0 20px 60px rgba(0,0,0,0.2)",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                marginBottom: "20px",
              }}
            >
              <div>
                <h2 style={{ margin: "0 0 7px", fontSize: "21px" }}>
                  Record Inspection
                </h2>

                <p style={{ margin: 0, color: "#64748b", fontSize: "14px" }}>
                  Enter the actual inspection outcome.
                </p>
              </div>

              <button
                type="button"
                onClick={closeRecordForm}
                disabled={recording}
                style={{
                  border: "none",
                  background: "transparent",
                  cursor: "pointer",
                  color: "#64748b",
                }}
              >
                <X size={22} />
              </button>
            </div>

            <div
              style={{
                background: "#f1f5f9",
                padding: "14px",
                borderRadius: "8px",
                marginBottom: "20px",
              }}
            >
              <strong style={{ display: "block", marginBottom: "5px" }}>
                {selectedEstablishment.name ||
                  selectedEstablishment.establishment_id}
              </strong>

              <span style={{ color: "#64748b", fontSize: "13px" }}>
                Establishment ID: {selectedEstablishment.establishment_id}
              </span>
            </div>

            <form onSubmit={handleRecordInspection}>
              <div style={{ marginBottom: "16px" }}>
                <label
                  htmlFor="inspection-date"
                  style={{
                    display: "block",
                    fontWeight: "600",
                    marginBottom: "7px",
                    fontSize: "14px",
                  }}
                >
                  Inspection Date
                </label>

                <input
                  id="inspection-date"
                  type="date"
                  value={inspectionDate}
                  max={getTodayDate()}
                  onChange={(e) => setInspectionDate(e.target.value)}
                  required
                  style={{
                    width: "100%",
                    padding: "11px",
                    border: "1px solid #dce3ec",
                    borderRadius: "8px",
                    boxSizing: "border-box",
                  }}
                />
              </div>

              <div style={{ marginBottom: "16px" }}>
                <label
                  htmlFor="inspection-type"
                  style={{
                    display: "block",
                    fontWeight: "600",
                    marginBottom: "7px",
                    fontSize: "14px",
                  }}
                >
                  Inspection Type
                </label>

                <select
                  id="inspection-type"
                  value={inspectionType}
                  onChange={(e) => setInspectionType(e.target.value)}
                  required
                  style={{
                    width: "100%",
                    padding: "11px",
                    border: "1px solid #dce3ec",
                    borderRadius: "8px",
                    background: "white",
                  }}
                >
                  <option value="Routine">Routine</option>
                  <option value="Canvass">Canvass</option>
                  <option value="Complaint">Complaint</option>
                  <option value="License">License</option>
                  <option value="Follow-up">Follow-up</option>
                </select>
              </div>

              <div style={{ marginBottom: "16px" }}>
                <label
                  htmlFor="inspection-result"
                  style={{
                    display: "block",
                    fontWeight: "600",
                    marginBottom: "7px",
                    fontSize: "14px",
                  }}
                >
                  Inspection Result
                </label>

                <select
                  id="inspection-result"
                  value={inspectionResult}
                  onChange={(e) => setInspectionResult(e.target.value)}
                  required
                  style={{
                    width: "100%",
                    padding: "11px",
                    border: "1px solid #dce3ec",
                    borderRadius: "8px",
                    background: "white",
                  }}
                >
                  <option value="Pass">Pass</option>
                  <option value="Pass w/ Conditions">
                    Pass w/ Conditions
                  </option>
                  <option value="Fail">Fail</option>
                </select>
              </div>

              <div style={{ marginBottom: "20px" }}>
                <label
                  htmlFor="inspection-violations"
                  style={{
                    display: "block",
                    fontWeight: "600",
                    marginBottom: "7px",
                    fontSize: "14px",
                  }}
                >
                  Violations / Observations
                </label>

                <textarea
                  id="inspection-violations"
                  value={violations}
                  onChange={(e) => setViolations(e.target.value)}
                  placeholder="Enter observed violations or inspection notes..."
                  rows={4}
                  style={{
                    width: "100%",
                    padding: "11px",
                    border: "1px solid #dce3ec",
                    borderRadius: "8px",
                    resize: "vertical",
                    boxSizing: "border-box",
                    fontFamily: "inherit",
                  }}
                />
              </div>

              {recordError && (
                <p
                  style={{
                    color: "#dc2626",
                    background: "#fef2f2",
                    padding: "11px",
                    borderRadius: "7px",
                    fontSize: "13px",
                  }}
                >
                  <AlertTriangle
                    size={15}
                    style={{ verticalAlign: "middle", marginRight: "6px" }}
                  />
                  {recordError}
                </p>
              )}

              <div style={{ display: "flex", gap: "10px" }}>
                <button
                  type="button"
                  onClick={closeRecordForm}
                  disabled={recording}
                  style={{
                    flex: 1,
                    padding: "12px",
                    border: "1px solid #dce3ec",
                    borderRadius: "8px",
                    background: "white",
                    cursor: "pointer",
                    fontWeight: "600",
                  }}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={recording}
                  style={{
                    flex: 1,
                    padding: "12px",
                    border: "none",
                    borderRadius: "8px",
                    background: recording ? "#8baed8" : "#347ed7",
                    color: "white",
                    cursor: recording ? "not-allowed" : "pointer",
                    fontWeight: "600",
                  }}
                >
                  {recording ? "Saving..." : "Save Inspection"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* INSPECTION HISTORY MODAL */}

      {historyEstablishment && (
        <div
          onClick={closeInspectionHistory}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.6)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 2100,
            padding: "20px",
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: "white",
              borderRadius: "14px",
              padding: "28px",
              width: "100%",
              maxWidth: "850px",
              maxHeight: "90vh",
              overflowY: "auto",
              boxShadow: "0 20px 60px rgba(0,0,0,0.2)",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                marginBottom: "20px",
              }}
            >
              <div>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "9px",
                    color: "#347ed7",
                    marginBottom: "8px",
                  }}
                >
                  <History size={20} />
                  <span style={{ fontWeight: "600", fontSize: "13px" }}>
                    ESTABLISHMENT RECORD
                  </span>
                </div>

                <h2 style={{ margin: "0 0 7px", fontSize: "22px" }}>
                  {historyEstablishment.name ||
                    historyEstablishment.establishment_id}
                </h2>

                <p style={{ margin: 0, color: "#64748b", fontSize: "13px" }}>
                  {historyEstablishment.address}
                </p>

                <p style={{ margin: "5px 0 0", color: "#64748b", fontSize: "12px" }}>
                  ID: {historyEstablishment.establishment_id}
                </p>
              </div>

              <button
                onClick={closeInspectionHistory}
                style={{
                  border: "none",
                  background: "transparent",
                  cursor: "pointer",
                  color: "#64748b",
                }}
              >
                <X size={22} />
              </button>
            </div>

            {historyLoading && (
              <div style={{ padding: "35px", textAlign: "center" }}>
                <RefreshCw
                  size={25}
                  style={{ animation: "spin 1s linear infinite" }}
                />
                <p>Loading inspection history...</p>
              </div>
            )}

            {historyError && (
              <div
                style={{
                  padding: "15px",
                  background: "#fef2f2",
                  color: "#dc2626",
                  borderRadius: "8px",
                }}
              >
                {historyError}
              </div>
            )}

            {historyData && (
              <>
                {/* HISTORY SUMMARY */}

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
                    gap: "12px",
                    marginBottom: "25px",
                  }}
                >
                  {[
                    {
                      label: "Total Inspections",
                      value: historyData.history_summary.total_inspections,
                    },
                    {
                      label: "Historical Records",
                      value: historyData.history_summary.imported_inspections,
                    },
                    {
                      label: "Manual Records",
                      value: historyData.history_summary.manual_inspections,
                    },
                  ].map((stat) => (
                    <div
                      key={stat.label}
                      style={{
                        background: "#f1f5f9",
                        padding: "16px",
                        borderRadius: "9px",
                      }}
                    >
                      <p
                        style={{
                          margin: "0 0 8px",
                          color: "#64748b",
                          fontSize: "12px",
                        }}
                      >
                        {stat.label}
                      </p>

                      <strong style={{ fontSize: "25px", color: "#1e293b" }}>
                        {stat.value}
                      </strong>
                    </div>
                  ))}
                </div>

                {/* HISTORY TABLE */}

                <div>
                  <h3 style={{ marginBottom: "15px", fontSize: "17px" }}>
                    Inspection Timeline
                  </h3>

                  {historyData.inspection_history.length === 0 ? (
                    <p style={{ color: "#64748b" }}>
                      No inspection history available.
                    </p>
                  ) : (
                    <div style={{ overflowX: "auto" }}>
                      <table
                        style={{
                          width: "100%",
                          borderCollapse: "collapse",
                          fontSize: "13px",
                          minWidth: "650px",
                        }}
                      >
                        <thead>
                          <tr style={{ background: "#f1f5f9" }}>
                            {[
                              "Date",
                              "Type",
                              "Result",
                              "Violations",
                              "Source",
                            ].map((heading) => (
                              <th
                                key={heading}
                                style={{
                                  padding: "13px 11px",
                                  textAlign: "left",
                                  color: "#475569",
                                  fontWeight: "600",
                                }}
                              >
                                {heading}
                              </th>
                            ))}
                          </tr>
                        </thead>

                        <tbody>
                          {historyData.inspection_history.map((inspection) => (
                            <tr
                              key={inspection.inspection_id}
                              style={{
                                borderBottom: "1px solid #e2e8f0",
                              }}
                            >
                              <td style={{ padding: "13px 11px" }}>
                                {inspection.inspection_date || "Unavailable"}
                              </td>

                              <td style={{ padding: "13px 11px" }}>
                                {inspection.inspection_type || "Not available"}
                              </td>

                              <td style={{ padding: "13px 11px" }}>
                                <span
                                  style={{
                                    display: "inline-block",
                                    padding: "5px 9px",
                                    borderRadius: "20px",
                                    fontWeight: "600",
                                    fontSize: "12px",
                                    background:
                                      inspection.result === "Fail"
                                        ? "#fee2e2"
                                        : inspection.result === "Pass"
                                        ? "#dcfce7"
                                        : "#fef3c7",
                                    color:
                                      inspection.result === "Fail"
                                        ? "#b91c1c"
                                        : inspection.result === "Pass"
                                        ? "#15803d"
                                        : "#92400e",
                                  }}
                                >
                                  {inspection.result || "Unknown"}
                                </span>
                              </td>

                              <td
                                style={{
                                  padding: "13px 11px",
                                  maxWidth: "220px",
                                  whiteSpace: "normal",
                                }}
                              >
                                {inspection.violations || "Not available"}
                              </td>

                              <td style={{ padding: "13px 11px" }}>
                                <span
                                  style={{
                                    padding: "5px 8px",
                                    borderRadius: "6px",
                                    background:
                                      inspection.source === "manual"
                                        ? "#dbeafe"
                                        : "#f1f5f9",
                                    color:
                                      inspection.source === "manual"
                                        ? "#1d4ed8"
                                        : "#475569",
                                    fontWeight: "600",
                                    fontSize: "11px",
                                  }}
                                >
                                  {inspection.source === "manual"
                                    ? "Manual"
                                    : "Imported"}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </>
            )}

            <div style={{ marginTop: "22px", textAlign: "right" }}>
              <button
                onClick={closeInspectionHistory}
                style={{
                  padding: "10px 20px",
                  border: "1px solid #dce3ec",
                  borderRadius: "8px",
                  background: "white",
                  cursor: "pointer",
                  fontWeight: "600",
                }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
import React, { useState, useEffect, useCallback } from 'react';
import {
  DollarSign,
  TrendingUp,
  PiggyBank,
  Percent,
  HeartPulse,
  Sparkles,
  AlertOctagon,
  Activity,
  Network,
  CheckCircle2,
  XCircle,
  Play,
  SlidersHorizontal,
  X
} from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { api } from '../services/api';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

const PIE_COLORS = ['#10b981', '#0284c7', '#f59e0b', '#8b5cf6', '#e11d48'];

export default function ExecutiveDashboardPage({
  selectedFacility = 'all',
  selectedRange = 30,
  onRunCostAgent,
  onRunOrchestration
}) {
  const [costCategory, setCostCategory] = useState('all');
  const [recStatus, setRecStatus] = useState('all');
  const [summaryData, setSummaryData] = useState(null);
  const [healthData, setHealthData] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [orchHistory, setOrchHistory] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);

  // Selected agents for partial orchestration
  const [selectedAgents, setSelectedAgents] = useState([
    'energy',
    'maintenance',
    'occupancy',
    'security',
    'cost_optimization'
  ]);

  // Recommendation management modal
  const [editingRec, setEditingRec] = useState(null);
  const [editStatus, setEditStatus] = useState('APPROVED');
  const [editPriority, setEditPriority] = useState('High');
  const [editOwner, setEditOwner] = useState('');
  const [editActualSavings, setEditActualSavings] = useState('');
  const [editNotes, setEditNotes] = useState('');
  const [isSavingRec, setIsSavingRec] = useState(false);

  const loadExecutiveData = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const [costRes, healthRes, recsRes, histRes] = await Promise.all([
        api.getCostOptimizationSummary(selectedFacility, selectedRange, costCategory, recStatus),
        api.getFacilityHealthScores(),
        api.getCostRecommendations(selectedFacility, costCategory, recStatus, 'all'),
        api.getOrchestrationHistory(selectedFacility, 10)
      ]);
      setSummaryData(costRes);
      setHealthData(healthRes);
      setRecommendations(recsRes || []);
      setOrchHistory(histRes);
    } catch (err) {
      console.error('Failed to load Executive Dashboard data:', err);
      setErrorMsg('Unable to load Executive Intelligence data from backend.');
    } finally {
      setIsLoading(false);
    }
  }, [selectedFacility, selectedRange, costCategory, recStatus]);

  useEffect(() => {
    loadExecutiveData();
  }, [loadExecutiveData]);

  const toggleAgent = (ag) => {
    setSelectedAgents((prev) =>
      prev.includes(ag) ? prev.filter((x) => x !== ag) : [...prev, ag]
    );
  };

  const openManageRec = async (rec) => {
    setEditingRec(rec);
    setEditStatus(rec.status || 'NEW');
    setEditPriority(rec.priority || 'Medium');
    setEditOwner(rec.responsible_person || '');
    setEditActualSavings(rec.actual_monthly_savings != null ? String(rec.actual_monthly_savings) : '');
    setEditNotes('');
    try {
      const detail = await api.getCostRecommendationDetail(rec.recommendation_id);
      setEditingRec(detail);
    } catch {
      // Keep summary item
    }
  };

  const handleSaveRec = async () => {
    if (!editingRec) return;
    setIsSavingRec(true);
    try {
      await api.updateCostRecommendation(editingRec.recommendation_id, {
        status: editStatus,
        priority: editPriority,
        responsible_person: editOwner || null,
        actual_monthly_savings: editActualSavings !== '' ? Number(editActualSavings) : null,
        actor: 'Executive Facility Manager',
        notes: editNotes || `Updated status to ${editStatus}`
      });
      setEditingRec(null);
      await loadExecutiveData();
    } catch (err) {
      console.error('Failed to update recommendation:', err);
    } finally {
      setIsSavingRec(false);
    }
  };

  if (isLoading) {
    return (
      <div className="py-20 flex flex-col items-center justify-center text-center">
        <div className="w-10 h-10 rounded-full border-4 border-emerald-200 border-t-emerald-600 animate-spin mb-3"></div>
        <p className="text-xs font-semibold text-slate-600">Loading Executive Financial & Intelligence Telemetry...</p>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-6 text-center text-xs text-rose-700">
        {errorMsg}
      </div>
    );
  }

  const kpis = summaryData?.kpis || {};
  const charts = summaryData?.charts || {};
  const facilitiesHealth = healthData?.facilities || [];
  const healthComparisonData = facilitiesHealth.map((f) => ({
    facility: f.facility_id,
    overall: f.overall_score,
    energy: f.domain_scores?.energy_score ?? 0,
    equipment: f.domain_scores?.equipment_score ?? 0,
    occupancy: f.domain_scores?.occupancy_score ?? 0,
    security: f.domain_scores?.security_score ?? 0
  }));

  const historicalHealthData = (healthData?.history || []).slice(-12).map((h) => ({
    label: `${h.facility_id} ${h.recorded_at ? new Date(h.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}`,
    overall: h.overall_score,
    energy: h.energy_score,
    equipment: h.equipment_score
  }));

  return (
    <div className="space-y-6">
      {/* Header & Orchestration Controls */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col xl:flex-row xl:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-lg font-bold text-slate-900">Executive Cost Optimization & Intelligence</h2>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <DollarSign className="w-3 h-3" />
              Simulated Financial & Tariff Model (USD)
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Cross-agent operational intelligence, consolidated Facility Health Scores, and ROI-ranked savings recommendations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {onRunCostAgent && (
            <button
              onClick={async () => {
                await onRunCostAgent();
                await loadExecutiveData();
              }}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Run Cost Agent</span>
            </button>
          )}
          {onRunOrchestration && (
            <button
              onClick={async () => {
                await onRunOrchestration(selectedAgents);
                await loadExecutiveData();
              }}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white shadow-xs transition-colors"
            >
              <Network className="w-3.5 h-3.5 text-emerald-400" />
              <span>Orchestrate Selected Agents ({selectedAgents.length}/5)</span>
            </button>
          )}
        </div>
      </div>

      {/* Filters + Agent Selector Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3 text-xs shadow-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-slate-600 flex items-center gap-1">
            <SlidersHorizontal className="w-3.5 h-3.5" /> Filters:
          </span>
          <select
            value={costCategory}
            onChange={(e) => setCostCategory(e.target.value)}
            className="rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50 font-medium"
          >
            <option value="all">All Cost Categories</option>
            <option value="Energy">Energy</option>
            <option value="Maintenance">Maintenance</option>
            <option value="Occupancy">Occupancy</option>
          </select>
          <select
            value={recStatus}
            onChange={(e) => setRecStatus(e.target.value)}
            className="rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50 font-medium"
          >
            <option value="all">All Recommendation Statuses</option>
            <option value="NEW">NEW</option>
            <option value="APPROVED">APPROVED</option>
            <option value="IN_PROGRESS">IN_PROGRESS</option>
            <option value="COMPLETED">COMPLETED</option>
            <option value="REJECTED">REJECTED</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-slate-600">Orchestrator Scope:</span>
          {['energy', 'maintenance', 'occupancy', 'security', 'cost_optimization'].map((ag) => (
            <button
              key={ag}
              onClick={() => toggleAgent(ag)}
              className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-colors ${
                selectedAgents.includes(ag)
                  ? 'bg-emerald-600 text-white border-emerald-600'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
              }`}
            >
              {ag.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {/* 8 Executive KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Est. Monthly Operating Cost"
          value={`$${(kpis.total_estimated_operating_cost ?? 0).toLocaleString()}`}
          unit="USD/mo"
          icon={DollarSign}
          color="blue"
          subtext="Energy, water, maint & space waste"
        />
        <KpiCard
          title="Est. Monthly Savings"
          value={`$${(kpis.estimated_monthly_savings ?? 0).toLocaleString()}`}
          unit="USD/mo"
          icon={PiggyBank}
          color="emerald"
          subtext={`Measured actual: $${(kpis.actual_monthly_savings ?? 0).toLocaleString()}/mo`}
        />
        <KpiCard
          title="Est. Annual Savings"
          value={`$${(kpis.estimated_annual_savings ?? 0).toLocaleString()}`}
          unit="USD/yr"
          icon={TrendingUp}
          color="emerald"
          subtext="Projected 12-month impact"
        />
        <KpiCard
          title="Cost Reduction Opportunity"
          value={`${kpis.cost_reduction_opportunity_pct ?? 0}%`}
          icon={Percent}
          color="violet"
          subtext="Savings vs operating baseline"
        />
        <KpiCard
          title="Portfolio Health Score"
          value={`${healthData?.overall_portfolio_score ?? 0}`}
          unit="/ 100"
          icon={HeartPulse}
          color="emerald"
          subtext="Weighted Energy, Equip, Occ, Sec"
        />
        <KpiCard
          title="Active Recommendations"
          value={kpis.active_recommendations_count ?? 0}
          unit={`/ ${kpis.total_recommendations_count ?? 0}`}
          icon={Sparkles}
          color="blue"
          subtext="Pending / Approved / In Progress"
        />
        <KpiCard
          title="Critical Alerts (All Domains)"
          value={kpis.critical_alerts_count ?? 0}
          icon={AlertOctagon}
          color={(kpis.critical_alerts_count ?? 0) > 0 ? 'rose' : 'emerald'}
          subtext="Across Energy, Maint, Occ, Sec"
        />
        <KpiCard
          title="Agent Execution Success"
          value={`${orchHistory?.agent_execution_success_rate_pct ?? 100}%`}
          icon={Activity}
          color="emerald"
          subtext={`${orchHistory?.total_runs ?? 0} orchestration runs logged`}
        />
      </div>

      {/* Charts Grid (7 Visualizations) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 1. Operational Cost Distribution */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">1. Operational Cost Distribution (USD/mo)</h3>
          <p className="text-xs text-slate-500 mb-3">Breakdown across electricity, water, maintenance & space waste</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.operational_cost_distribution || []}
                  dataKey="cost"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={3}
                >
                  {(charts.operational_cost_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(val) => `$${Number(val).toLocaleString()}`} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 2. Monthly Cost Trend */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">2. Monthly Cost Trend vs Baseline (USD)</h3>
          <p className="text-xs text-slate-500 mb-3">6-month simulated operational spend trajectory</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.monthly_cost_trend || []} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip formatter={(val) => `$${Number(val).toLocaleString()}`} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="total_cost" name="Actual/Est Cost" stroke="#0284c7" strokeWidth={2.5} />
                <Line type="monotone" dataKey="baseline_cost" name="Baseline Budget" stroke="#94a3b8" strokeDasharray="4 4" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 3. Savings Opportunity by Category */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">3. Annual Savings Opportunity by Category (USD/yr)</h3>
          <p className="text-xs text-slate-500 mb-3">Estimated annual savings across active recommendations</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.savings_by_category || []} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip formatter={(val) => `$${Number(val).toLocaleString()}`} />
                <Bar dataKey="annual_savings" name="Est. Annual Savings ($)" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 4. Facility Health Comparison (FAC-001 vs FAC-002) */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">4. Facility Health Comparison (FAC-001 vs FAC-002)</h3>
          <p className="text-xs text-slate-500 mb-3">Domain scores (0–100) across Energy, Equipment, Occupancy & Security</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={healthComparisonData} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="facility" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="overall" name="Overall" fill="#0f172a" radius={[4, 4, 0, 0]} />
                <Bar dataKey="energy" name="Energy" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="equipment" name="Equipment" fill="#0284c7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="occupancy" name="Occupancy" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="security" name="Security" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 5. Energy Cost vs Maintenance Cost */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">5. Energy Cost vs Maintenance Cost (USD)</h3>
          <p className="text-xs text-slate-500 mb-3">Monthly comparison of utility spend vs equipment maintenance spend</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.monthly_cost_trend || []} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip formatter={(val) => `$${Number(val).toLocaleString()}`} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="energy_cost" name="Energy & Water ($)" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="maintenance_cost" name="Maintenance ($)" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 6. Recommendation Priority Distribution & 7. Historical Facility Performance */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 mb-1">6. Recommendation Priority</h3>
            <p className="text-xs text-slate-500 mb-3">Active items by urgency</p>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={charts.priority_distribution || []}
                    dataKey="count"
                    nameKey="priority"
                    cx="50%"
                    cy="50%"
                    outerRadius={68}
                  >
                    {(charts.priority_distribution || []).map((_, idx) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: '10px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 mb-1">7. Historical Health Trend</h3>
            <p className="text-xs text-slate-500 mb-3">Recorded health snapshots</p>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={historicalHealthData} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 9, fill: '#64748b' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748b' }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="overall" name="Overall" stroke="#0f172a" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* Cost Optimization Recommendations & Approval Management */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Cost-Optimization Recommendations & Lifecycle</h3>
            <p className="text-xs text-slate-500">
              Approve, reject, assign owners, and record measured actual savings (kept strictly separate from estimated savings)
            </p>
          </div>
        </div>

        {recommendations.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-500">
            No cost optimization recommendations match the selected filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 font-semibold">Recommendation</th>
                  <th className="py-2 font-semibold">Facility / Cat</th>
                  <th className="py-2 font-semibold">Est. Savings</th>
                  <th className="py-2 font-semibold">ROI / Payback</th>
                  <th className="py-2 font-semibold">Priority</th>
                  <th className="py-2 font-semibold">Status</th>
                  <th className="py-2 font-semibold text-right">Manage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recommendations.map((rec) => (
                  <tr key={rec.recommendation_id} className="hover:bg-slate-50">
                    <td className="py-3 pr-3">
                      <div className="font-bold text-slate-900">{rec.title}</div>
                      <div className="text-[11px] text-slate-500 max-w-md">{rec.supporting_evidence}</div>
                      {rec.actual_monthly_savings != null && (
                        <div className="text-[11px] font-semibold text-emerald-700 mt-0.5">
                          Measured Actual: ${rec.actual_monthly_savings.toLocaleString()}/mo
                        </div>
                      )}
                    </td>
                    <td className="py-3 text-slate-700">
                      <div className="font-semibold">{rec.facility_id}</div>
                      <div className="text-[11px] text-slate-500">{rec.category}</div>
                    </td>
                    <td className="py-3 font-mono">
                      <div className="font-bold text-emerald-700">${rec.estimated_annual_savings.toLocaleString()}/yr</div>
                      <div className="text-[11px] text-slate-500">${rec.estimated_monthly_savings.toLocaleString()}/mo</div>
                    </td>
                    <td className="py-3 font-mono text-slate-700">
                      <div>{rec.roi_pct != null ? `${rec.roi_pct}% ROI` : 'N/A'}</div>
                      <div className="text-[11px] text-slate-500">
                        {rec.payback_months != null ? `${rec.payback_months} mo payback` : 'No capex'}
                      </div>
                    </td>
                    <td className="py-3">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">
                        {rec.priority}
                      </span>
                    </td>
                    <td className="py-3">
                      <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 text-[10px] font-bold">
                        {rec.status}
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => openManageRec(rec)}
                        className="px-2.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white font-semibold text-[11px]"
                      >
                        Manage
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Recommendation Management Modal */}
      {editingRec && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold">Manage Recommendation #{editingRec.recommendation_id}</h4>
                <p className="text-[11px] text-slate-300">{editingRec.facility_id} • {editingRec.category}</p>
              </div>
              <button onClick={() => setEditingRec(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5 space-y-3 text-xs max-h-[70vh] overflow-y-auto">
              <div className="font-bold text-slate-900">{editingRec.title}</div>
              <p className="text-slate-600">{editingRec.required_actions}</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Status</label>
                  <select
                    value={editStatus}
                    onChange={(e) => setEditStatus(e.target.value)}
                    className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50"
                  >
                    <option value="NEW">NEW</option>
                    <option value="APPROVED">APPROVED</option>
                    <option value="IN_PROGRESS">IN_PROGRESS</option>
                    <option value="COMPLETED">COMPLETED</option>
                    <option value="REJECTED">REJECTED</option>
                  </select>
                </div>
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Priority</label>
                  <select
                    value={editPriority}
                    onChange={(e) => setEditPriority(e.target.value)}
                    className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Responsible Person</label>
                  <input
                    type="text"
                    value={editOwner}
                    onChange={(e) => setEditOwner(e.target.value)}
                    placeholder="e.g. Aarav Sharma"
                    className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Measured Actual Savings ($/mo)</label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={editActualSavings}
                    onChange={(e) => setEditActualSavings(e.target.value)}
                    placeholder="Only if measured"
                    className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50"
                  />
                </div>
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Audit Note</label>
                <input
                  type="text"
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  placeholder="Approval or verification note..."
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50"
                />
              </div>
              {Array.isArray(editingRec.history) && editingRec.history.length > 0 && (
                <div className="pt-2 border-t border-slate-100">
                  <div className="font-bold text-slate-700 mb-1.5">Audit History</div>
                  <div className="space-y-1 max-h-28 overflow-y-auto">
                    {editingRec.history.map((h) => (
                      <div key={h.action_id} className="text-[11px] text-slate-600 bg-slate-50 px-2.5 py-1.5 rounded">
                        <span className="font-semibold">{h.action_type}</span> by {h.actor} — {h.notes || h.new_status}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex justify-end gap-2">
              <button
                onClick={() => setEditingRec(null)}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:bg-slate-200"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveRec}
                disabled={isSavingRec}
                className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                {isSavingRec ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

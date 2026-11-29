import React, { useState } from 'react';
import {
  Users,
  UserCheck,
  Building,
  AlertTriangle,
  TrendingUp,
  Sparkles,
  RefreshCw,
  Activity,
  CheckCircle2
} from 'lucide-react';
import KpiCard from '../components/KpiCard';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  AreaChart,
  Area,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

export default function OccupancyPage({
  stats,
  utilization,
  trends = [],
  forecasts,
  onRunOccupancyAgent,
  onSimulateTick,
  isSimulating = false
}) {
  const [forecastView, setForecastView] = useState('hourly'); // 'hourly' | 'daily'

  const s = stats || {};
  const u = utilization || {};
  const zoneDist = Array.isArray(u.zone_distribution) ? u.zone_distribution : [];
  const frequentRooms = Array.isArray(u.frequently_occupied_rooms) ? u.frequently_occupied_rooms : [];
  const underutilizedRooms = Array.isArray(u.underutilized_spaces) ? u.underutilized_spaces : [];
  const evalMetrics = forecasts?.evaluation_metrics || null;
  const hourlyForecast = Array.isArray(forecasts?.hourly_forecast) ? forecasts.hourly_forecast : [];
  const dailyForecast = Array.isArray(forecasts?.daily_forecast) ? forecasts.daily_forecast : [];

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-lg font-bold text-slate-900">Occupancy & Space Utilization Analytics</h2>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <Activity className="w-3 h-3" />
              Simulated Occupancy Sensors
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Real-time room occupancy monitoring, zone utilization distribution, and ML time-series forecasting.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          {onSimulateTick && (
            <button
              onClick={onSimulateTick}
              disabled={isSimulating}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold border border-slate-200 bg-slate-50 hover:bg-slate-100 text-slate-700 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isSimulating ? 'animate-spin' : ''}`} />
              <span>{isSimulating ? 'Updating...' : 'Simulate Occupancy Update'}</span>
            </button>
          )}
          {onRunOccupancyAgent && (
            <button
              onClick={onRunOccupancyAgent}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Run Occupancy Agent</span>
            </button>
          )}
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard
          title="Building Occupancy"
          value={s.total_occupancy ?? 0}
          unit={`/ ${s.total_capacity ?? 0} cap`}
          icon={Users}
          color="emerald"
          subtext="Total live headcount"
        />
        <KpiCard
          title="Occupancy Rate"
          value={`${s.occupancy_rate_pct ?? 0}%`}
          icon={TrendingUp}
          color="blue"
          subtext="Utilization vs capacity"
        />
        <KpiCard
          title="Active Visitors"
          value={s.active_visitors ?? 0}
          icon={UserCheck}
          color="violet"
          subtext="Checked-in guests"
        />
        <KpiCard
          title="Occupied Rooms"
          value={s.occupied_rooms ?? 0}
          unit={`/ ${s.total_rooms ?? 0}`}
          icon={Building}
          color="emerald"
          subtext="Rooms currently active"
        />
        <KpiCard
          title="Overcrowded Rooms"
          value={s.overcrowded_rooms ?? 0}
          icon={AlertTriangle}
          color={s.overcrowded_rooms > 0 ? 'rose' : 'emerald'}
          subtext={s.overcrowded_rooms > 0 ? 'Exceeding safe capacity' : 'All rooms within limits'}
        />
      </div>

      {/* Charts Grid: Zone Distribution + Historical Trends */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Zone-Wise Occupancy Distribution */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Zone-Wise Occupancy Distribution</h3>
              <p className="text-xs text-slate-500">Current occupancy vs total capacity across building zones</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={zoneDist} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="zone" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="current_occupancy" name="Current Occupancy" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="total_capacity" name="Zone Capacity" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Historical Occupancy Trend */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Occupancy Trend (Last 72 Hours)</h3>
              <p className="text-xs text-slate-500">Hourly building headcount & visitor trajectory</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 10, fill: '#64748b' }} minTickGap={24} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="occupancy" name="Total Occupancy" stroke="#0284c7" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="visitors" name="Visitors" stroke="#8b5cf6" strokeWidth={1.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* ML Occupancy Forecasting Section */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h3 className="text-sm font-bold text-slate-900">ML Time-Series Occupancy Forecast</h3>
              {evalMetrics && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  Evaluated Accuracy: {evalMetrics.accuracy_pct}% (Target ≥ 80%)
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {forecasts?.model_name || 'GradientBoostingRegressor'} •{' '}
              {evalMetrics
                ? `MAE: ${evalMetrics.mae} | RMSE: ${evalMetrics.rmse} | R²: ${evalMetrics.r2_score} (Tested on ${evalMetrics.test_samples} held-out hours)`
                : 'Evaluating historical time-series...'}
            </p>
          </div>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
            <button
              onClick={() => setForecastView('hourly')}
              className={`px-3 py-1 rounded-md text-xs font-semibold transition-colors ${
                forecastView === 'hourly' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Hourly (Next 24h)
            </button>
            <button
              onClick={() => setForecastView('daily')}
              className={`px-3 py-1 rounded-md text-xs font-semibold transition-colors ${
                forecastView === 'daily' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Daily (Next 7 Days)
            </button>
          </div>
        </div>

        <div className="h-72">
          {forecastView === 'hourly' ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={hourlyForecast} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <defs>
                  <linearGradient id="occForecastGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Area
                  type="monotone"
                  dataKey="upper_bound"
                  name="Upper Confidence"
                  stroke="#94a3b8"
                  strokeDasharray="3 3"
                  fill="none"
                />
                <Area
                  type="monotone"
                  dataKey="predicted_occupancy"
                  name="Predicted Occupancy"
                  stroke="#059669"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#occForecastGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="lower_bound"
                  name="Lower Confidence"
                  stroke="#94a3b8"
                  strokeDasharray="3 3"
                  fill="none"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dailyForecast} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="day_label" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="peak_occupancy" name="Predicted Peak Occupancy" fill="#059669" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_occupancy" name="Predicted Average Occupancy" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Space Utilization Tables */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Frequently Occupied / High-Demand Rooms */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">High-Demand & Overcrowded Rooms</h3>
          <p className="text-xs text-slate-500 mb-4">Rooms operating at ≥ 75% capacity or exceeding safety limits</p>
          {frequentRooms.length === 0 ? (
            <div className="text-xs text-slate-500 py-6 text-center">No high-demand rooms detected.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 font-semibold">Room</th>
                    <th className="py-2 font-semibold">Zone</th>
                    <th className="py-2 font-semibold">Occupancy</th>
                    <th className="py-2 font-semibold text-right">Utilization</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {frequentRooms.map((r) => (
                    <tr key={r.room_id} className="hover:bg-slate-50">
                      <td className="py-2.5 font-semibold text-slate-800">
                        {r.room_name}
                        <div className="text-[10px] text-slate-400 font-normal">{r.facility_id} • {r.floor}</div>
                      </td>
                      <td className="py-2.5 text-slate-600">{r.zone}</td>
                      <td className="py-2.5 font-mono text-slate-700">
                        {r.current_occupancy} / {r.room_capacity}
                      </td>
                      <td className="py-2.5 text-right">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                            r.utilization_pct > 100
                              ? 'bg-rose-100 text-rose-700'
                              : 'bg-amber-100 text-amber-700'
                          }`}
                        >
                          {r.utilization_pct}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Underutilized Spaces */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">Underutilized Spaces (&lt; 25% Capacity)</h3>
          <p className="text-xs text-slate-500 mb-4">Candidates for HVAC eco-setback or space consolidation</p>
          {underutilizedRooms.length === 0 ? (
            <div className="text-xs text-slate-500 py-6 text-center">No underutilized rooms detected.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 font-semibold">Room</th>
                    <th className="py-2 font-semibold">Zone</th>
                    <th className="py-2 font-semibold">Occupancy</th>
                    <th className="py-2 font-semibold text-right">Utilization</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {underutilizedRooms.map((r) => (
                    <tr key={r.room_id} className="hover:bg-slate-50">
                      <td className="py-2.5 font-semibold text-slate-800">
                        {r.room_name}
                        <div className="text-[10px] text-slate-400 font-normal">{r.facility_id} • {r.floor}</div>
                      </td>
                      <td className="py-2.5 text-slate-600">{r.zone}</td>
                      <td className="py-2.5 font-mono text-slate-700">
                        {r.current_occupancy} / {r.room_capacity}
                      </td>
                      <td className="py-2.5 text-right">
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-sky-100 text-sky-700">
                          {r.utilization_pct}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

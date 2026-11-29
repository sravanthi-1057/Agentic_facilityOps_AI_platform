import React, { useState } from 'react';
import {
  ShieldAlert,
  Users,
  Lock,
  Search,
  CheckCircle2,
  Clock,
  AlertTriangle
} from 'lucide-react';
import { api } from '../services/api';

export default function OccupancySecurityAlertsPage({
  occupancyAlerts = [],
  securityEvents = [],
  onRefreshData
}) {
  const [categoryFilter, setCategoryFilter] = useState('all'); // 'all' | 'Occupancy' | 'Security'
  const [severityFilter, setSeverityFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState('newest'); // 'newest' | 'severity'
  const [busyId, setBusyId] = useState(null);

  const normalizedOcc = (Array.isArray(occupancyAlerts) ? occupancyAlerts : []).map((a) => ({
    uid: `occ-${a.alert_id}`,
    rawId: a.alert_id,
    category: 'Occupancy',
    title: a.title,
    location: `${a.room_name || a.zone} (${a.facility_id})`,
    description: a.description,
    recommended_action: a.recommended_action,
    severity: a.severity,
    status: (a.status || 'NEW').toUpperCase(),
    timestamp: a.created_at
  }));

  const normalizedSec = (Array.isArray(securityEvents) ? securityEvents : []).map((e) => ({
    uid: `sec-${e.event_id}`,
    rawId: e.event_id,
    category: 'Security',
    title: `${e.event_type} (${e.user_id || 'Unknown'})`,
    location: `${e.location} (${e.facility_id})`,
    description: e.description,
    recommended_action: e.recommended_action,
    severity: e.severity,
    status: (e.status || 'NEW').toUpperCase(),
    timestamp: e.timestamp || e.created_at
  }));

  const combined = [...normalizedOcc, ...normalizedSec];

  const sevRank = { critical: 4, high: 3, medium: 2, low: 1 };

  const filtered = combined
    .filter((item) => {
      const matchCat = categoryFilter === 'all' || item.category === categoryFilter;
      const matchSev = severityFilter === 'all' || item.severity.toLowerCase() === severityFilter.toLowerCase();
      const matchStat = statusFilter === 'all' || item.status === statusFilter;
      const q = searchQuery.toLowerCase().trim();
      const matchSearch =
        !q ||
        item.title.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        item.location.toLowerCase().includes(q);
      return matchCat && matchSev && matchStat && matchSearch;
    })
    .sort((a, b) => {
      if (sortBy === 'severity') {
        const diff = (sevRank[b.severity.toLowerCase()] || 0) - (sevRank[a.severity.toLowerCase()] || 0);
        if (diff !== 0) return diff;
      }
      return new Date(b.timestamp || 0) - new Date(a.timestamp || 0);
    });

  const handleAction = async (item, action) => {
    setBusyId(item.uid);
    try {
      if (item.category === 'Occupancy') {
        if (action === 'ack') await api.acknowledgeOccupancyAlert(item.rawId);
        else await api.resolveOccupancyAlert(item.rawId);
      } else {
        if (action === 'ack') await api.acknowledgeSecurityAlert(item.rawId);
        else await api.resolveSecurityAlert(item.rawId);
      }
      if (onRefreshData) await onRefreshData();
    } catch (err) {
      console.error('Alert action failed:', err);
    } finally {
      setBusyId(null);
    }
  };

  const sevStyle = (sev) => {
    const s = String(sev || '').toLowerCase();
    if (s === 'critical') return 'bg-rose-100 text-rose-800 border-rose-200';
    if (s === 'high') return 'bg-amber-100 text-amber-800 border-amber-200';
    if (s === 'medium') return 'bg-sky-100 text-sky-800 border-sky-200';
    return 'bg-slate-100 text-slate-700 border-slate-200';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4 shadow-xs">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Occupancy & Security Alerts Center</h2>
          <p className="text-xs text-slate-500 mt-1">
            Unified monitoring for room overcrowding warnings, unusual occupancy patterns, and physical security violations.
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="px-3 py-1.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 font-bold">
            Active: {combined.filter((c) => c.status !== 'RESOLVED').length}
          </span>
          <span className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 font-bold">
            Resolved: {combined.filter((c) => c.status === 'RESOLVED').length}
          </span>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center gap-3 shadow-xs text-xs">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search alerts by room, user, location, or description..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-200 bg-slate-50 focus:outline-none"
          />
        </div>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-slate-200 px-3 py-2 bg-slate-50 font-medium"
        >
          <option value="all">All Categories</option>
          <option value="Occupancy">Occupancy Alerts</option>
          <option value="Security">Security Alerts</option>
        </select>

        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="rounded-lg border border-slate-200 px-3 py-2 bg-slate-50 font-medium"
        >
          <option value="all">All Severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-200 px-3 py-2 bg-slate-50 font-medium"
        >
          <option value="all">All Statuses</option>
          <option value="NEW">NEW</option>
          <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
          <option value="INVESTIGATING">INVESTIGATING</option>
          <option value="RESOLVED">RESOLVED</option>
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="rounded-lg border border-slate-200 px-3 py-2 bg-slate-50 font-medium"
        >
          <option value="newest">Sort: Newest First</option>
          <option value="severity">Sort: Highest Severity</option>
        </select>
      </div>

      {/* Alert Cards */}
      {filtered.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-xs text-slate-500">
          No occupancy or security alerts match your current filters.
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <div
              key={item.uid}
              className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs flex flex-col lg:flex-row lg:items-center justify-between gap-4"
            >
              <div className="flex items-start gap-3.5 min-w-0">
                <div
                  className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                    item.category === 'Occupancy'
                      ? 'bg-amber-100 text-amber-700'
                      : 'bg-rose-100 text-rose-700'
                  }`}
                >
                  {item.category === 'Occupancy' ? (
                    <Users className="w-5 h-5" />
                  ) : (
                    <Lock className="w-5 h-5" />
                  )}
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                      {item.category}
                    </span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${sevStyle(item.severity)}`}>
                      {item.severity}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-bold">
                      {item.status}
                    </span>
                    <span className="text-[11px] text-slate-400 font-mono flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {item.timestamp ? new Date(item.timestamp).toLocaleString() : '—'}
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-slate-900 mt-1">{item.title}</h4>
                  <p className="text-xs text-slate-600 mt-0.5">{item.description}</p>
                  <div className="text-xs text-emerald-700 bg-emerald-50/70 border border-emerald-200/80 rounded-lg px-3 py-1.5 mt-2">
                    <span className="font-semibold">Recommended Action:</span> {item.recommended_action}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {item.status === 'NEW' && (
                  <button
                    onClick={() => handleAction(item, 'ack')}
                    disabled={busyId === item.uid}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-200 bg-slate-50 hover:bg-slate-100 text-slate-700"
                  >
                    Acknowledge
                  </button>
                )}
                {item.status !== 'RESOLVED' ? (
                  <button
                    onClick={() => handleAction(item, 'resolve')}
                    disabled={busyId === item.uid}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white"
                  >
                    Resolve
                  </button>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-600 px-2">
                    <CheckCircle2 className="w-4 h-4" />
                    Resolved
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

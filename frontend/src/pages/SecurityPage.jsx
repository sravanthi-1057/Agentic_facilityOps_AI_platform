import React, { useState } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  Lock,
  UserX,
  CheckCircle2,
  XCircle,
  Sparkles,
  KeyRound,
  Search,
  Eye,
  X
} from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { api } from '../services/api';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell
} from 'recharts';

export default function SecurityPage({
  summary,
  events = [],
  accessLogs = [],
  users = [],
  onRunSecurityAgent,
  onRefreshSecurityData
}) {
  const [logFilter, setLogFilter] = useState('all'); // 'all' | 'ALLOWED' | 'DENIED'
  const [searchQuery, setSearchQuery] = useState('');

  // Simulated RFID Event Tester State
  const [testUserId, setTestUserId] = useState('USR-1006');
  const [testFacilityId, setTestFacilityId] = useState('FAC-001');
  const [testZone, setTestZone] = useState('Server Room');
  const [testAccessType, setTestAccessType] = useState('ENTRY');
  const [isSubmittingAccess, setIsSubmittingAccess] = useState(false);
  const [lastWorkflowResult, setLastWorkflowResult] = useState(null);

  // Investigation Modal State
  const [investigatingEvent, setInvestigatingEvent] = useState(null);
  const [invStatus, setInvStatus] = useState('INVESTIGATING');
  const [invNotes, setInvNotes] = useState('');
  const [isSavingInv, setIsSavingInv] = useState(false);

  const s = summary || {};
  const authVsDeniedData = [
    { name: 'Authorized', count: s.authorized_access_count ?? 0, fill: '#10b981' },
    { name: 'Denied', count: s.denied_access_count ?? 0, fill: '#e11d48' }
  ];
  const eventsByLocation = Array.isArray(s.events_by_location) ? s.events_by_location : [];

  const handleSimulateAccess = async (e) => {
    e.preventDefault();
    setIsSubmittingAccess(true);
    try {
      const locationMap = {
        'Server Room': testFacilityId === 'FAC-001' ? 'Core Server Room - Floor 3' : 'Cleanroom Data Vault - Floor 2',
        'R&D Lab': 'IoT Hardware Prototyping Lab - Floor 1',
        'Security Ops': 'Operations Command Center - Floor 4',
        'Workspace': 'Open Workspace Alpha - Floor 2',
        'Conference': 'Conference Room A - Floor 2',
        'Lobby': 'Main Reception & Lobby - Floor 1'
      };
      const res = await api.ingestAccessEvent({
        user_id: testUserId,
        facility_id: testFacilityId,
        location: locationMap[testZone] || `${testZone} Gate`,
        zone: testZone,
        access_type: testAccessType,
        is_simulated: true
      });
      setLastWorkflowResult(res);
      if (onRefreshSecurityData) await onRefreshSecurityData();
    } catch (err) {
      console.error('Failed to simulate access event:', err);
    } finally {
      setIsSubmittingAccess(false);
    }
  };

  const openInvestigate = (evt) => {
    setInvestigatingEvent(evt);
    setInvStatus(evt.status || 'INVESTIGATING');
    setInvNotes(evt.investigation_notes || '');
  };

  const handleSaveInvestigation = async () => {
    if (!investigatingEvent) return;
    setIsSavingInv(true);
    try {
      await api.updateSecurityEvent(investigatingEvent.event_id, invStatus, invNotes);
      setInvestigatingEvent(null);
      if (onRefreshSecurityData) await onRefreshSecurityData();
    } catch (err) {
      console.error('Failed to update security event:', err);
    } finally {
      setIsSavingInv(false);
    }
  };

  const filteredLogs = (Array.isArray(accessLogs) ? accessLogs : []).filter((l) => {
    const matchStatus = logFilter === 'all' || l.access_status === logFilter;
    const q = searchQuery.toLowerCase().trim();
    const matchSearch =
      !q ||
      String(l.user_id || '').toLowerCase().includes(q) ||
      String(l.location || '').toLowerCase().includes(q) ||
      String(l.zone || '').toLowerCase().includes(q);
    return matchStatus && matchSearch;
  });

  const sevBadge = (sev) => {
    const val = String(sev || '').toLowerCase();
    if (val === 'critical') return 'bg-rose-100 text-rose-800 border-rose-200';
    if (val === 'high') return 'bg-amber-100 text-amber-800 border-amber-200';
    if (val === 'medium') return 'bg-sky-100 text-sky-800 border-sky-200';
    return 'bg-slate-100 text-slate-700 border-slate-200';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-lg font-bold text-slate-900">Security & Physical Access Intelligence</h2>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-700 border border-amber-200">
              <KeyRound className="w-3 h-3" />
              Simulated RFID / Card Access Events
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            10-step autonomous access permission validation, restricted-area monitoring, and incident investigation.
          </p>
        </div>
        {onRunSecurityAgent && (
          <button
            onClick={onRunSecurityAgent}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white shadow-xs transition-colors shrink-0"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Run Security Agent</span>
          </button>
        )}
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Total Security Events"
          value={s.total_security_events ?? 0}
          icon={ShieldAlert}
          color="amber"
          subtext={`${s.active_security_events ?? 0} unresolved incidents`}
        />
        <KpiCard
          title="Unauthorized Attempts"
          value={s.unauthorized_attempts ?? 0}
          icon={UserX}
          color="rose"
          subtext="Denied RFID badge scans"
        />
        <KpiCard
          title="High & Critical Alerts"
          value={s.high_severity_alerts ?? 0}
          icon={Lock}
          color={s.high_severity_alerts > 0 ? 'rose' : 'emerald'}
          subtext="Active priority escalations"
        />
        <KpiCard
          title="Authorization Rate"
          value={`${s.authorization_rate_pct ?? 100}%`}
          icon={ShieldCheck}
          color="emerald"
          subtext={`${s.authorized_access_count ?? 0} allowed / ${s.total_access_logs ?? 0} total`}
        />
      </div>

      {/* Charts + Interactive Access Workflow Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Authorized vs Denied Chart */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">Authorized vs Denied Access</h3>
          <p className="text-xs text-slate-500 mb-4">Badge scan validation outcomes</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={authVsDeniedData} margin={{ top: 10, right: 10, left: -15, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Bar dataKey="count" name="Access Events" radius={[6, 6, 0, 0]}>
                  {authVsDeniedData.map((entry, idx) => (
                    <Cell key={idx} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Security Events by Location */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">Security Events by Location</h3>
          <p className="text-xs text-slate-500 mb-4">Incident hotspots across doors & zones</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={eventsByLocation} layout="vertical" margin={{ top: 5, right: 15, left: 10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} allowDecimals={false} />
                <YAxis type="category" dataKey="location" width={120} tick={{ fontSize: 10, fill: '#475569' }} />
                <Tooltip />
                <Bar dataKey="count" name="Events" fill="#f59e0b" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Live Access Monitoring Workflow Tester */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">Simulate RFID Access Event</h3>
          <p className="text-xs text-slate-500 mb-3">Test the 10-step Access Monitoring Workflow live</p>
          <form onSubmit={handleSimulateAccess} className="space-y-2.5 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">User / Badge</label>
              <select
                value={testUserId}
                onChange={(e) => setTestUserId(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 bg-slate-50 focus:outline-none"
              >
                {users.map((u) => (
                  <option key={u.user_id} value={u.user_id}>
                    {u.user_id} — {u.name} ({u.role}, {u.status})
                  </option>
                ))}
                <option value="UNKNOWN-999">UNKNOWN-999 — Unregistered Badge</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Facility</label>
                <select
                  value={testFacilityId}
                  onChange={(e) => setTestFacilityId(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-2 py-1.5 bg-slate-50"
                >
                  <option value="FAC-001">FAC-001 (Main Tower)</option>
                  <option value="FAC-002">FAC-002 (R&D Hub)</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Target Zone</label>
                <select
                  value={testZone}
                  onChange={(e) => setTestZone(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-2 py-1.5 bg-slate-50"
                >
                  <option value="Server Room">Server Room (Restricted)</option>
                  <option value="R&D Lab">R&D Lab (Restricted)</option>
                  <option value="Security Ops">Security Ops (Restricted)</option>
                  <option value="Workspace">Workspace</option>
                  <option value="Conference">Conference</option>
                  <option value="Lobby">Lobby</option>
                </select>
              </div>
            </div>
            <button
              type="submit"
              disabled={isSubmittingAccess}
              className="w-full py-2 rounded-lg font-semibold bg-slate-900 hover:bg-slate-800 text-white transition-colors"
            >
              {isSubmittingAccess ? 'Validating...' : 'Send Simulated RFID Scan'}
            </button>
          </form>

          {lastWorkflowResult && (
            <div
              className={`mt-3 p-2.5 rounded-lg border text-xs ${
                lastWorkflowResult.access_status === 'ALLOWED'
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                  : 'bg-rose-50 border-rose-200 text-rose-800'
              }`}
            >
              <div className="font-bold flex items-center gap-1.5">
                {lastWorkflowResult.access_status === 'ALLOWED' ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                ) : (
                  <XCircle className="w-4 h-4 text-rose-600" />
                )}
                Status: {lastWorkflowResult.access_status}
              </div>
              <div className="mt-0.5 text-[11px]">{lastWorkflowResult.reason}</div>
            </div>
          )}
        </div>
      </div>

      {/* Security Incident History */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-1">Security Incident History</h3>
        <p className="text-xs text-slate-500 mb-4">Click Investigate to review details, update status, or log investigation notes</p>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 font-semibold">Event</th>
                <th className="py-2 font-semibold">Location</th>
                <th className="py-2 font-semibold">User</th>
                <th className="py-2 font-semibold">Severity</th>
                <th className="py-2 font-semibold">Status</th>
                <th className="py-2 font-semibold">Timestamp</th>
                <th className="py-2 font-semibold text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(Array.isArray(events) ? events : []).map((evt) => (
                <tr key={evt.event_id} className="hover:bg-slate-50">
                  <td className="py-2.5 font-semibold text-slate-800">
                    {evt.event_type}
                    <div className="text-[11px] text-slate-500 font-normal max-w-md truncate">{evt.description}</div>
                  </td>
                  <td className="py-2.5 text-slate-700">{evt.location}</td>
                  <td className="py-2.5 font-mono text-slate-700">{evt.user_id || '—'}</td>
                  <td className="py-2.5">
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${sevBadge(evt.severity)}`}>
                      {evt.severity}
                    </span>
                  </td>
                  <td className="py-2.5">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-bold">
                      {evt.status}
                    </span>
                  </td>
                  <td className="py-2.5 text-slate-500 font-mono text-[11px]">
                    {evt.timestamp ? new Date(evt.timestamp).toLocaleString() : '—'}
                  </td>
                  <td className="py-2.5 text-right">
                    <button
                      onClick={() => openInvestigate(evt)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      Investigate
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Access Logs */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Recent Access Control History</h3>
            <p className="text-xs text-slate-500">All simulated employee, visitor, and contractor badge events</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                type="text"
                placeholder="Search user or location..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs bg-slate-50 focus:outline-none"
              />
            </div>
            <select
              value={logFilter}
              onChange={(e) => setLogFilter(e.target.value)}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs bg-slate-50 font-medium"
            >
              <option value="all">All Outcomes</option>
              <option value="ALLOWED">Allowed Only</option>
              <option value="DENIED">Denied Only</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto max-h-72 overflow-y-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="sticky top-0 bg-white">
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 font-semibold">User ID</th>
                <th className="py-2 font-semibold">Location & Zone</th>
                <th className="py-2 font-semibold">Type</th>
                <th className="py-2 font-semibold">Status</th>
                <th className="py-2 font-semibold">Reason / Source</th>
                <th className="py-2 font-semibold">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredLogs.map((l) => (
                <tr key={l.access_id} className="hover:bg-slate-50">
                  <td className="py-2 font-mono font-semibold text-slate-800">{l.user_id}</td>
                  <td className="py-2 text-slate-700">
                    {l.location} <span className="text-slate-400">({l.zone})</span>
                  </td>
                  <td className="py-2 text-slate-600">{l.access_type}</td>
                  <td className="py-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        l.access_status === 'ALLOWED'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-rose-100 text-rose-800'
                      }`}
                    >
                      {l.access_status}
                    </span>
                  </td>
                  <td className="py-2 text-slate-500 max-w-xs truncate">
                    {l.denial_reason || 'Verified Clearance (Simulated RFID)'}
                  </td>
                  <td className="py-2 text-slate-400 font-mono text-[11px]">
                    {l.timestamp ? new Date(l.timestamp).toLocaleString() : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Investigation Modal */}
      {investigatingEvent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold">Investigate Security Incident #{investigatingEvent.event_id}</h4>
                <p className="text-[11px] text-slate-300">{investigatingEvent.event_type} • {investigatingEvent.location}</p>
              </div>
              <button onClick={() => setInvestigatingEvent(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5 space-y-4 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
                <div className="font-bold text-slate-900 mb-1">Description</div>
                {investigatingEvent.description}
              </div>
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900">
                <div className="font-bold mb-1">Recommended Action</div>
                {investigatingEvent.recommended_action}
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Update Status</label>
                <select
                  value={invStatus}
                  onChange={(e) => setInvStatus(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
                >
                  <option value="NEW">NEW</option>
                  <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
                  <option value="INVESTIGATING">INVESTIGATING</option>
                  <option value="RESOLVED">RESOLVED</option>
                </select>
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Investigation Notes</label>
                <textarea
                  rows={3}
                  value={invNotes}
                  onChange={(e) => setInvNotes(e.target.value)}
                  placeholder="Enter findings, guard dispatch notes, or badge revocation confirmation..."
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
                />
              </div>
            </div>
            <div className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex justify-end gap-2">
              <button
                onClick={() => setInvestigatingEvent(null)}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:bg-slate-200"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveInvestigation}
                disabled={isSavingInv}
                className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                {isSavingInv ? 'Saving...' : 'Save Investigation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

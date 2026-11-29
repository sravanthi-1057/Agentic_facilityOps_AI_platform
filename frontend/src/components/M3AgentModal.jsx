import React from 'react';
import {
  Users,
  ShieldCheck,
  CheckCircle2,
  X,
  Clock,
  Sparkles,
  TrendingUp
} from 'lucide-react';

export default function M3AgentModal({
  isOpen,
  onClose,
  agentType = 'occupancy', // 'occupancy' | 'security'
  agentResult,
  isRunning
}) {
  if (!isOpen) return null;

  const isOccupancy = agentType === 'occupancy';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-xs p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div
          className={`px-6 py-5 text-white flex items-center justify-between ${
            isOccupancy
              ? 'bg-gradient-to-r from-slate-900 via-teal-950 to-emerald-950'
              : 'bg-gradient-to-r from-slate-900 via-slate-800 to-rose-950'
          }`}
        >
          <div className="flex items-center gap-3">
            <div
              className={`w-10 h-10 rounded-xl flex items-center justify-center border ${
                isOccupancy
                  ? 'bg-emerald-500/20 border-emerald-400/30 text-emerald-400'
                  : 'bg-rose-500/20 border-rose-400/30 text-rose-400'
              }`}
            >
              {isOccupancy ? <Users className="w-5 h-5" /> : <ShieldCheck className="w-5 h-5" />}
            </div>
            <div>
              <h3 className="text-base font-bold tracking-tight">
                {isOccupancy ? 'LangGraph Occupancy AI Agent' : 'LangGraph Security AI Agent'}
              </h3>
              <p className="text-xs text-slate-300">
                {isOccupancy
                  ? 'Space Utilization Analytics, Overcrowding Detection & ML Occupancy Forecasting'
                  : 'Autonomous Access Log Auditing, Threat Pattern Detection & Incident Escalation'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6">
          {isRunning ? (
            <div className="py-12 flex flex-col items-center justify-center text-center">
              <div
                className={`w-14 h-14 rounded-full border-4 animate-spin mb-4 ${
                  isOccupancy
                    ? 'border-emerald-200 border-t-emerald-600'
                    : 'border-rose-200 border-t-rose-600'
                }`}
              ></div>
              <h4 className="text-sm font-semibold text-slate-800">
                {isOccupancy
                  ? 'Executing LangGraph Occupancy Workflow'
                  : 'Executing LangGraph Security Audit Workflow'}
              </h4>
              <p className="text-xs text-slate-500 mt-1 max-w-sm leading-relaxed">
                {isOccupancy
                  ? 'Ingesting room sensor telemetry, evaluating space utilization, training GradientBoosting occupancy forecaster, and generating insights...'
                  : 'Scanning simulated RFID/card access logs, detecting repeated failures & restricted-area violations, and classifying security incidents...'}
              </p>
            </div>
          ) : agentResult ? (
            <div className="space-y-5">
              {/* Summary Metrics */}
              <div className="grid grid-cols-4 gap-3 bg-slate-50 rounded-xl p-4 border border-slate-200 text-center">
                <div>
                  <div className="text-[11px] text-slate-500 font-medium">Run ID</div>
                  <div className="text-xs font-bold text-slate-800 mt-0.5">{agentResult.run_id}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500 font-medium">Execution Time</div>
                  <div className="text-xs font-bold text-slate-800 mt-0.5">{agentResult.execution_time_ms} ms</div>
                </div>
                {isOccupancy ? (
                  <>
                    <div>
                      <div className="text-[11px] text-slate-500 font-medium">Forecast Accuracy</div>
                      <div className="text-xs font-bold text-emerald-700 mt-0.5">
                        {agentResult.forecast_metrics?.accuracy_pct ?? '—'}%
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500 font-medium">Overcrowded Rooms</div>
                      <div className="text-xs font-bold text-rose-600 mt-0.5">
                        {agentResult.overcrowded_rooms_count ?? 0}
                      </div>
                    </div>
                  </>
                ) : (
                  <>
                    <div>
                      <div className="text-[11px] text-slate-500 font-medium">Logs Audited</div>
                      <div className="text-xs font-bold text-slate-900 mt-0.5">
                        {agentResult.access_logs_reviewed ?? 0}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500 font-medium">Active High/Crit</div>
                      <div className="text-xs font-bold text-rose-600 mt-0.5">
                        {agentResult.summary_stats?.active_high_critical ?? 0}
                      </div>
                    </div>
                  </>
                )}
              </div>

              {/* Insights for Occupancy */}
              {isOccupancy && Array.isArray(agentResult.insights) && agentResult.insights.length > 0 && (
                <div className="bg-emerald-50/70 border border-emerald-200 rounded-xl p-3.5">
                  <div className="text-[11px] font-bold text-emerald-800 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    Actionable Space Insights
                  </div>
                  <ul className="space-y-1 text-xs text-emerald-900">
                    {agentResult.insights.map((ins, i) => (
                      <li key={i} className="flex items-start gap-1.5">
                        <span className="text-emerald-600 font-bold">•</span>
                        <span>{ins}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Execution Trace */}
              <div>
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2.5">
                  Workflow Execution Trace ({agentResult.steps?.length || 0} Nodes)
                </h4>
                <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                  {agentResult.steps?.map((step, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-3 p-3 rounded-xl border border-slate-200/80 bg-white"
                    >
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-slate-800 truncate">{step.node}</span>
                          <span className="text-[10px] font-mono text-slate-400 flex items-center gap-1 shrink-0">
                            <Clock className="w-3 h-3" />
                            {step.duration_ms} ms
                          </span>
                        </div>
                        <p className="text-xs text-slate-600 mt-0.5 leading-snug">{step.summary}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="py-8 text-center text-xs text-slate-500">No execution trace available.</div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

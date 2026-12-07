import React from 'react';
import {
  DollarSign,
  Network,
  CheckCircle2,
  XCircle,
  X,
  Clock,
  Sparkles,
  AlertTriangle
} from 'lucide-react';

export default function M4OrchestrationModal({
  isOpen,
  onClose,
  mode = 'orchestration', // 'orchestration' | 'cost'
  result,
  isRunning
}) {
  if (!isOpen) return null;
  const isOrch = mode === 'orchestration';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-xs p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full shadow-2xl border border-slate-100 overflow-hidden">
        <div
          className={`px-6 py-5 text-white flex items-center justify-between ${
            isOrch
              ? 'bg-gradient-to-r from-slate-900 via-indigo-950 to-emerald-950'
              : 'bg-gradient-to-r from-slate-900 via-emerald-950 to-teal-950'
          }`}
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/20 border border-emerald-400/30 flex items-center justify-center text-emerald-400">
              {isOrch ? <Network className="w-5 h-5" /> : <DollarSign className="w-5 h-5" />}
            </div>
            <div>
              <h3 className="text-base font-bold tracking-tight">
                {isOrch ? 'Facility Intelligence Cross-Agent Orchestrator' : 'LangGraph Cost Optimization AI Agent'}
              </h3>
              <p className="text-xs text-slate-300">
                {isOrch
                  ? 'Coordinating Energy, Maintenance, Occupancy, Security & Cost Optimization Agents'
                  : '10-Node Financial Analysis, ROI / Payback Modeling & Deduplicated Savings Pipeline'}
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

        <div className="p-6 max-h-[75vh] overflow-y-auto">
          {isRunning ? (
            <div className="py-12 flex flex-col items-center justify-center text-center">
              <div className="w-14 h-14 rounded-full border-4 border-emerald-200 border-t-emerald-600 animate-spin mb-4"></div>
              <h4 className="text-sm font-semibold text-slate-800">
                {isOrch ? 'Orchestrating Multi-Agent Intelligence Pipeline' : 'Executing 10-Node Cost Optimization Workflow'}
              </h4>
              <p className="text-xs text-slate-500 mt-1 max-w-sm leading-relaxed">
                {isOrch
                  ? 'Invoking domain agents, synthesizing cross-domain patterns, computing Facility Health Scores, and updating financial recommendations...'
                  : 'Analyzing energy tariffs, maintenance risk exposure, space utilization, ROI, and payback periods...'}
              </p>
            </div>
          ) : result ? (
            <div className="space-y-5">
              {/* Summary Strip */}
              <div className="grid grid-cols-4 gap-3 bg-slate-50 rounded-xl p-4 border border-slate-200 text-center">
                <div>
                  <div className="text-[11px] text-slate-500 font-medium">Run ID</div>
                  <div className="text-xs font-bold text-slate-800 mt-0.5">{result.run_id}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500 font-medium">Status</div>
                  <div className="text-xs font-bold text-emerald-700 mt-0.5">{result.status}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500 font-medium">Duration</div>
                  <div className="text-xs font-bold text-slate-800 mt-0.5">{result.execution_time_ms} ms</div>
                </div>
                {isOrch ? (
                  <div>
                    <div className="text-[11px] text-slate-500 font-medium">Portfolio Health</div>
                    <div className="text-xs font-bold text-indigo-700 mt-0.5">
                      {result.health_scores?.overall_portfolio_score ?? '—'}/100
                    </div>
                  </div>
                ) : (
                  <div>
                    <div className="text-[11px] text-slate-500 font-medium">Annual Savings</div>
                    <div className="text-xs font-bold text-emerald-700 mt-0.5">
                      ${(result.financial_overview?.estimated_annual_savings ?? 0).toLocaleString()}
                    </div>
                  </div>
                )}
              </div>

              {/* Cross-Domain Patterns (Orchestration mode) */}
              {isOrch && Array.isArray(result.cross_domain_patterns) && result.cross_domain_patterns.length > 0 && (
                <div className="bg-indigo-50/70 border border-indigo-200 rounded-xl p-3.5">
                  <div className="text-[11px] font-bold text-indigo-900 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    Cross-Domain Operational Patterns
                  </div>
                  <div className="space-y-2">
                    {result.cross_domain_patterns.map((p, i) => (
                      <div key={i} className="text-xs text-indigo-950 bg-white/80 rounded-lg p-2.5 border border-indigo-100">
                        <div className="font-bold">{p.pattern} <span className="text-[10px] text-indigo-600">({p.severity})</span></div>
                        <div className="text-slate-600 mt-0.5">{p.insight}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Individual Agent Results (Orchestration mode) */}
              {isOrch && Array.isArray(result.agent_results) && result.agent_results.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                    Agent Execution Results ({result.agent_results.length})
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {result.agent_results.map((ar, idx) => (
                      <div key={idx} className="p-3 rounded-xl border border-slate-200 bg-white text-xs">
                        <div className="flex items-center justify-between font-bold text-slate-800">
                          <span className="capitalize flex items-center gap-1.5">
                            {ar.status === 'SUCCESS' ? (
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                            ) : (
                              <XCircle className="w-3.5 h-3.5 text-rose-600" />
                            )}
                            {ar.agent_name.replace('_', ' ')}
                          </span>
                          <span className="text-[10px] font-mono text-slate-400">{ar.duration_ms} ms</span>
                        </div>
                        <p className="text-[11px] text-slate-600 mt-1">{ar.summary}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* LangGraph Steps */}
              <div>
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                  LangGraph Execution Trace ({result.steps?.length || 0} Nodes)
                </h4>
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {result.steps?.map((step, idx) => (
                    <div key={idx} className="flex items-start gap-3 p-3 rounded-xl border border-slate-200/80 bg-white">
                      {step.status === 'WARNING' ? (
                        <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                      ) : (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      )}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-slate-800 truncate">{step.node}</span>
                          <span className="text-[10px] font-mono text-slate-400 flex items-center gap-1 shrink-0">
                            <Clock className="w-3 h-3" />
                            {step.duration_ms} ms
                          </span>
                        </div>
                        <p className="text-xs text-slate-600 mt-0.5">{step.summary}</p>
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

import React, { useState, useEffect, useCallback } from 'react';
import {
  FileText,
  Download,
  FileSpreadsheet,
  PlusCircle,
  Eye,
  Calendar,
  Building2,
  X
} from 'lucide-react';
import { api } from '../services/api';

export default function FacilityReportsPage({ selectedFacility = 'all' }) {
  const [facilityFilter, setFacilityFilter] = useState(selectedFacility);
  const [category, setCategory] = useState('executive_summary');
  const [startDate, setStartDate] = useState(() => {
    const d = new Date(Date.now() - 30 * 86400000);
    return d.toISOString().slice(0, 10);
  });
  const [endDate, setEndDate] = useState(() => new Date().toISOString().slice(0, 10));

  const [reports, setReports] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [selectedReport, setSelectedReport] = useState(null);

  useEffect(() => {
    setFacilityFilter(selectedFacility);
  }, [selectedFacility]);

  const loadReports = useCallback(async () => {
    setIsLoading(true);
    try {
      const list = await api.getReports(facilityFilter, 'all');
      setReports(list || []);
    } catch (err) {
      console.error('Failed to load reports:', err);
    } finally {
      setIsLoading(false);
    }
  }, [facilityFilter]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setIsGenerating(true);
    try {
      const created = await api.generateReport({
        facility_id: facilityFilter,
        report_category: category,
        start_date: startDate,
        end_date: endDate
      });
      setSelectedReport(created);
      await loadReports();
    } catch (err) {
      console.error('Failed to generate report:', err);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleViewReport = async (reportId) => {
    try {
      const detail = await api.getReportDetail(reportId);
      setSelectedReport(detail);
    } catch (err) {
      console.error('Failed to load report detail:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Generator Form */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <FileText className="w-5 h-5 text-emerald-600" />
              Facility Intelligence Reports & Exports
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Generate audit-ready operational reports from live persisted telemetry and export as CSV or PDF.
            </p>
          </div>
          <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 border border-amber-200 self-start">
            Simulated Tariffs & Telemetry Labeled
          </span>
        </div>

        <form onSubmit={handleGenerate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs items-end">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Facility</label>
            <select
              value={facilityFilter}
              onChange={(e) => setFacilityFilter(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
            >
              <option value="all">All Facilities</option>
              <option value="FAC-001">FAC-001 (Main Tech Tower)</option>
              <option value="FAC-002">FAC-002 (Innovation & R&D Hub)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Report Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
            >
              <option value="executive_summary">Executive Operational Summary</option>
              <option value="energy">Energy Consumption & Cost</option>
              <option value="maintenance">Maintenance Costs & Asset Health</option>
              <option value="occupancy">Occupancy Utilization</option>
              <option value="security">Security Incidents</option>
              <option value="cost_optimization">Cost Optimization & ROI</option>
              <option value="health_scores">Facility Health Scores</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 bg-slate-50"
            />
          </div>

          <button
            type="submit"
            disabled={isGenerating}
            className="flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg font-semibold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs transition-colors h-[34px]"
          >
            <PlusCircle className="w-4 h-4" />
            <span>{isGenerating ? 'Generating...' : 'Generate Report'}</span>
          </button>
        </form>
      </div>

      {/* Reports History Table */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-1">Generated Intelligence Reports</h3>
        <p className="text-xs text-slate-500 mb-4">Download structured CSV datasets or formatted multi-page PDF briefings</p>

        {isLoading ? (
          <div className="py-10 text-center text-xs text-slate-500">Loading reports...</div>
        ) : reports.length === 0 ? (
          <div className="py-10 text-center text-xs text-slate-500">
            No reports generated yet. Use the form above to generate your first Facility Intelligence Report.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 font-semibold">Report ID & Title</th>
                  <th className="py-2 font-semibold">Facility</th>
                  <th className="py-2 font-semibold">Date Range</th>
                  <th className="py-2 font-semibold">Generated (UTC)</th>
                  <th className="py-2 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.map((rpt) => (
                  <tr key={rpt.report_id} className="hover:bg-slate-50">
                    <td className="py-3 pr-3">
                      <div className="font-bold text-slate-900">{rpt.title}</div>
                      <div className="text-[11px] font-mono text-slate-500">
                        {rpt.report_id} • {rpt.report_category}
                      </div>
                    </td>
                    <td className="py-3 font-semibold text-slate-700">{rpt.facility_id}</td>
                    <td className="py-3 font-mono text-slate-600 text-[11px]">
                      {rpt.start_date} → {rpt.end_date}
                    </td>
                    <td className="py-3 font-mono text-slate-500 text-[11px]">
                      {rpt.generated_at ? new Date(rpt.generated_at).toLocaleString() : '—'}
                    </td>
                    <td className="py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          onClick={() => handleViewReport(rpt.report_id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          View
                        </button>
                        <a
                          href={api.getReportDownloadUrl(rpt.report_id, 'csv')}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 font-semibold"
                        >
                          <FileSpreadsheet className="w-3.5 h-3.5" />
                          CSV
                        </a>
                        <a
                          href={api.getReportDownloadUrl(rpt.report_id, 'pdf')}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white font-semibold"
                        >
                          <Download className="w-3.5 h-3.5" />
                          PDF
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Report Preview Modal */}
      {selectedReport && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold">{selectedReport.title}</h4>
                <p className="text-[11px] text-slate-300">
                  {selectedReport.report_id} • {selectedReport.facility_id} • {selectedReport.start_date} to {selectedReport.end_date}
                </p>
              </div>
              <button onClick={() => setSelectedReport(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5 space-y-4 text-xs max-h-[70vh] overflow-y-auto">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
                <div className="font-bold text-slate-900 mb-1">Executive Summary</div>
                {selectedReport.summary}
              </div>

              {selectedReport.payload?.kpis && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                  <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-slate-500">Monthly Cost</div>
                    <div className="font-bold text-slate-900">
                      ${selectedReport.payload.kpis.total_estimated_operating_cost?.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200">
                    <div className="text-emerald-700">Annual Savings</div>
                    <div className="font-bold text-emerald-800">
                      ${selectedReport.payload.kpis.estimated_annual_savings?.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-slate-500">Portfolio Health</div>
                    <div className="font-bold text-slate-900">
                      {selectedReport.payload.health_scores?.overall_portfolio_score}/100
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-slate-500">Active Recs</div>
                    <div className="font-bold text-slate-900">
                      {selectedReport.payload.kpis.active_recommendations_count}
                    </div>
                  </div>
                </div>
              )}

              <div className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
                {selectedReport.payload?.data_disclaimer}
              </div>
            </div>
            <div className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex justify-between items-center">
              <div className="flex gap-2">
                <a
                  href={api.getReportDownloadUrl(selectedReport.report_id, 'csv')}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 text-white hover:bg-emerald-700"
                >
                  Download CSV
                </a>
                <a
                  href={api.getReportDownloadUrl(selectedReport.report_id, 'pdf')}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800"
                >
                  Download PDF
                </a>
              </div>
              <button
                onClick={() => setSelectedReport(null)}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:bg-slate-200"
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

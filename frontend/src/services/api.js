import axios from 'axios';

const API_BASE = 'https://agentic-facilityops-ai-platform-spjn.onrender.com/api';
export const api = {
  // System Health & Info
  getHealth: async () => {
    const res = await axios.get(`${API_BASE}/health`);
    return res.data;
  },

  // Facilities & Meters
  getFacilities: async () => {
    const res = await axios.get(`${API_BASE}/facilities`);
    return res.data;
  },

  // Energy Summary KPIs
  getEnergySummary: async (facilityId = 'all', days = 30) => {
    const res = await axios.get(`${API_BASE}/energy/summary`, {
      params: { facility_id: facilityId, days }
    });
    return res.data;
  },

  // Timeseries Consumption
  getEnergyConsumption: async (facilityId = 'all', floor = 'all', interval = 'hourly', days = 30) => {
    const res = await axios.get(`${API_BASE}/energy/consumption`, {
      params: { facility_id: facilityId, floor, interval, days }
    });
    return res.data;
  },

  // Subsystem & Floor Distribution
  getEnergyDistribution: async (facilityId = 'all', days = 30) => {
    const res = await axios.get(`${API_BASE}/energy/distribution`, {
      params: { facility_id: facilityId, days }
    });
    return res.data;
  },

  // Detected Anomalies
  getAnomalies: async (facilityId = 'all', severity = 'all', limit = 50) => {
    const res = await axios.get(`${API_BASE}/energy/anomalies`, {
      params: { facility_id: facilityId, severity, limit }
    });
    return res.data;
  },

  // Recommendations
  getRecommendations: async (priority = 'all', limit = 20) => {
    const res = await axios.get(`${API_BASE}/energy/recommendations`, {
      params: { priority, limit }
    });
    return res.data;
  },

  // Baseline Forecast
  getForecast: async (facilityId = 'all', daysAhead = 7) => {
    const res = await axios.get(`${API_BASE}/energy/forecast`, {
      params: { facility_id: facilityId, days_ahead: daysAhead }
    });
    return res.data;
  },

  // Upload CSV Telemetry
  uploadCsv: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await axios.post(`${API_BASE}/energy/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },

  // Seed / Re-simulate IoT Data
  seedData: async (days = 35) => {
    const res = await axios.post(`${API_BASE}/energy/seed`, null, {
      params: { days }
    });
    return res.data;
  },

  // Execute LangGraph Energy Agent
  triggerAgent: async (facilityId = 'all', lookbackDays = 14) => {
    const res = await axios.post(`${API_BASE}/energy/analyze`, {
      facility_id: facilityId,
      lookback_days: lookbackDays
    });
    return res.data;
  },

  // Agent Execution Logs
  getAgentLogs: async (limit = 20) => {
    const res = await axios.get(`${API_BASE}/energy/agent-logs`, {
      params: { limit }
    });
    return res.data;
  },

  // ==========================================
  // MILESTONE 2: PREDICTIVE MAINTENANCE APIS
  // ==========================================

  // Maintenance Fleet KPIs (supports string or { facility_id })
  getMaintenanceKPIs: async (facilityIdOrParams = 'all') => {
    const params = typeof facilityIdOrParams === 'object' && facilityIdOrParams !== null
      ? facilityIdOrParams
      : { facility_id: facilityIdOrParams || 'all' };
    const res = await axios.get(`${API_BASE}/maintenance/kpis`, { params });
    return res.data;
  },

  getMaintenanceKpis: async (facilityIdOrParams = 'all') => {
    const params = typeof facilityIdOrParams === 'object' && facilityIdOrParams !== null
      ? facilityIdOrParams
      : { facility_id: facilityIdOrParams || 'all' };
    const res = await axios.get(`${API_BASE}/maintenance/kpis`, { params });
    return res.data;
  },

  // Assets List with Filters
  getMaintenanceAssets: async (params = {}) => {
    const res = await axios.get(`${API_BASE}/maintenance/assets`, { params });
    return res.data;
  },

  getAssets: async (params = {}) => {
    const res = await axios.get(`${API_BASE}/maintenance/assets`, { params });
    return res.data;
  },

  // Asset Full Detail
  getAssetDetail: async (assetId) => {
    const res = await axios.get(`${API_BASE}/maintenance/assets/${assetId}`);
    return res.data;
  },

  // Asset Sensor Readings Time-Series
  getAssetReadings: async (assetId, limit = 50) => {
    const res = await axios.get(`${API_BASE}/maintenance/assets/${assetId}/readings`, {
      params: { limit }
    });
    return res.data;
  },

  // Predictive Maintenance Predictions (supports string or { facility_id, risk_level })
  getMaintenancePredictions: async (facilityIdOrParams = 'all', riskLevel = 'all', limit = 50) => {
    let params = {};
    if (typeof facilityIdOrParams === 'object' && facilityIdOrParams !== null) {
      params = { facility_id: 'all', risk_level: 'all', limit: 50, ...facilityIdOrParams };
    } else {
      params = { facility_id: facilityIdOrParams || 'all', risk_level: riskLevel || 'all', limit };
    }
    const res = await axios.get(`${API_BASE}/maintenance/predictions`, { params });
    return res.data;
  },

  // Maintenance Alerts
  getMaintenanceAlerts: async (params = {}) => {
    const res = await axios.get(`${API_BASE}/maintenance/alerts`, { params });
    return res.data;
  },

  // Acknowledge Alert
  acknowledgeAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/maintenance/alerts/${alertId}/acknowledge`);
    return res.data;
  },

  acknowledgeMaintenanceAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/maintenance/alerts/${alertId}/acknowledge`);
    return res.data;
  },

  // Resolve Alert
  resolveAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/maintenance/alerts/${alertId}/resolve`);
    return res.data;
  },

  resolveMaintenanceAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/maintenance/alerts/${alertId}/resolve`);
    return res.data;
  },

  // Maintenance Work Orders / Schedules
  getMaintenanceSchedules: async (params = {}) => {
    const res = await axios.get(`${API_BASE}/maintenance/schedules`, { params });
    return res.data;
  },

  // Create Work Order
  createMaintenanceSchedule: async (payload) => {
    const res = await axios.post(`${API_BASE}/maintenance/schedules`, payload);
    return res.data;
  },

  // Update Work Order
  updateMaintenanceSchedule: async (scheduleId, payload) => {
    const res = await axios.put(`${API_BASE}/maintenance/schedules/${scheduleId}`, payload);
    return res.data;
  },

  // Complete Work Order
  completeMaintenanceSchedule: async (scheduleId, notes = '') => {
    const res = await axios.post(`${API_BASE}/maintenance/schedules/${scheduleId}/complete`, { notes });
    return res.data;
  },

  // Refresh Sensor Telemetry
  refreshAssetTelemetry: async () => {
    const res = await axios.post(`${API_BASE}/maintenance/telemetry/refresh`);
    return res.data;
  },

  refreshAssetSensors: async () => {
    const res = await axios.post(`${API_BASE}/maintenance/telemetry/refresh`);
    return res.data;
  },

  // Execute LangGraph Maintenance Agent
  triggerMaintenanceAgent: async (facilityIdOrParams = 'all') => {
    const facility_id = typeof facilityIdOrParams === 'object' && facilityIdOrParams !== null
      ? (facilityIdOrParams.facility_id || 'all')
      : (facilityIdOrParams || 'all');
    const res = await axios.post(`${API_BASE}/maintenance/analyze`, null, {
      params: { facility_id }
    });
    return res.data;
  },

  // Maintenance Agent Execution Logs
  getMaintenanceAgentLogs: async (limit = 20) => {
    const res = await axios.get(`${API_BASE}/maintenance/agent-logs`, {
      params: { limit }
    });
    return res.data;
  },

  // ============================================================================
  // MILESTONE 3: OCCUPANCY & SECURITY INTELLIGENCE APIs
  // ============================================================================

  getOccupancyStats: async (facilityId = 'all') => {
    const res = await axios.get(`${API_BASE}/occupancy/stats`, {
      params: { facility_id: facilityId }
    });
    return res.data;
  },

  getOccupancyRooms: async (facilityId = 'all', floor = 'all', zone = 'all') => {
    const res = await axios.get(`${API_BASE}/occupancy/rooms`, {
      params: { facility_id: facilityId, floor, zone }
    });
    return res.data;
  },

  getOccupancyTrends: async (facilityId = 'all', hours = 72) => {
    const res = await axios.get(`${API_BASE}/occupancy/trends`, {
      params: { facility_id: facilityId, hours }
    });
    return res.data;
  },

  getSpaceUtilization: async (facilityId = 'all') => {
    const res = await axios.get(`${API_BASE}/occupancy/utilization`, {
      params: { facility_id: facilityId }
    });
    return res.data;
  },

  getOccupancyHeatmap: async (facilityId = 'all') => {
    const res = await axios.get(`${API_BASE}/occupancy/heatmap`, {
      params: { facility_id: facilityId }
    });
    return res.data;
  },

  getOccupancyForecasts: async (facilityId = 'all', horizonHours = 24) => {
    const res = await axios.get(`${API_BASE}/occupancy/forecasts`, {
      params: { facility_id: facilityId, horizon_hours: horizonHours }
    });
    return res.data;
  },

  getOccupancyAlerts: async (facilityId = 'all', severity = 'all', status = 'all') => {
    const res = await axios.get(`${API_BASE}/occupancy/alerts`, {
      params: { facility_id: facilityId, severity, status }
    });
    return res.data;
  },

  acknowledgeOccupancyAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/occupancy/alerts/${alertId}/acknowledge`);
    return res.data;
  },

  resolveOccupancyAlert: async (alertId) => {
    const res = await axios.post(`${API_BASE}/occupancy/alerts/${alertId}/resolve`);
    return res.data;
  },

  simulateOccupancyTick: async () => {
    const res = await axios.post(`${API_BASE}/occupancy/simulate`);
    return res.data;
  },

  triggerOccupancyAgent: async (facilityId = 'all', forecastHours = 24) => {
    const res = await axios.post(`${API_BASE}/occupancy/analyze`, {
      facility_id: facilityId,
      forecast_hours: forecastHours
    });
    return res.data;
  },

  getSecuritySummary: async (facilityId = 'all') => {
    const res = await axios.get(`${API_BASE}/security/summary`, {
      params: { facility_id: facilityId }
    });
    return res.data;
  },

  getSecurityEvents: async (facilityId = 'all', severity = 'all', status = 'all', limit = 100) => {
    const res = await axios.get(`${API_BASE}/security/events`, {
      params: { facility_id: facilityId, severity, status, limit }
    });
    return res.data;
  },

  updateSecurityEvent: async (eventId, status, investigationNotes = null) => {
    const res = await axios.patch(`${API_BASE}/security/events/${eventId}`, {
      status,
      investigation_notes: investigationNotes
    });
    return res.data;
  },

  acknowledgeSecurityAlert: async (eventId) => {
    const res = await axios.post(`${API_BASE}/security/alerts/${eventId}/acknowledge`);
    return res.data;
  },

  resolveSecurityAlert: async (eventId) => {
    const res = await axios.post(`${API_BASE}/security/alerts/${eventId}/resolve`);
    return res.data;
  },

  ingestAccessEvent: async (payload) => {
    const res = await axios.post(`${API_BASE}/security/access-events`, payload);
    return res.data;
  },

  validateAccess: async (payload) => {
    const res = await axios.post(`${API_BASE}/security/validate-access`, payload);
    return res.data;
  },

  getAccessLogs: async (facilityId = 'all', accessStatus = 'all', limit = 100) => {
    const res = await axios.get(`${API_BASE}/security/access-logs`, {
      params: { facility_id: facilityId, access_status: accessStatus, limit }
    });
    return res.data;
  },

  getUnauthorizedAttempts: async (facilityId = 'all', limit = 100) => {
    const res = await axios.get(`${API_BASE}/security/unauthorized`, {
      params: { facility_id: facilityId, limit }
    });
    return res.data;
  },

  getAuthorizedUsers: async () => {
    const res = await axios.get(`${API_BASE}/security/users`);
    return res.data;
  },

  triggerSecurityAgent: async (facilityId = 'all', lookbackHours = 24) => {
    const res = await axios.post(`${API_BASE}/security/analyze`, {
      facility_id: facilityId,
      lookback_hours: lookbackHours
    });
    return res.data;
  },

  // ============================================================================
  // MILESTONE 4: COST OPTIMIZATION, ORCHESTRATION, INTELLIGENCE & REPORTS APIs
  // ============================================================================

  getCostOptimizationSummary: async (facilityId = 'all', days = 30, category = 'all', status = 'all') => {
    const res = await axios.get(`${API_BASE}/cost-optimization/summary`, {
      params: { facility_id: facilityId, days, category, status }
    });
    return res.data;
  },

  runCostOptimizationAgent: async (facilityId = 'all', days = 30) => {
    const res = await axios.post(`${API_BASE}/cost-optimization/run`, {
      facility_id: facilityId,
      days
    });
    return res.data;
  },

  getCostRecommendations: async (facilityId = 'all', category = 'all', status = 'all', priority = 'all') => {
    const res = await axios.get(`${API_BASE}/cost-optimization/recommendations`, {
      params: { facility_id: facilityId, category, status, priority }
    });
    return res.data;
  },

  getCostRecommendationDetail: async (recId) => {
    const res = await axios.get(`${API_BASE}/cost-optimization/recommendations/${recId}`);
    return res.data;
  },

  updateCostRecommendation: async (recId, payload) => {
    const res = await axios.patch(`${API_BASE}/cost-optimization/recommendations/${recId}`, payload);
    return res.data;
  },

  getIntelligenceSummary: async (facilityId = 'all', days = 30) => {
    const res = await axios.get(`${API_BASE}/intelligence/summary`, {
      params: { facility_id: facilityId, days }
    });
    return res.data;
  },

  getFacilityHealthScores: async () => {
    const res = await axios.get(`${API_BASE}/intelligence/health-scores`);
    return res.data;
  },

  runOrchestration: async (facilityId = 'all', selectedAgents = null) => {
    const res = await axios.post(`${API_BASE}/orchestration/run`, {
      facility_id: facilityId,
      selected_agents: selectedAgents
    });
    return res.data;
  },

  getOrchestrationHistory: async (facilityId = 'all', limit = 20) => {
    const res = await axios.get(`${API_BASE}/orchestration/history`, {
      params: { facility_id: facilityId, limit }
    });
    return res.data;
  },

  generateReport: async (payload) => {
    const res = await axios.post(`${API_BASE}/reports/generate`, payload);
    return res.data;
  },

  getReports: async (facilityId = 'all', reportCategory = 'all') => {
    const res = await axios.get(`${API_BASE}/reports`, {
      params: { facility_id: facilityId, report_category: reportCategory }
    });
    return res.data;
  },

  getReportDetail: async (reportId) => {
    const res = await axios.get(`${API_BASE}/reports/${reportId}`);
    return res.data;
  },

  getReportDownloadUrl: (reportId, format = 'csv') => {
    return `${API_BASE}/reports/${reportId}/download?format=${format}`;
  }
};

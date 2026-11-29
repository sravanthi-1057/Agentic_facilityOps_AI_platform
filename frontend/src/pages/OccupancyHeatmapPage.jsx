import React, { useState } from 'react';
import {
  LayoutGrid,
  Users,
  Lock,
  AlertTriangle,
  X,
  Filter,
  RefreshCw
} from 'lucide-react';

export default function OccupancyHeatmapPage({
  heatmapData,
  onSimulateTick,
  isSimulating = false
}) {
  const [selectedFloor, setSelectedFloor] = useState('all');
  const [selectedZone, setSelectedZone] = useState('all');
  const [selectedRoom, setSelectedRoom] = useState(null);

  const floors = Array.isArray(heatmapData?.floors) ? heatmapData.floors : [];

  const allRooms = floors.flatMap((f) => f.rooms || []);
  const floorOptions = Array.from(new Set(allRooms.map((r) => r.floor))).sort();
  const zoneOptions = Array.from(new Set(allRooms.map((r) => r.zone))).sort();

  const levelStyles = {
    empty: {
      card: 'bg-slate-50 border-slate-200 hover:border-slate-300',
      badge: 'bg-slate-200 text-slate-700',
      bar: 'bg-slate-400',
      label: 'Empty'
    },
    low: {
      card: 'bg-sky-50/70 border-sky-200 hover:border-sky-400',
      badge: 'bg-sky-100 text-sky-800',
      bar: 'bg-sky-500',
      label: 'Low'
    },
    moderate: {
      card: 'bg-emerald-50/80 border-emerald-200 hover:border-emerald-400',
      badge: 'bg-emerald-100 text-emerald-800',
      bar: 'bg-emerald-500',
      label: 'Optimal'
    },
    high: {
      card: 'bg-amber-50/85 border-amber-300 hover:border-amber-500',
      badge: 'bg-amber-100 text-amber-800',
      bar: 'bg-amber-500',
      label: 'High'
    },
    overcrowded: {
      card: 'bg-rose-50/90 border-rose-300 hover:border-rose-500 ring-1 ring-rose-200',
      badge: 'bg-rose-100 text-rose-800',
      bar: 'bg-rose-600',
      label: 'Overcrowded'
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <LayoutGrid className="w-5 h-5 text-emerald-600" />
            <h2 className="text-lg font-bold text-slate-900">Interactive Floor & Zone Occupancy Heatmap</h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Click any room tile to inspect real-time occupancy, visitor headcount, and capacity status.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 text-xs">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={selectedFloor}
              onChange={(e) => setSelectedFloor(e.target.value)}
              className="bg-transparent font-medium text-slate-700 focus:outline-none"
            >
              <option value="all">All Floors</option>
              {floorOptions.map((fl) => (
                <option key={fl} value={fl}>{fl}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 text-xs">
            <select
              value={selectedZone}
              onChange={(e) => setSelectedZone(e.target.value)}
              className="bg-transparent font-medium text-slate-700 focus:outline-none"
            >
              <option value="all">All Zones</option>
              {zoneOptions.map((zn) => (
                <option key={zn} value={zn}>{zn}</option>
              ))}
            </select>
          </div>

          {onSimulateTick && (
            <button
              onClick={onSimulateTick}
              disabled={isSimulating}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isSimulating ? 'animate-spin' : ''}`} />
              <span>{isSimulating ? 'Refreshing...' : 'Refresh Live Sensors'}</span>
            </button>
          )}
        </div>
      </div>

      {/* Color Legend */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-3 flex flex-wrap items-center gap-4 text-xs">
        <span className="font-semibold text-slate-600">Occupancy Legend:</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-slate-400"></span> Empty (0%)</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-sky-500"></span> Low (&lt;40%)</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-emerald-500"></span> Optimal (40–79%)</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-amber-500"></span> High (80–100%)</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-rose-600"></span> Overcrowded (&gt;100%)</span>
      </div>

      {/* Floor Groups */}
      {floors.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-xs text-slate-500">
          No room heatmap data available for the current filter.
        </div>
      ) : (
        <div className="space-y-6">
          {floors.map((group) => {
            const visibleRooms = (group.rooms || []).filter((r) => {
              const matchFloor = selectedFloor === 'all' || r.floor === selectedFloor;
              const matchZone = selectedZone === 'all' || r.zone === selectedZone;
              return matchFloor && matchZone;
            });
            if (visibleRooms.length === 0) return null;

            return (
              <div key={group.group_label} className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-bold text-slate-900">{group.group_label}</h3>
                  <span className="text-xs text-slate-500 font-medium">{visibleRooms.length} rooms</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                  {visibleRooms.map((room) => {
                    const style = levelStyles[room.level] || levelStyles.moderate;
                    const barWidth = Math.min(100, Math.max(0, room.utilization_pct));

                    return (
                      <button
                        key={room.room_id}
                        onClick={() => setSelectedRoom(room)}
                        className={`text-left rounded-xl border p-4 transition-all cursor-pointer ${style.card}`}
                      >
                        <div className="flex items-start justify-between gap-2 mb-2">
                          <div className="min-w-0">
                            <div className="text-xs font-bold text-slate-900 truncate flex items-center gap-1.5">
                              {room.is_restricted && <Lock className="w-3.5 h-3.5 text-rose-600 shrink-0" />}
                              <span className="truncate">{room.room_name}</span>
                            </div>
                            <div className="text-[11px] text-slate-500 mt-0.5">{room.zone} • {room.room_id}</div>
                          </div>
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold shrink-0 ${style.badge}`}>
                            {room.utilization_pct}%
                          </span>
                        </div>

                        <div className="flex items-center justify-between text-xs text-slate-700 font-medium mt-3 mb-1.5">
                          <span className="flex items-center gap-1">
                            <Users className="w-3.5 h-3.5 text-slate-500" />
                            {room.current_occupancy} / {room.room_capacity}
                          </span>
                          {room.visitor_occupancy > 0 && (
                            <span className="text-[10px] text-violet-700 bg-violet-100 px-1.5 py-0.5 rounded font-semibold">
                              +{room.visitor_occupancy} visitors
                            </span>
                          )}
                        </div>

                        <div className="w-full h-2 bg-white/80 rounded-full overflow-hidden border border-slate-200/70">
                          <div className={`h-full rounded-full ${style.bar}`} style={{ width: `${barWidth}%` }}></div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Room Detail Modal */}
      {selectedRoom && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h4 className="text-sm font-bold flex items-center gap-2">
                  {selectedRoom.is_restricted && <Lock className="w-4 h-4 text-rose-400" />}
                  {selectedRoom.room_name}
                </h4>
                <p className="text-[11px] text-slate-300">
                  {selectedRoom.facility_id} • {selectedRoom.floor} • Zone: {selectedRoom.zone}
                </p>
              </div>
              <button
                onClick={() => setSelectedRoom(null)}
                className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-white/10"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5 space-y-4 text-xs">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                  <div className="text-slate-500">Current</div>
                  <div className="text-lg font-bold text-slate-900">{selectedRoom.current_occupancy}</div>
                </div>
                <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                  <div className="text-slate-500">Capacity</div>
                  <div className="text-lg font-bold text-slate-900">{selectedRoom.room_capacity}</div>
                </div>
                <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                  <div className="text-slate-500">Utilization</div>
                  <div className="text-lg font-bold text-emerald-700">{selectedRoom.utilization_pct}%</div>
                </div>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-slate-100">
                <span className="text-slate-500">Visitors Present</span>
                <span className="font-semibold text-slate-800">{selectedRoom.visitor_occupancy}</span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-slate-100">
                <span className="text-slate-500">Access Restriction</span>
                <span className={`font-semibold ${selectedRoom.is_restricted ? 'text-rose-600' : 'text-emerald-600'}`}>
                  {selectedRoom.is_restricted ? 'Restricted Security Zone' : 'General Access'}
                </span>
              </div>
              {selectedRoom.utilization_pct > 100 && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
                  <span>Capacity exceeded! Redirect overflow occupants and increase zone ventilation.</span>
                </div>
              )}
            </div>
            <div className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex justify-end">
              <button
                onClick={() => setSelectedRoom(null)}
                className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800"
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

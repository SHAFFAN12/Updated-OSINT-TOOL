'use client';

import React from 'react';
import { 
  ShieldAlert, 
  LayoutDashboard, 
  Search, 
  Filter, 
  BarChart3, 
  Database, 
  Settings,
  Server,
  Activity,
  ChevronRight
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab, dbStatus }) {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'search', label: 'Keyword Search', icon: Search },
    { id: 'results', label: 'Search Results', icon: Filter },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'database', label: 'Database', icon: Database },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <aside className="w-64 bg-white border-r border-slate-200/90 flex flex-col justify-between h-screen sticky top-0 shrink-0 select-none shadow-[2px_0_12px_rgba(0,0,0,0.02)]">
      {/* Top Logo & Branding */}
      <div>
        <div className="p-6 border-b border-slate-100 flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 text-white shadow-md shadow-indigo-500/20 shrink-0">
            <ShieldAlert size={22} />
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-tight text-slate-900 leading-tight">AEGIS OSINT</h1>
            <p className="text-[11px] text-slate-400 font-semibold tracking-wide uppercase">Threat Engine</p>
          </div>
        </div>

        {/* Navigation Section */}
        <div className="px-3 py-6 space-y-1.5">
          <p className="px-3 text-[10px] font-mono uppercase font-bold text-slate-400 tracking-wider mb-2">
            Main Menu
          </p>
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all group ${
                  isActive
                    ? 'bg-gradient-to-r from-sky-50 to-indigo-50 text-indigo-700 font-bold shadow-sm border border-indigo-100/80'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon size={17} className={isActive ? 'text-indigo-600' : 'text-slate-400 group-hover:text-slate-600'} />
                  <span>{tab.label}</span>
                </div>
                {isActive && <ChevronRight size={14} className="text-indigo-500" />}
              </button>
            );
          })}
        </div>
      </div>

      {/* Bottom System Status Widget */}
      <div className="p-4 m-3 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2.5">
        <div className="flex items-center justify-between text-xs font-mono">
          <span className="text-slate-500 flex items-center gap-1.5 font-medium">
            <Server size={13} className="text-indigo-600" /> Database:
          </span>
          <span className="font-bold text-emerald-600 text-[11px]">{dbStatus || 'PostgreSQL'}</span>
        </div>
        <div className="flex items-center justify-between text-xs font-mono border-t border-slate-200/60 pt-2">
          <span className="text-slate-500 flex items-center gap-1.5 font-medium">
            <Activity size={13} className="text-emerald-500" /> Telemetry:
          </span>
          <div className="flex items-center gap-1.5">
            <span className="pulse-dot"></span>
            <span className="font-bold text-emerald-600 text-[11px]">ACTIVE</span>
          </div>
        </div>
      </div>
    </aside>
  );
}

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
  Server
} from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, dbStatus }) {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'search', label: 'Keyword Search', icon: Search },
    { id: 'results', label: 'Search Results', icon: Filter },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'database', label: 'DB Inspector', icon: Database },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <header className="glass-nav sticky top-0 z-40 w-full px-6 py-3.5">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        {/* Brand Header */}
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
            <ShieldAlert size={22} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-slate-900">AEGIS OSINT INTELLIGENCE</h1>
              <span className="px-2 py-0.5 text-[10px] font-mono font-bold bg-sky-50 text-sky-700 border border-sky-200 rounded">
                ENTERPRISE
              </span>
            </div>
            <p className="text-xs text-slate-500 font-medium">Cross-Platform Threat Intelligence & Analysis</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="flex items-center gap-1 bg-slate-100 p-1.5 rounded-xl border border-slate-200 overflow-x-auto">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
                  isActive
                    ? 'bg-white text-sky-700 shadow-sm font-bold border border-slate-200/60'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/50'
                }`}
              >
                <Icon size={15} />
                {tab.label}
              </button>
            );
          })}
        </nav>

        {/* Live System Status */}
        <div className="hidden lg:flex items-center gap-3 font-mono text-xs">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
            <Server size={14} className="text-sky-600" />
            <span className="text-slate-500">Engine:</span>
            <span className="text-emerald-700 font-semibold">{dbStatus || 'PostgreSQL'}</span>
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
            <span className="pulse-dot"></span>
            <span className="text-slate-500">Feed:</span>
            <span className="text-emerald-600 font-bold">Active</span>
          </div>
        </div>
      </div>
    </header>
  );
}

'use client';

import React, { useState } from 'react';
import { Settings, Server, Database, Save, CheckCircle2 } from 'lucide-react';

export default function SettingsView({ dbStatus }) {
  const [apiUrl, setApiUrl] = useState('http://localhost:8000/api/v1');
  const [dbUrl, setDbUrl] = useState('mongodb://localhost:27017/osint_threat_intelligence');
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="glass-card p-6 border-l-4 border-l-emerald-600">
        <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
          <Settings className="text-emerald-600" size={22} />
          System Settings & Database Config
        </h2>
        <p className="text-sm text-slate-500 mt-1">
          Configure FastAPI REST API endpoints and MongoDB connection strings.
        </p>
      </div>

      {saved && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-mono flex items-center gap-2 font-semibold">
          <CheckCircle2 size={16} />
          Settings successfully updated.
        </div>
      )}

      <form onSubmit={handleSave} className="glass-card p-6 space-y-5">
        <div>
          <label className="block text-xs font-mono font-bold uppercase text-slate-700 mb-2 flex items-center gap-2">
            <Server size={15} className="text-indigo-600" />
            FastAPI Backend Endpoint URL
          </label>
          <input
            type="text"
            value={apiUrl}
            onChange={(e) => setApiUrl(e.target.value)}
            className="input-cyber text-xs font-mono"
          />
        </div>

        <div>
          <label className="block text-xs font-mono font-bold uppercase text-slate-700 mb-2 flex items-center gap-2">
            <Database size={15} className="text-emerald-600" />
            MongoDB Connection URI (Local / Atlas)
          </label>
          <input
            type="text"
            value={dbUrl}
            onChange={(e) => setDbUrl(e.target.value)}
            className="input-cyber text-xs font-mono"
          />
          <span className="text-[11px] text-slate-400 font-mono mt-1 block">
            Supports local <code className="text-emerald-700 font-semibold">mongodb://localhost:27017</code> or cloud Atlas <code className="text-emerald-700 font-semibold">mongodb+srv://...</code>
          </span>
        </div>

        <div className="pt-4 border-t border-slate-100 flex justify-end">
          <button type="submit" className="btn-cyber bg-emerald-600 hover:bg-emerald-700 text-xs">
            <Save size={14} />
            Save Configuration
          </button>
        </div>
      </form>
    </div>
  );
}

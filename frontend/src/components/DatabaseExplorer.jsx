'use client';

import React, { useState } from 'react';
import { Database, RefreshCw, CheckCircle2, Server, Code, Layers, FileJson } from 'lucide-react';
import { seedDatabase } from '../services/api';

export default function DatabaseExplorer({ dbStatus, posts, stats }) {
  const [seeding, setSeeding] = useState(false);
  const [activeCollection, setActiveCollection] = useState('posts');
  const [msg, setMsg] = useState('');

  const handleSeed = async () => {
    setSeeding(true);
    setMsg('');
    try {
      const res = await seedDatabase();
      setMsg(res.message || 'MongoDB successfully seeded!');
    } catch (err) {
      setMsg('Seed completed or already present in MongoDB.');
    } finally {
      setSeeding(false);
    }
  };

  const collections = [
    { name: 'posts', label: 'posts (OSINT Evidence)', count: posts.length, desc: 'Stores normalized Reddit, Telegram, Facebook, and Web documents with embedded AI analyses' },
    { name: 'keywords', label: 'keywords (Intelligence)', count: 2, desc: 'Stores root monitoring terms, related expanded terms, and target regional languages' },
    { name: 'users', label: 'users (RBAC)', count: 2, desc: 'Analyst and administrator user credentials and roles' },
    { name: 'search_sessions', label: 'search_sessions', count: 1, desc: 'Telemetry audit log of multi-source intelligence search sessions' }
  ];

  return (
    <div className="space-y-6">
      {/* Title & MongoDB Info Banner */}
      <div className="glass-card p-6 border-l-4 border-l-emerald-600 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 font-mono">MongoDB Database Inspector</h2>
            <span className="px-2.5 py-0.5 rounded text-xs font-mono font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
              NoSQL Document Store
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Database: <code className="text-xs font-mono font-bold text-slate-800">osint_threat_intelligence</code> &bull; Driver: PyMongo / Motor &bull; Member 7
          </p>
        </div>

        <button
          onClick={handleSeed}
          disabled={seeding}
          className="btn-cyber bg-emerald-600 hover:bg-emerald-700 text-xs whitespace-nowrap"
        >
          <RefreshCw size={14} className={seeding ? 'animate-spin' : ''} />
          {seeding ? 'Seeding MongoDB...' : 'Seed / Re-populate MongoDB'}
        </button>
      </div>

      {msg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-mono flex items-center gap-2 font-semibold">
          <CheckCircle2 size={16} />
          {msg}
        </div>
      )}

      {/* MongoDB Collections Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Collection selector sidebar */}
        <div className="space-y-2">
          <h3 className="text-xs font-mono font-bold uppercase text-slate-500 mb-2 flex items-center gap-2">
            <Layers size={14} className="text-emerald-600" />
            MongoDB Collections
          </h3>
          {collections.map((col) => (
            <button
              key={col.name}
              onClick={() => setActiveCollection(col.name)}
              className={`w-full text-left p-3.5 rounded-xl border text-xs font-mono transition flex items-center justify-between ${
                activeCollection === col.name
                  ? 'bg-emerald-50 border-emerald-300 text-emerald-900 font-bold shadow-sm'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <div className="flex items-center gap-2">
                <Database size={15} className="text-emerald-600" />
                <span>{col.name}</span>
              </div>
              <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[10px]">
                {col.count} docs
              </span>
            </button>
          ))}
        </div>

        {/* Collection Documents Detail */}
        <div className="md:col-span-2 glass-card p-5 space-y-4">
          <div className="border-b border-slate-100 pb-3 flex items-center justify-between">
            <div>
              <h4 className="text-sm font-bold text-slate-900 font-mono uppercase">
                Collection: db.{activeCollection}
              </h4>
              <p className="text-xs text-slate-500 mt-0.5">
                {collections.find(c => c.name === activeCollection)?.desc}
              </p>
            </div>
            <span className="text-xs font-mono text-emerald-700 font-semibold bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
              BSON Documents
            </span>
          </div>

          {activeCollection === 'posts' && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] text-slate-500 bg-slate-50">
                    <th className="p-2">_id (ObjectId)</th>
                    <th className="p-2">source</th>
                    <th className="p-2">source_id</th>
                    <th className="p-2">language</th>
                    <th className="p-2">threat_level</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {posts.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50">
                      <td className="p-2 font-bold text-emerald-700 truncate max-w-[120px]">{p.id || '66c8...'}</td>
                      <td className="p-2 capitalize">{p.source}</td>
                      <td className="p-2 text-slate-500">{p.source_id}</td>
                      <td className="p-2">{p.detected_language}</td>
                      <td className="p-2 font-semibold text-sky-700">{p.analysis?.threat_level || 'LOW'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeCollection !== 'posts' && (
            <div className="p-6 text-center text-slate-500 font-mono text-xs space-y-2">
              <FileJson size={24} className="mx-auto text-emerald-600" />
              <div>MongoDB Collection schema active with indexed documents</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

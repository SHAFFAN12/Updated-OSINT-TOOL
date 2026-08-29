'use client';

import React from 'react';
import { 
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip,
  BarChart, Bar, XAxis, YAxis, CartesianGrid 
} from 'recharts';
import { ShieldAlert, AlertTriangle, AlertOctagon, Layers, Activity, Eye, MessageSquare, Globe, ArrowRight } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function DashboardOverview({ stats, posts, onViewPost, onNavigate }) {
  const threatData = [
    { name: 'Low', value: stats.threat_distribution?.LOW || 1075, color: '#059669' },
    { name: 'Medium', value: stats.threat_distribution?.MEDIUM || 124, color: '#0284c7' },
    { name: 'High', value: stats.threat_distribution?.HIGH || 41, color: '#d97706' },
    { name: 'Critical', value: stats.threat_distribution?.CRITICAL || 8, color: '#dc2626' },
  ];

  const sourceData = [
    { name: 'Reddit', posts: stats.sources_breakdown?.reddit || 0 },
    { name: 'Telegram', posts: stats.sources_breakdown?.telegram || 0 },
    { name: 'Facebook', posts: stats.sources_breakdown?.facebook || 0 },
    { name: 'Web', posts: stats.sources_breakdown?.web || 0 },
  ];

  const suspiciousPosts = posts.filter(p => p.analysis?.threat_level !== 'LOW');

  return (
    <div className="space-y-6 max-w-6xl">
      {/* Welcome Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-gradient-to-r from-sky-600 to-indigo-600 text-white p-6 rounded-2xl shadow-lg shadow-sky-600/10">
        <div>
          <h2 className="text-xl font-bold tracking-tight">OSINT Threat Intelligence</h2>
          <p className="text-xs text-sky-100 mt-1">Cross-platform social media threat monitoring and risk classification</p>
        </div>
        <button 
          onClick={() => onNavigate('search')}
          className="px-4 py-2 rounded-xl bg-white text-sky-700 font-semibold text-xs hover:bg-sky-50 transition shadow-sm flex items-center gap-2 shrink-0"
        >
          Keyword Search
          <ArrowRight size={14} />
        </button>
      </div>

      {/* Simplified KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-card p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase font-mono">Total Feed Items</span>
            <div className="p-2 rounded-lg bg-slate-100 text-slate-600">
              <Layers size={16} />
            </div>
          </div>
          <p className="text-2xl font-bold text-slate-900 font-mono mt-2">
            {stats.total_posts.toLocaleString()}
          </p>
        </div>

        <div className="glass-card p-5 border-sky-100">
          <div className="flex items-center justify-between text-sky-700">
            <span className="text-xs font-semibold uppercase font-mono">Suspicious Content</span>
            <div className="p-2 rounded-lg bg-sky-50 text-sky-600">
              <ShieldAlert size={16} />
            </div>
          </div>
          <p className="text-2xl font-bold text-sky-700 font-mono mt-2">
            {stats.suspicious_posts.toLocaleString()}
          </p>
        </div>

        <div className="glass-card p-5 border-amber-100">
          <div className="flex items-center justify-between text-amber-700">
            <span className="text-xs font-semibold uppercase font-mono">High Risk</span>
            <div className="p-2 rounded-lg bg-amber-50 text-amber-600">
              <AlertTriangle size={16} />
            </div>
          </div>
          <p className="text-2xl font-bold text-amber-700 font-mono mt-2">
            {stats.high_threats.toLocaleString()}
          </p>
        </div>

        <div className="glass-card p-5 border-rose-100">
          <div className="flex items-center justify-between text-rose-700">
            <span className="text-xs font-semibold uppercase font-mono">Critical Risk</span>
            <div className="p-2 rounded-lg bg-rose-50 text-rose-600">
              <AlertOctagon size={16} />
            </div>
          </div>
          <p className="text-2xl font-bold text-rose-700 font-mono mt-2">
            {stats.critical_threats.toLocaleString()}
          </p>
        </div>
      </div>

      {/* Analytics Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Threat Level Distribution */}
        <div className="glass-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-900 uppercase font-mono tracking-wider">
              Threat Severity Matrix
            </h3>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={threatData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={75}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {threatData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <RechartsTooltip 
                  contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', fontSize: '12px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-4 gap-2 pt-2 border-t border-slate-100 text-center font-mono text-xs">
            {threatData.map((item) => (
              <div key={item.name} className="p-1.5 rounded bg-slate-50">
                <span className="block text-[10px] text-slate-400">{item.name}</span>
                <span className="font-bold text-xs" style={{ color: item.color }}>{item.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Source Telemetry Bar Chart */}
        <div className="glass-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-900 uppercase font-mono tracking-wider">
              Platform Feed Breakdown
            </h3>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={sourceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <RechartsTooltip 
                  contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', fontSize: '12px' }}
                />
                <Bar dataKey="posts" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="flex items-center justify-around pt-2 border-t border-slate-100 text-center font-mono text-xs text-slate-600">
            <div className="flex items-center gap-1.5">
              <MessageSquare size={13} className="text-amber-600" /> Reddit
            </div>
            <div className="flex items-center gap-1.5">
              <SendIcon size={13} className="text-sky-600" /> Telegram
            </div>
            <div className="flex items-center gap-1.5">
              <Globe size={13} className="text-emerald-600" /> Web Feeds
            </div>
          </div>
        </div>
      </div>

      {/* Stream Table */}
      <div className="glass-card p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900 font-mono flex items-center gap-2">
              <ShieldAlert className="text-sky-600" size={16} />
              Recent Flagged Intelligence
            </h3>
          </div>
          <button 
            onClick={() => onNavigate('results')}
            className="text-xs text-sky-600 hover:underline font-mono font-semibold"
          >
            View All ({posts.length}) &rarr;
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-mono text-slate-400 uppercase bg-slate-50">
                <th className="p-2.5">Source</th>
                <th className="p-2.5">Matched Keyword</th>
                <th className="p-2.5">Language</th>
                <th className="p-2.5">Threat</th>
                <th className="p-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs font-mono">
              {suspiciousPosts.slice(0, 5).map((post) => (
                <tr key={post.id} className="hover:bg-slate-50 transition">
                  <td className="p-2.5 font-semibold capitalize text-slate-900 flex items-center gap-2">
                    {post.source === 'reddit' && <MessageSquare size={13} className="text-amber-600" />}
                    {post.source === 'telegram' && <SendIcon size={13} className="text-sky-600" />}
                    {post.source === 'web' && <Globe size={13} className="text-emerald-600" />}
                    {post.source}
                  </td>
                  <td className="p-2.5 text-sky-700 font-semibold">
                    {post.matched_keywords?.join(', ') || 'N/A'}
                  </td>
                  <td className="p-2.5 text-slate-600">{post.detected_language}</td>
                  <td className="p-2.5">
                    <StatusBadge level={post.analysis?.threat_level} />
                  </td>
                  <td className="p-2.5 text-right">
                    <button
                      onClick={() => onViewPost(post)}
                      className="px-2.5 py-1 rounded bg-sky-50 text-sky-700 hover:bg-sky-100 border border-sky-200 text-xs font-semibold inline-flex items-center gap-1"
                    >
                      <Eye size={12} />
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function SendIcon({ size, className }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <line x1="22" y1="2" x2="11" y2="13"></line>
      <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
    </svg>
  );
}

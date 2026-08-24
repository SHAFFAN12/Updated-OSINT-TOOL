'use client';

import React from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell 
} from 'recharts';
import { BarChart3, Globe, Languages } from 'lucide-react';

export default function AnalyticsView({ stats }) {
  const languageData = Object.entries(stats.languages_breakdown || {}).map(([lang, count]) => ({
    language: lang,
    posts: count
  }));

  const sourceData = Object.entries(stats.sources_breakdown || {}).map(([src, count]) => ({
    source: src.toUpperCase(),
    posts: count
  }));

  const COLORS = ['#0284c7', '#6366f1', '#d97706', '#059669', '#dc2626'];

  return (
    <div className="space-y-6">
      {/* Title Card */}
      <div className="glass-card p-6 border-l-4 border-l-indigo-600">
        <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
          <BarChart3 className="text-indigo-600" size={22} />
          Threat Intelligence Analytics & Regional Telemetry
        </h2>
        <p className="text-sm text-slate-500 mt-1">
          Aggregated analytics across platforms, languages, and Gemini threat classifications.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Language Breakdown */}
        <div className="glass-card p-5">
          <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-wider mb-4 flex items-center gap-2">
            <Languages size={16} className="text-indigo-600" />
            Regional Languages Distribution
          </h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={languageData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis type="number" stroke="#64748b" fontSize={12} />
                <YAxis dataKey="language" type="category" stroke="#64748b" fontSize={12} width={70} />
                <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#cbd5e1', borderRadius: '8px', color: '#0f172a' }} />
                <Bar dataKey="posts" fill="#6366f1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Source Telemetry Breakdown */}
        <div className="glass-card p-5">
          <h3 className="text-sm font-bold text-slate-900 uppercase font-mono tracking-wider mb-4 flex items-center gap-2">
            <Globe size={16} className="text-sky-600" />
            Platform Volume Telemetry
          </h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={sourceData}
                  cx="50%"
                  cy="50%"
                  outerRadius={85}
                  dataKey="posts"
                  nameKey="source"
                  label={({ source, percent }) => `${source} ${(percent * 100).toFixed(0)}%`}
                >
                  {sourceData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#cbd5e1', borderRadius: '8px', color: '#0f172a' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

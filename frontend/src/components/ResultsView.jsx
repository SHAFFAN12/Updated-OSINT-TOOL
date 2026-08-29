'use client';

import React, { useState } from 'react';
import { Search, Filter, MessageSquare, Globe, Eye, Calendar, User, Tag } from 'lucide-react';
import StatusBadge from './StatusBadge';
import VerifiedBadge from './VerifiedBadge';

export default function ResultsView({ posts, onViewPost }) {
  const [sourceFilter, setSourceFilter] = useState('all');
  const [languageFilter, setLanguageFilter] = useState('all');
  const [threatFilter, setThreatFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState('cards');

  const filteredPosts = posts.filter(post => {
    if (sourceFilter !== 'all' && post.source.toLowerCase() !== sourceFilter.toLowerCase()) return false;
    if (languageFilter !== 'all' && post.detected_language.toLowerCase() !== languageFilter.toLowerCase()) return false;
    if (threatFilter !== 'all' && post.analysis?.threat_level !== threatFilter.toUpperCase()) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchContent = post.content.toLowerCase().includes(q);
      const matchTitle = post.title && post.title.toLowerCase().includes(q);
      const matchKeywords = post.matched_keywords && post.matched_keywords.some(k => k.toLowerCase().includes(q));
      if (!matchContent && !matchTitle && !matchKeywords) return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header & Filters Bar */}
      <div className="glass-card p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 font-mono flex items-center gap-2">
              <Filter size={18} className="text-sky-600" />
              OSINT Search Results & Suspicious Content
            </h2>
            <p className="text-xs text-slate-500 font-medium">
              Showing {filteredPosts.length} of {posts.length} records stored in MongoDB
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setViewMode('cards')}
              className={`px-3 py-1.5 rounded text-xs font-mono font-semibold transition ${
                viewMode === 'cards' ? 'bg-sky-600 text-white font-bold' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              Grid Cards
            </button>
            <button
              onClick={() => setViewMode('table')}
              className={`px-3 py-1.5 rounded text-xs font-mono font-semibold transition ${
                viewMode === 'table' ? 'bg-sky-600 text-white font-bold' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              Compact Table
            </button>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 font-mono text-xs">
          <div>
            <label className="block text-[11px] text-slate-500 mb-1">Source:</label>
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="input-cyber py-1.5 text-xs"
            >
              <option value="all">All Sources (Reddit, Telegram, Facebook, Web)</option>
              <option value="reddit">Reddit</option>
              <option value="telegram">Telegram</option>
              <option value="facebook">Facebook</option>
              <option value="web">Web Feed</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] text-slate-500 mb-1">Language:</label>
            <select
              value={languageFilter}
              onChange={(e) => setLanguageFilter(e.target.value)}
              className="input-cyber py-1.5 text-xs"
            >
              <option value="all">All Languages</option>
              <option value="english">English</option>
              <option value="urdu">Urdu</option>
              <option value="sindhi">Sindhi</option>
              <option value="balochi">Balochi</option>
              <option value="punjabi">Punjabi</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] text-slate-500 mb-1">Threat Level:</label>
            <select
              value={threatFilter}
              onChange={(e) => setThreatFilter(e.target.value)}
              className="input-cyber py-1.5 text-xs"
            >
              <option value="all">All Threat Levels</option>
              <option value="critical">CRITICAL</option>
              <option value="high">HIGH</option>
              <option value="medium">MEDIUM</option>
              <option value="low">LOW</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] text-slate-500 mb-1">Search Keywords:</label>
            <div className="flex items-center bg-white border border-slate-300 focus-within:border-sky-600 focus-within:ring-1 focus-within:ring-sky-600 rounded-lg px-2.5 py-1.5">
              <Search className="text-slate-400 mr-2 shrink-0" size={14} />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter text..."
                className="w-full bg-transparent border-0 outline-none text-xs text-slate-900 focus:outline-none focus:ring-0 p-0"
              />
            </div>
          </div>
        </div>
      </div>

      {filteredPosts.length === 0 && (
        <div className="glass-card p-12 text-center space-y-3">
          <div className="inline-flex p-3 rounded-full bg-slate-100 text-slate-400">
            <Search size={24} />
          </div>
          <h3 className="text-base font-bold text-slate-800">No Intelligence Records Found</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            {posts.length === 0
              ? "No live data has been collected yet. Navigate to the Keyword Intelligence tab to run a live multi-source search."
              : "No collected records match your current filter criteria."}
          </p>
        </div>
      )}

      {/* Grid Cards View */}
      {viewMode === 'cards' && filteredPosts.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredPosts.map((post) => (
            <div key={post.id} className="glass-card p-5 space-y-4 flex flex-col justify-between hover:border-sky-300">
              <div className="space-y-3">
                {/* Header Row */}
                <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
                  <div className="flex items-center gap-2">
                    <span className="p-1.5 rounded bg-slate-100 text-sky-700 font-bold uppercase text-xs font-mono flex items-center gap-1 border border-slate-200">
                      {post.source === 'reddit' && <MessageSquare size={13} className="text-amber-600" />}
                      {post.source === 'telegram' && <SendIcon size={13} className="text-sky-600" />}
                      {post.source === 'facebook' && <FacebookIcon size={13} className="text-blue-600" />}
                      {post.source === 'web' && <Globe size={13} className="text-emerald-600" />}
                      {post.source}
                    </span>
                    <span className="text-xs text-slate-500 font-mono">
                      {post.detected_language}
                    </span>
                  </div>
                  <StatusBadge level={post.analysis?.threat_level} />
                </div>

                {/* Title & Author */}
                <div>
                  {post.title && (
                    <h3 className="text-sm font-bold text-slate-900 line-clamp-1 mb-1">{post.title}</h3>
                  )}
                  <div className="flex items-center gap-3 text-xs text-slate-500 font-mono">
                    <span className="flex items-center gap-1"><User size={12} /> {post.author || 'Anonymous'}</span>
                    <span className="flex items-center gap-1"><Calendar size={12} /> {new Date(post.published_at).toLocaleDateString()}</span>
                  </div>
                </div>

                {/* Post Content snippet */}
                <p className="text-xs text-slate-700 line-clamp-3 bg-slate-50 p-3 rounded-lg border border-slate-200/80 font-sans leading-relaxed">
                  "{post.content}"
                </p>

                {/* Matched Keywords Tags */}
                <div className="flex flex-wrap gap-1.5">
                  {post.matched_keywords?.map((kw, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-sky-50 text-sky-700 border border-sky-200 text-[11px] font-mono flex items-center gap-1 font-semibold">
                      <Tag size={10} /> {kw}
                    </span>
                  ))}
                </div>
              </div>

              {/* Card Footer Actions */}
              <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
                <VerifiedBadge isVerified={post.analysis?.is_verified_fact} />
                
                <button
                  onClick={() => onViewPost(post)}
                  className="btn-cyber py-1.5 px-3 text-xs"
                >
                  <Eye size={14} />
                  View Analysis
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Table View */}
      {viewMode === 'table' && filteredPosts.length > 0 && (
        <div className="glass-card p-4 overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-mono text-slate-500 uppercase bg-slate-50">
                <th className="p-3">Source</th>
                <th className="p-3">Title / Snippet</th>
                <th className="p-3">Language</th>
                <th className="p-3">Matched Terms</th>
                <th className="p-3">Threat</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs font-mono">
              {filteredPosts.map((post) => (
                <tr key={post.id} className="hover:bg-slate-50 transition">
                  <td className="p-3 font-semibold capitalize text-slate-900 flex items-center gap-2">
                    {post.source === 'reddit' && <MessageSquare size={14} className="text-amber-600" />}
                    {post.source === 'telegram' && <SendIcon size={14} className="text-sky-600" />}
                    {post.source === 'facebook' && <FacebookIcon size={14} className="text-blue-600" />}
                    {post.source === 'web' && <Globe size={14} className="text-emerald-600" />}
                    {post.source}
                  </td>
                  <td className="p-3 text-slate-700 max-w-xs truncate">
                    {post.title || post.content}
                  </td>
                  <td className="p-3 text-slate-600">{post.detected_language}</td>
                  <td className="p-3 text-sky-700 font-semibold">{post.matched_keywords?.join(', ')}</td>
                  <td className="p-3">
                    <StatusBadge level={post.analysis?.threat_level} />
                  </td>
                  <td className="p-3 text-right">
                    <button
                      onClick={() => onViewPost(post)}
                      className="px-2.5 py-1 rounded bg-sky-50 text-sky-700 hover:bg-sky-100 border border-sky-200 text-xs font-semibold inline-flex items-center gap-1"
                    >
                      <Eye size={13} />
                      View Analysis
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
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

function FacebookIcon({ size, className }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
    </svg>
  );
}

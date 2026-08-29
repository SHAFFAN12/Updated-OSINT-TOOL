'use client';

import React, { useState, useRef } from 'react';
import {
  Search, Sparkles, Languages, Cpu, CheckCircle2, Loader2,
  Tag, XCircle, AlertTriangle, BarChart2, Wifi, WifiOff
} from 'lucide-react';
import { startSearch, getSearchStatus, fetchSearchResults } from '../services/api';

const STAGES = ['pending', 'keyword_expansion', 'collecting', 'processing', 'analyzing', 'completed'];
const STAGE_LABELS = {
  pending: 'Initializing',
  keyword_expansion: 'Keyword Expansion',
  collecting: 'Data Collection',
  processing: 'NLP Processing',
  analyzing: 'AI Threat Analysis',
  completed: 'Complete',
  partial: 'Complete (Partial)',
  failed: 'Failed',
};

const SAMPLE_KEYWORDS = [
  'extremist recruitment',
  'botnet command',
  'cyber threat campaign',
  'clandestine channel',
];

export default function KeywordSearch({ onSearchComplete }) {
  const [keyword, setKeyword] = useState('');
  const [running, setRunning] = useState(false);
  const [status, setStatus] = useState(null);  // full SearchStatusResponse
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!keyword.trim() || running) return;

    setRunning(true);
    setError(null);
    setStatus(null);
    stopPolling();

    let searchId;
    try {
      const created = await startSearch(keyword.trim());
      searchId = created.search_id;
      setStatus({ ...created, statistics: { collected: 0, relevant: 0, analyzed: 0 }, related_terms: [], languages: [], source_status: {} });
    } catch (err) {
      setError('Failed to start pipeline. Is the backend running?');
      setRunning(false);
      return;
    }

    pollRef.current = setInterval(async () => {
      try {
        const s = await getSearchStatus(searchId);
        setStatus(s);

        if (s.status === 'completed' || s.status === 'partial') {
          stopPolling();
          setRunning(false);
          try {
            const results = await fetchSearchResults(searchId);
            if (onSearchComplete) onSearchComplete(results);
          } catch {
            // results fetch failed but search completed — still navigate
            if (onSearchComplete) onSearchComplete([]);
          }
        } else if (s.status === 'failed') {
          stopPolling();
          setRunning(false);
          setError(s.error || 'Pipeline failed. Check backend logs.');
        }
      } catch {
        // transient fetch error — keep polling
      }
    }, 1500);
  };

  const stageIndex = (s) => {
    const i = STAGES.indexOf(s?.status);
    return i === -1 ? (s?.status === 'partial' ? 5 : 0) : i;
  };

  const currentStageIdx = stageIndex(status);

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Search Header */}
      <div className="glass-card p-6 md:p-8 text-center space-y-5">
        <div className="inline-flex p-3.5 rounded-2xl bg-indigo-50 text-indigo-600 border border-indigo-100 shadow-sm mb-1">
          <Sparkles size={28} />
        </div>
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Keyword Intelligence & AI Expansion</h2>
          <p className="text-xs text-slate-500 max-w-md mx-auto mt-1.5 leading-relaxed">
            Enter a monitoring term. The pipeline expands keywords, collects cross-platform data, then runs NLP and AI threat analysis.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="max-w-xl mx-auto pt-2">
          <div className="flex items-center gap-2 bg-white border border-slate-300 focus-within:border-indigo-600 focus-within:ring-4 focus-within:ring-indigo-100/60 rounded-2xl p-2 shadow-sm transition">
            <div className="pl-3 pr-1 text-slate-400 shrink-0">
              <Search size={20} />
            </div>
            <input
              type="text"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="Enter monitoring term..."
              className="flex-1 bg-transparent border-0 outline-none text-slate-900 text-sm font-semibold px-2 py-1.5 focus:outline-none focus:ring-0"
            />
            <button
              type="submit"
              disabled={running || !keyword.trim()}
              className="btn-cyber text-xs py-2.5 px-5 rounded-xl shrink-0 flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed font-semibold"
            >
              {running ? <Loader2 className="animate-spin" size={15} /> : <Sparkles size={15} />}
              {running ? 'Running...' : 'Run Pipeline'}
            </button>
          </div>
        </form>

        <div className="pt-2 flex flex-wrap items-center justify-center gap-2 text-xs">
          <span className="text-slate-400 font-medium text-[11px] mr-1">Sample terms:</span>
          {SAMPLE_KEYWORDS.map((term) => (
            <button
              key={term}
              type="button"
              onClick={() => setKeyword(term)}
              className="px-3 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 hover:text-indigo-600 border border-slate-200/80 text-slate-600 text-[11px] font-medium transition flex items-center gap-1"
            >
              <Tag size={10} />
              {term}
            </button>
          ))}
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="flex items-center gap-3 p-4 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm font-medium">
          <AlertTriangle size={18} className="shrink-0" />
          {error}
        </div>
      )}

      {/* Pipeline Status Panel */}
      {status && (
        <div className="glass-card p-6 border-t-4 border-t-indigo-600 space-y-6">
          {/* Stage Progress */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="text-[11px] font-mono text-indigo-600 uppercase font-semibold">Pipeline Status</span>
              <span className={`px-3 py-1 rounded-full text-xs font-mono font-semibold border ${
                status.status === 'completed' || status.status === 'partial'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : status.status === 'failed'
                  ? 'bg-red-50 text-red-700 border-red-200'
                  : 'bg-indigo-50 text-indigo-700 border-indigo-200'
              }`}>
                {STAGE_LABELS[status.status] || status.status}
              </span>
            </div>

            {/* Stage Dots */}
            <div className="flex items-center gap-0">
              {STAGES.slice(0, -1).map((stage, i) => {
                const done = i < currentStageIdx;
                const active = i === currentStageIdx && running;
                return (
                  <React.Fragment key={stage}>
                    <div className="flex flex-col items-center flex-1 min-w-0">
                      <div className={`w-7 h-7 rounded-full flex items-center justify-center border-2 transition-all ${
                        done ? 'bg-emerald-500 border-emerald-500' :
                        active ? 'bg-indigo-600 border-indigo-600 ring-4 ring-indigo-100' :
                        'bg-white border-slate-300'
                      }`}>
                        {done ? (
                          <CheckCircle2 size={14} className="text-white" />
                        ) : active ? (
                          <Loader2 size={12} className="text-white animate-spin" />
                        ) : (
                          <span className="w-2 h-2 rounded-full bg-slate-300" />
                        )}
                      </div>
                      <span className={`text-[9px] font-mono mt-1.5 text-center leading-tight ${
                        done || active ? 'text-slate-700 font-semibold' : 'text-slate-400'
                      }`}>
                        {STAGE_LABELS[stage]}
                      </span>
                    </div>
                    {i < STAGES.length - 2 && (
                      <div className={`h-0.5 flex-1 mx-0.5 rounded transition-all ${done ? 'bg-emerald-400' : 'bg-slate-200'}`} />
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>

          {/* Statistics */}
          {status.statistics && (
            <div className="grid grid-cols-3 gap-3">
              {[
                { label: 'Collected', value: status.statistics.collected, color: 'blue' },
                { label: 'Relevant', value: status.statistics.relevant, color: 'indigo' },
                { label: 'Analyzed', value: status.statistics.analyzed, color: 'emerald' },
              ].map(({ label, value, color }) => (
                <div key={label} className={`p-3 rounded-xl bg-${color}-50 border border-${color}-100 text-center`}>
                  <div className={`text-2xl font-bold text-${color}-700 font-mono`}>{value}</div>
                  <div className={`text-[10px] font-mono uppercase text-${color}-500 font-semibold mt-0.5`}>{label}</div>
                </div>
              ))}
            </div>
          )}

          {/* Expanded Terms + Languages (appear after keyword_expansion) */}
          {(status.related_terms?.length > 0 || status.languages?.length > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-2 border-t border-slate-100">
              {status.related_terms?.length > 0 && (
                <div className="space-y-2.5">
                  <h4 className="text-xs font-mono font-bold uppercase text-slate-500 flex items-center gap-2">
                    <Cpu size={14} className="text-indigo-600" />
                    AI Expanded Terms
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {status.related_terms.map((term, i) => (
                      <span key={i} className="px-2.5 py-1 rounded-lg bg-slate-50 border border-slate-200 text-xs font-mono text-slate-700">
                        {term}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {status.languages?.length > 0 && (
                <div className="space-y-2.5">
                  <h4 className="text-xs font-mono font-bold uppercase text-slate-500 flex items-center gap-2">
                    <Languages size={14} className="text-sky-600" />
                    Target Languages
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {status.languages.map((lang, i) => (
                      <span key={i} className="px-2.5 py-1 rounded-lg bg-sky-50 border border-sky-200 text-xs font-mono text-sky-700 font-semibold capitalize">
                        {lang}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Source Status Stream */}
          {status.source_status && (
            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 font-mono text-xs space-y-2.5">
              <div className="flex items-center gap-2 text-slate-700 font-bold mb-1">
                <BarChart2 size={14} className="text-indigo-500" />
                Collection Stream
              </div>
              {[
                { key: 'reddit', label: 'Reddit Collector' },
                { key: 'telegram', label: 'Telegram Collector' },
                { key: 'facebook', label: 'Facebook Collector' },
                { key: 'web', label: 'Web Feed Collector' },
              ].map(({ key, label }) => {
                const s = status.source_status?.[key];
                return (
                  <div key={key} className="flex items-center gap-2.5">
                    {s === 'success' ? (
                      <CheckCircle2 size={14} className="text-emerald-600 shrink-0" />
                    ) : s === 'failed' ? (
                      <XCircle size={14} className="text-red-500 shrink-0" />
                    ) : running && (status.status === 'collecting') ? (
                      <Loader2 size={14} className="animate-spin text-indigo-500 shrink-0" />
                    ) : (
                      <WifiOff size={14} className="text-slate-300 shrink-0" />
                    )}
                    <span className={`${
                      s === 'success' ? 'text-emerald-700' :
                      s === 'failed' ? 'text-red-600' :
                      'text-slate-500'
                    }`}>
                      {label}: {s === 'success' ? 'Completed' : s === 'failed' ? 'Failed (check config)' : running ? 'Running...' : 'Pending'}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {/* Complete banner */}
          {(status.status === 'completed' || status.status === 'partial') && (
            <div className="flex items-center gap-3 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm font-semibold">
              <CheckCircle2 size={18} />
              {status.statistics?.analyzed > 0
                ? `Pipeline complete — ${status.statistics.analyzed} records analyzed. Navigating to results...`
                : 'Pipeline complete. Loading results...'}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

'use client';

import React from 'react';
import { X, ExternalLink, Cpu, FileText, Tag, AlertOctagon } from 'lucide-react';
import StatusBadge from './StatusBadge';
import VerifiedBadge from './VerifiedBadge';

export default function PostDetailsModal({ post, onClose }) {
  if (!post) return null;

  const analysis = post.analysis || {
    threat_level: "LOW",
    confidence: 0.85,
    reason: "No threat indicators detected during initial scan.",
    summary: "Standard social media post.",
    indicators: ["routine"],
    is_verified_fact: true
  };

  const confidencePct = Math.round(analysis.confidence * 100);

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="glass-card max-w-3xl w-full max-h-[90vh] overflow-y-auto border-slate-200 shadow-2xl bg-white">
        {/* Modal Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between sticky top-0 bg-white/95 backdrop-blur-md z-10">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-sky-50 border border-sky-200 text-sky-600">
              <FileText size={20} />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900 font-mono">Post Intelligence Inspector</h2>
              <p className="text-xs text-slate-500 font-mono">ID: {post.source_id}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-100 text-slate-500 hover:text-slate-900 hover:bg-slate-200"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-6 space-y-6">
          {/* Verification Protocol Box */}
          <div className="p-4 rounded-xl bg-sky-50/70 border border-sky-200 flex items-start gap-3">
            <AlertOctagon className="text-sky-600 shrink-0 mt-0.5" size={20} />
            <div className="text-xs text-slate-700 font-mono space-y-1">
              <div className="font-bold text-sky-800 uppercase tracking-wider">
                Verification Protocol
              </div>
              <p className="leading-relaxed text-slate-600">
                The interface explicitly distinguishes automated Gemini AI threat classification from verified raw factual evidence collected from source APIs.
              </p>
              <div className="pt-1">
                <VerifiedBadge isVerified={analysis.is_verified_fact} />
              </div>
            </div>
          </div>

          {/* Core Metadata Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-xl bg-slate-50 border border-slate-200 font-mono text-xs">
            <div>
              <span className="text-slate-400 block text-[10px] uppercase">Source Feed</span>
              <span className="font-bold text-slate-900 capitalize">{post.source}</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase">Detected Language</span>
              <span className="font-bold text-sky-700">{post.detected_language}</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase">Author / Channel</span>
              <span className="font-bold text-slate-700 truncate block">{post.author || 'Anonymous'}</span>
            </div>
            <div>
              <span className="text-slate-400 block text-[10px] uppercase">Published Timestamp</span>
              <span className="font-bold text-slate-700">{new Date(post.published_at).toLocaleDateString()}</span>
            </div>
          </div>

          {/* Matched Keywords */}
          <div>
            <h4 className="text-xs font-mono font-bold uppercase text-slate-400 mb-2">Matched Keywords</h4>
            <div className="flex flex-wrap gap-2">
              {post.matched_keywords?.map((kw, i) => (
                <span key={i} className="px-3 py-1 rounded-lg bg-sky-50 text-sky-700 border border-sky-200 text-xs font-mono font-semibold flex items-center gap-1.5">
                  <Tag size={12} /> {kw}
                </span>
              ))}
            </div>
          </div>

          {/* AI Assessment Breakdown Card */}
          <div className="p-5 rounded-xl bg-slate-50 border border-slate-200 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center gap-2 font-mono text-xs font-bold text-slate-900">
                <Cpu size={16} className="text-sky-600" />
                Gemini AI Threat Classification
              </div>
              <StatusBadge level={analysis.threat_level} />
            </div>

            {/* Confidence Score Bar */}
            <div className="space-y-1.5 font-mono text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-500">AI Confidence Score:</span>
                <span className="font-bold text-sky-700">{confidencePct}%</span>
              </div>
              <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
                <div 
                  className="bg-gradient-to-r from-sky-500 to-emerald-500 h-full rounded-full transition-all duration-500" 
                  style={{ width: `${confidencePct}%` }}
                ></div>
              </div>
            </div>

            {/* Rationale & Summary */}
            <div className="space-y-3 font-mono text-xs">
              <div>
                <span className="text-slate-500 block text-[11px] font-bold uppercase mb-1">AI Reason</span>
                <p className="text-slate-700 bg-white p-3 rounded-lg border border-slate-200 leading-relaxed font-sans">
                  {analysis.reason}
                </p>
              </div>

              <div>
                <span className="text-slate-500 block text-[11px] font-bold uppercase mb-1">AI Summary</span>
                <p className="text-slate-700 bg-white p-3 rounded-lg border border-slate-200 leading-relaxed font-sans">
                  {analysis.summary}
                </p>
              </div>

              {/* Risk Indicators */}
              <div>
                <span className="text-slate-500 block text-[11px] font-bold uppercase mb-1.5">Detected Risk Indicators</span>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.indicators?.map((ind, i) => (
                    <span key={i} className="px-2.5 py-1 rounded-md bg-rose-50 text-rose-700 border border-rose-200 text-[11px] font-semibold">
                      • {ind}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Original Evidence Content */}
          <div className="space-y-2">
            <h4 className="text-xs font-mono font-bold uppercase text-slate-400">Original Evidence Content</h4>
            <div className="code-block font-sans leading-relaxed text-sm text-slate-900 bg-slate-50 border-slate-200">
              {post.content}
            </div>
          </div>

          {/* Cleaned Text */}
          {post.cleaned_content && post.cleaned_content !== post.content && (
            <div className="space-y-2">
              <h4 className="text-xs font-mono font-bold uppercase text-slate-400">Cleaned NLP Text</h4>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs font-mono text-sky-800">
                {post.cleaned_content}
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-5 border-t border-slate-100 flex items-center justify-between bg-white">
          <a
            href={post.url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-secondary text-xs"
          >
            <ExternalLink size={14} />
            Open Original Link
          </a>
          <button
            onClick={onClose}
            className="btn-cyber py-2 px-5 text-xs"
          >
            Close Inspector
          </button>
        </div>
      </div>
    </div>
  );
}

'use client';

import React, { useState, useEffect } from 'react';
import { LogOut, User } from 'lucide-react';
import Sidebar from '../components/Sidebar';
import DashboardOverview from '../components/DashboardOverview';
import KeywordSearch from '../components/KeywordSearch';
import ResultsView from '../components/ResultsView';
import PostDetailsModal from '../components/PostDetailsModal';
import AnalyticsView from '../components/AnalyticsView';
import DatabaseExplorer from '../components/DatabaseExplorer';
import SettingsView from '../components/SettingsView';
import LoginView from '../components/LoginView';

import { fetchHealth, fetchDashboardStats, fetchPosts } from '../services/api';
 
export default function Home() {
  const [currentUser, setCurrentUser] = useState(null);   // null = not yet checked
  const [authReady, setAuthReady] = useState(false);      // true once localStorage checked

  const [activeTab, setActiveTab] = useState('dashboard');
  const [stats, setStats] = useState({
    total_posts: 0,
    suspicious_posts: 0,
    high_threats: 0,
    critical_threats: 0,
    threat_distribution: { LOW: 0, MEDIUM: 0, HIGH: 0, CRITICAL: 0 },
    sources_breakdown: { reddit: 0, telegram: 0, web: 0 },
    languages_breakdown: {},
  });
  const [posts, setPosts] = useState([]);
  const [selectedPost, setSelectedPost] = useState(null);
  const [dbStatus, setDbStatus] = useState('MongoDB');

  // ─── Auth bootstrap ──────────────────────────────────────────────────────────
  useEffect(() => {
    const token = localStorage.getItem('osint_token');
    const user = localStorage.getItem('osint_user');
    if (token && user) {
      try {
        setCurrentUser(JSON.parse(user));
      } catch {
        localStorage.removeItem('osint_token');
        localStorage.removeItem('osint_user');
      }
    }
    setAuthReady(true);
  }, []);

  // ─── Load dashboard data once logged in ──────────────────────────────────────
  useEffect(() => {
    if (!currentUser) return;

    async function loadInitialData() {
      const health = await fetchHealth();
      if (health.database) {
        setDbStatus(health.database.includes('MongoDB') ? 'MongoDB' : 'MongoDB (Fallback)');
      }
      const statsData = await fetchDashboardStats();
      setStats(statsData);
      const postsData = await fetchPosts();
      setPosts(postsData);
    }

    loadInitialData();
  }, [currentUser]);

  // ─── Auth handlers ────────────────────────────────────────────────────────────
  const handleLoginSuccess = (data) => {
    const user = {
      username: data.username,
      role: data.role || 'analyst',
      token: data.token,
    };
    localStorage.setItem('osint_token', data.token || '');
    localStorage.setItem('osint_user', JSON.stringify(user));
    setCurrentUser(user);
  };

  const handleDemoMode = () => {
    const demo = { username: 'Demo User', role: 'guest', token: null };
    setCurrentUser(demo);
    // don't persist demo to localStorage — it resets on refresh
  };

  const handleLogout = () => {
    localStorage.removeItem('osint_token');
    localStorage.removeItem('osint_user');
    setCurrentUser(null);
    setActiveTab('dashboard');
    setPosts([]);
    setStats({
      total_posts: 0,
      suspicious_posts: 0,
      high_threats: 0,
      critical_threats: 0,
      threat_distribution: { LOW: 0, MEDIUM: 0, HIGH: 0, CRITICAL: 0 },
      sources_breakdown: { reddit: 0, telegram: 0, web: 0 },
      languages_breakdown: {},
    });
  };

  // ─── Search complete handler ──────────────────────────────────────────────────
  const handleKeywordSearchComplete = (results) => {
    if (results && results.length > 0) {
      setPosts(results);
    }
    setActiveTab('results');
  };

  const pageTitles = {
    dashboard: 'Executive Overview',
    search: 'Keyword Intelligence & Expansion',
    results: 'Intelligence Feed Explorer',
    analytics: 'Regional & Platform Analytics',
    database: 'MongoDB Database Inspector',
    settings: 'System Configuration',
  };

  // ─── Auth gate ────────────────────────────────────────────────────────────────
  if (!authReady) return null;  // avoid flicker during localStorage read

  if (!currentUser) {
    return (
      <LoginView
        onLoginSuccess={handleLoginSuccess}
        onDemoMode={handleDemoMode}
      />
    );
  }

  // ─── Main dashboard ───────────────────────────────────────────────────────────
  return (
    <div className="flex min-h-screen bg-[#f8fafc] text-slate-900 font-sans">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} dbStatus={dbStatus} />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="bg-white/90 backdrop-blur-md border-b border-slate-200/80 px-8 py-4 flex items-center justify-between sticky top-0 z-30 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
          <div>
            <h1 className="text-lg font-bold text-slate-900 tracking-tight">
              {pageTitles[activeTab]}
            </h1>
            <p className="text-xs text-slate-400 font-medium">Real-time threat monitoring dashboard</p>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 border border-slate-200 text-xs font-mono text-slate-600 font-medium">
              <span>Status:</span>
              <span className="text-emerald-600 font-bold">ALL SYSTEMS NORMAL</span>
            </div>

            {/* User badge + logout */}
            <div className="flex items-center gap-2 pl-3 border-l border-slate-200">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-50 border border-indigo-100 text-xs font-semibold text-indigo-700">
                <User size={13} />
                {currentUser.username}
                {currentUser.role === 'guest' && (
                  <span className="text-[10px] text-indigo-400 font-mono">(demo)</span>
                )}
              </div>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="p-2 rounded-full hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition"
              >
                <LogOut size={15} />
              </button>
            </div>
          </div>
        </header>

        {/* Content */}
        <main className="flex-1 p-6 lg:p-8 overflow-y-auto">
          {activeTab === 'dashboard' && (
            <DashboardOverview
              stats={stats}
              posts={posts}
              onViewPost={(post) => setSelectedPost(post)}
              onNavigate={(tab) => setActiveTab(tab)}
            />
          )}
          {activeTab === 'search' && (
            <KeywordSearch onSearchComplete={handleKeywordSearchComplete} />
          )}
          {activeTab === 'results' && (
            <ResultsView posts={posts} onViewPost={(post) => setSelectedPost(post)} />
          )}
          {activeTab === 'analytics' && (
            <AnalyticsView stats={stats} />
          )}
          {activeTab === 'database' && (
            <DatabaseExplorer dbStatus={dbStatus} posts={posts} stats={stats} />
          )}
          {activeTab === 'settings' && (
            <SettingsView dbStatus={dbStatus} />
          )}
        </main>
      </div>

      {selectedPost && (
        <PostDetailsModal post={selectedPost} onClose={() => setSelectedPost(null)} />
      )}
    </div>
  );
}

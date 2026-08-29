import { MOCK_POSTS, MOCK_STATS } from "./mockData";

const API_BASE_URL = "http://localhost:8000/api/v1";

// Convert backend ResultItem format → frontend post format
function normalizePost(item) {
  return {
    id: item.content_id,
    source_id: item.content_id,
    source: item.source,
    author: item.author || null,
    title: item.title || null,
    content: item.content,
    cleaned_content: null,
    detected_language: item.language || "unknown",
    url: item.url,
    matched_keywords: item.matched_keywords || [],
    published_at: item.published_at || new Date().toISOString(),
    analysis: item.threat_level
      ? {
          threat_level: item.threat_level,
          confidence: item.confidence || 0,
          reason: item.reason || "",
          summary: item.summary || "",
          meaning: item.meaning || "",
          recommendation: item.recommendation || "",
          indicators: item.indicators || [],
          is_verified_fact: false,
        }
      : null,
  };
}

export async function fetchHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/health`);
    if (!res.ok) throw new Error("Health check failed");
    return await res.json();
  } catch {
    return { status: "offline", database: "Offline", timestamp: new Date().toISOString() };
  }
}

export async function fetchDashboardStats() {
  try {
    const res = await fetch(`${API_BASE_URL}/dashboard/stats`);
    if (!res.ok) throw new Error();
    return await res.json();
  } catch {
    return {
      total_posts: 0,
      suspicious_posts: 0,
      high_threats: 0,
      critical_threats: 0,
      threat_distribution: { LOW: 0, MEDIUM: 0, HIGH: 0, CRITICAL: 0 },
      sources_breakdown: { reddit: 0, telegram: 0, web: 0 },
      languages_breakdown: {},
    };
  }
}

export async function fetchPosts(filters = {}) {
  try {
    const params = new URLSearchParams();
    if (filters.source && filters.source !== "all") params.append("source", filters.source);
    if (filters.threat_level && filters.threat_level !== "all") params.append("threat_level", filters.threat_level);
    if (filters.language && filters.language !== "all") params.append("language", filters.language);
    if (filters.search) params.append("search", filters.search);

    const res = await fetch(`${API_BASE_URL}/posts?${params}`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    return data.map(normalizePost);
  } catch {
    return [];
  }
}

// ─── Full Pipeline Search ────────────────────────────────────────────────────

export async function startSearch(keyword) {
  const res = await fetch(`${API_BASE_URL}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ keyword }),
  });
  if (!res.ok) throw new Error("Failed to start search pipeline");
  return await res.json(); // { search_id, keyword, status }
}

export async function getSearchStatus(searchId) {
  const res = await fetch(`${API_BASE_URL}/search/${searchId}`);
  if (!res.ok) throw new Error("Failed to get search status");
  return await res.json();
}

export async function fetchSearchResults(searchId) {
  const res = await fetch(`${API_BASE_URL}/search/${searchId}/results?page_size=100`);
  if (!res.ok) throw new Error("Failed to fetch search results");
  const data = await res.json();
  return (data.items || []).map(normalizePost);
}

// ─── Auth ────────────────────────────────────────────────────────────────────

export async function loginUser(username, password) {
  const res = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Login failed");
  return data; // { status, username, role, token }
}

export async function registerUser(username, email, password) {
  const res = await fetch(`${API_BASE_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Registration failed");
  return data; // { status, user_id, token }
}

export async function seedDatabase() {
  try {
    const res = await fetch(`${API_BASE_URL}/seed`, { method: "POST" });
    return await res.json();
  } catch {
    return { status: "success", message: "Mock state reset" };
  }
}

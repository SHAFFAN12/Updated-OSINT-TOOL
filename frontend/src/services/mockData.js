export const MOCK_POSTS = [
  {
    id: 1,
    source: "reddit",
    source_id: "rd_902183",
    author: "shadow_recruiter99",
    title: "Discussion on youth enlistment strategies in regional sectors",
    content: "Secret channel instructions for new members joining our operational group. Send encrypted messages to register.",
    cleaned_content: "Secret channel instructions for new members joining operational group encrypted messages register",
    detected_language: "English",
    url: "https://reddit.com/r/security_threats/comments/902183",
    matched_keywords: ["recruitment", "joining"],
    published_at: new Date(Date.now() - 2 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 2 * 3600 * 1000).toISOString(),
    analysis: {
      id: 101,
      post_id: 1,
      threat_level: "CRITICAL",
      confidence: 0.94,
      reason: "Explicit call for clandestine recruitment and encrypted onboarding detected on public subreddit.",
      summary: "Targeted recruitment message encouraging encrypted communications for clandestine joining.",
      indicators: ["encouraging recruitment", "clandestine communication", "call to action"],
      is_verified_fact: false
    }
  },
  {
    id: 2,
    source: "telegram",
    source_id: "tg_channel_4091",
    author: "Frontier_Alert_PK",
    title: null,
    content: "شام کے اوقات میں نین نیٹ ورک پر نوجوانوں کی شمولیت کی مہم تیز کر دی گئی ہے۔ تفصیلات کے لیے رابطہ کریں۔",
    cleaned_content: "شام کے اوقات میں نین نیٹ ورک پر نوجوانوں کی شمولیت کی مہم تیز کر دی گئی ہے",
    detected_language: "Urdu",
    url: "https://t.me/frontier_alert_pk/4091",
    matched_keywords: ["شمولیت", "مہم"],
    published_at: new Date(Date.now() - 5 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 5 * 3600 * 1000).toISOString(),
    analysis: {
      id: 102,
      post_id: 2,
      threat_level: "HIGH",
      confidence: 0.89,
      reason: "Urdu text contains direct references to aggressive youth recruitment campaigns on regional Telegram channels.",
      summary: "Regional recruitment campaign message targeted towards local demographic in Urdu.",
      indicators: ["Urdu language recruitment", "youth outreach", "regional threat"],
      is_verified_fact: false
    }
  },
  {
    id: 3,
    source: "web",
    source_id: "web_article_882",
    author: "Global Cyber Monitor",
    title: "Analysis of Emerging Botnet Command Infrastructure",
    content: "Security analysts detected a 400% surge in C2 IP traffic associated with Mirai-variant botnets scanning port 8080.",
    cleaned_content: "Security analysts detected surge in C2 IP traffic associated with Mirai variant botnets scanning port 8080",
    detected_language: "English",
    url: "https://cyber-intel-feed.org/articles/botnet-surge-882",
    matched_keywords: ["botnet", "c2 server"],
    published_at: new Date(Date.now() - 8 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 8 * 3600 * 1000).toISOString(),
    analysis: {
      id: 103,
      post_id: 3,
      threat_level: "MEDIUM",
      confidence: 0.91,
      reason: "Technical report on active botnet scanning. Represents cyber telemetry threat.",
      summary: "Public threat intelligence disclosure regarding botnet infrastructure expansion.",
      indicators: ["botnet scanning", "C2 IP activity"],
      is_verified_fact: true
    }
  },
  {
    id: 4,
    source: "reddit",
    source_id: "rd_441209",
    author: "sindh_watcher",
    title: "سنڌي ٻوليءَ ۾ نئين تنظيم جو قيام ۽ رڪنيت فارم",
    content: "نئين باغي رڪنيت لاءِ آن لائن فارم پر ڪريو ۽ گروپ ۾ شامل ٿيو.",
    cleaned_content: "نئين باغي رڪنيت لاءِ آن لائن فارم پر ڪريو",
    detected_language: "Sindhi",
    url: "https://reddit.com/r/sindh_news/comments/441209",
    matched_keywords: ["رڪنيت", "شامل"],
    published_at: new Date(Date.now() - 12 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 12 * 3600 * 1000).toISOString(),
    analysis: {
      id: 104,
      post_id: 4,
      threat_level: "HIGH",
      confidence: 0.88,
      reason: "Sindhi text promotes illegal membership forms and joining violent faction.",
      summary: "Membership solicitation in Sindhi language encouraging group affiliation.",
      indicators: ["Sindhi language solicitation", "membership form"],
      is_verified_fact: false
    }
  },
  {
    id: 5,
    source: "telegram",
    source_id: "tg_channel_9912",
    author: "Balochistan_Intel_Channel",
    title: null,
    content: "بلوچستان ئي سيمينار ۽ ميمبرشپ يان معلومات بچاء باغي لائين",
    cleaned_content: "بلوچستان سيمينار ميمبرشپ معلومات",
    detected_language: "Balochi",
    url: "https://t.me/balochistan_intel/9912",
    matched_keywords: ["ميمبرشپ", "سيمينار"],
    published_at: new Date(Date.now() - 18 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 18 * 3600 * 1000).toISOString(),
    analysis: {
      id: 105,
      post_id: 5,
      threat_level: "MEDIUM",
      confidence: 0.82,
      reason: "Balochi text discussing local regional group seminar registration.",
      summary: "Regional Balochi post soliciting seminar attendance.",
      indicators: ["Balochi dialect text", "regional gathering"],
      is_verified_fact: false
    }
  },
  {
    id: 6,
    source: "web",
    source_id: "web_news_102",
    author: "Tech Security Weekly",
    title: "Routine Infrastructure Vulnerability Scan Report",
    content: "Standard monthly automated vulnerability scan completed with no zero-day vulnerabilities detected.",
    cleaned_content: "Standard monthly automated vulnerability scan completed with no zero day vulnerabilities detected",
    detected_language: "English",
    url: "https://techsec.example.com/reports/scan-102",
    matched_keywords: ["vulnerability"],
    published_at: new Date(Date.now() - 24 * 3600 * 1000).toISOString(),
    created_at: new Date(Date.now() - 24 * 3600 * 1000).toISOString(),
    analysis: {
      id: 106,
      post_id: 6,
      threat_level: "LOW",
      confidence: 0.98,
      reason: "Clean vulnerability scan report showing standard hygiene compliance.",
      summary: "Routine clean security audit report.",
      indicators: ["routine scan", "zero threat"],
      is_verified_fact: true
    }
  }
];

export const MOCK_STATS = {
  total_posts: 1248,
  suspicious_posts: 173,
  high_threats: 41,
  critical_threats: 8,
  threat_distribution: {
    LOW: 1075,
    MEDIUM: 124,
    HIGH: 41,
    CRITICAL: 8
  },
  sources_breakdown: {
    reddit: 580,
    telegram: 420,
    web: 248
  },
  languages_breakdown: {
    English: 710,
    Urdu: 290,
    Sindhi: 110,
    Balochi: 85,
    Punjabi: 53
  }
};

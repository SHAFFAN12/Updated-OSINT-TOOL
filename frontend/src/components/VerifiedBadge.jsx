'use client';

import React from 'react';
import { CheckCircle2, Cpu } from 'lucide-react';

export default function VerifiedBadge({ isVerified }) {
  if (isVerified) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
        <CheckCircle2 size={13} className="text-emerald-600" />
        VERIFIED FACTUAL EVIDENCE
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-sky-50 text-sky-700 border border-sky-200">
      <Cpu size={13} className="text-sky-600" />
      AI ASSESSMENT (HYPOTHESIS)
    </span>
  );
}

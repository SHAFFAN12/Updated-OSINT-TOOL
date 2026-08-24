'use client';

import React from 'react';
import { AlertTriangle, AlertOctagon, ShieldAlert, ShieldCheck } from 'lucide-react';

export default function StatusBadge({ level }) {
  const normLevel = (level || 'LOW').toUpperCase();

  switch (normLevel) {
    case 'CRITICAL':
      return (
        <span className="badge-threat badge-critical">
          <AlertOctagon size={14} />
          CRITICAL
        </span>
      );
    case 'HIGH':
      return (
        <span className="badge-threat badge-high">
          <AlertTriangle size={14} />
          HIGH
        </span>
      );
    case 'MEDIUM':
      return (
        <span className="badge-threat badge-medium">
          <ShieldAlert size={14} />
          MEDIUM
        </span>
      );
    case 'LOW':
    default:
      return (
        <span className="badge-threat badge-low">
          <ShieldCheck size={14} />
          LOW
        </span>
      );
  }
}

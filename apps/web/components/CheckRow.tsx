"use client";

import React from "react";
import { CheckCircle2, XCircle, AlertCircle, MinusCircle } from "lucide-react";

interface CheckRowProps {
  checkNumber: 1 | 2 | 3;
  title: string;
  subtitle: string;
  status: "pass" | "fail" | "skipped" | "offline";
  detail?: string;
}

export function CheckRow({
  checkNumber,
  title,
  subtitle,
  status,
  detail,
}: CheckRowProps) {
  let statusBadge = (
    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
      <CheckCircle2 className="w-3.5 h-3.5" />
      PASS
    </span>
  );

  let borderStyle = "border-border-200";

  if (status === "fail") {
    statusBadge = (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold bg-red-50 text-red-700 border border-red-200">
        <XCircle className="w-3.5 h-3.5" />
        FAIL
      </span>
    );
    borderStyle = "border-red-200 bg-red-50/20";
  } else if (status === "offline") {
    statusBadge = (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
        <AlertCircle className="w-3.5 h-3.5" />
        OFFLINE
      </span>
    );
    borderStyle = "border-amber-200 bg-amber-50/20";
  } else if (status === "skipped") {
    statusBadge = (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-semibold bg-surface-50 text-text-600 border border-border-200">
        <MinusCircle className="w-3.5 h-3.5" />
        SKIPPED
      </span>
    );
  }

  return (
    <div className={`p-4 md:p-5 rounded-card border bg-surface-0 transition-all ${borderStyle}`}>
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="w-6 h-6 rounded-full bg-ink-900/5 text-ink-900 flex items-center justify-center text-xs font-mono font-bold mt-0.5">
            {checkNumber}
          </div>
          <div>
            <h4 className="text-sm md:text-base font-semibold text-ink-900">
              {title}
            </h4>
            <p className="text-xs text-text-600 mt-0.5">
              {subtitle}
            </p>
            {detail && (
              <p className="text-xs text-text-700 font-mono mt-2 bg-surface-50 p-2 rounded border border-border-200/60">
                {detail}
              </p>
            )}
          </div>
        </div>
        <div className="flex-shrink-0">{statusBadge}</div>
      </div>
    </div>
  );
}

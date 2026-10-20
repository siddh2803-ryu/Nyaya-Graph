"use client";

import React, { useEffect, useState } from "react";
import { Briefcase, Calendar, ShieldCheck, EyeOff, ArrowUpRight } from "lucide-react";
import { useToast } from "@/components/Toast";

export default function LawyerVaultPage() {
  const { toast } = useToast();
  const [session, setSession] = useState<any>(null);

  useEffect(() => {
    fetch("/api/session")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setSession(data))
      .catch(() => {});
  }, []);

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8 pb-6 border-b border-border-200">
        <div>
          <div className="inline-flex items-center gap-1 text-xs font-semibold text-brass-600 mb-1">
            <Briefcase className="w-3.5 h-3.5" />
            <span>LAWYER INTELLIGENCE VAULT</span>
          </div>
          <h1 className="text-2xl font-serif font-bold text-ink-900">
            Assigned Case Portfolio
          </h1>
          <p className="text-xs text-text-600 mt-1">
            Advocate: <strong className="text-text-900 font-medium">{session?.display_name || "Adv. Vikram Malhotra"}</strong> ({session?.bar_id || "ADV-DL-9921"})
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-[11px] text-text-600 bg-surface-0 border border-border-200 px-3 py-1.5 rounded-input">
            Obligation Engine: <strong className="text-verdict-green">Regex + Grounding active</strong>
          </span>
        </div>
      </div>

      {/* Lawyer Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-text-600">Assigned Cases</span>
            <Briefcase className="w-4 h-4 text-brass-600" />
          </div>
          <div className="text-2xl font-bold font-mono text-ink-900">2</div>
          <div className="text-[11px] text-text-600 mt-1">High Court of Delhi matters</div>
        </div>

        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-text-600">Pending Obligations</span>
            <Calendar className="w-4 h-4 text-verdict-amber" />
          </div>
          <div className="text-2xl font-bold font-mono text-verdict-amber">1</div>
          <div className="text-[11px] text-text-600 mt-1">Surety deposit due within 7 calendar days</div>
        </div>

        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-text-600">Selective Disclosure</span>
            <EyeOff className="w-4 h-4 text-ink-700" />
          </div>
          <div className="text-xs font-semibold text-ink-900 mt-2">Redaction Studio Ready</div>
          <div className="text-[11px] text-text-600 mt-1">Hide facts, witness details while keeping signature valid</div>
        </div>
      </div>

      {/* Assigned Matters */}
      <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-border-200 flex items-center justify-between">
          <h2 className="font-semibold text-sm text-ink-900">Assigned Matters &amp; Upcoming Deadlines</h2>
          <span className="text-xs text-text-600 font-mono">Filtered by Bar ID: ADV-DL-9921</span>
        </div>

        <div className="divide-y divide-border-200/60">
          <div className="p-4 hover:bg-surface-50 transition-colors flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-ink-900">
                  DLHC01-048291-2026
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-verdict-amberBg text-verdict-amber font-medium font-mono">
                  STAY_VACATED
                </span>
              </div>
              <div className="text-xs text-text-900 font-medium mt-1">
                Ramesh Kumar vs. MCD &amp; Ors.
              </div>
              <div className="text-[11px] text-verdict-red font-medium mt-0.5">
                Note: Order #101 vacated by Order #103; stay is no longer enforceable
              </div>
            </div>

            <button
              onClick={() => {
                toast({
                  type: "info",
                  title: "Vault Order View (Phase 4)",
                  message: "Obligation extraction inspector and Redaction Studio will open in Phase 4.",
                });
              }}
              className="text-xs font-medium text-ink-700 hover:text-ink-900 inline-flex items-center gap-1"
            >
              Open Matter <ArrowUpRight className="w-3.5 h-3.5 text-brass-600" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

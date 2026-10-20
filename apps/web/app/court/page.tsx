"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Scale, Plus, Clock, FileCheck, ArrowUpRight } from "lucide-react";
import { useToast } from "@/components/Toast";

export default function CourtPortalPage() {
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
            <Scale className="w-3.5 h-3.5" />
            <span>COURT ISSUANCE SURFACE</span>
          </div>
          <h1 className="text-2xl font-serif font-bold text-ink-900">
            Delhi High Court — Division Bench IV
          </h1>
          <p className="text-xs text-text-600 mt-1">
            Logged in as: <strong className="text-text-900 font-medium">{session?.display_name || "Court Registrar"}</strong> (Bench ID: {session?.bench_id || "DLHC-DB-04"})
          </p>
        </div>

        <button
          onClick={() => {
            toast({
              type: "info",
              title: "Issuance Form (Phase 2)",
              message: "Structured clause editor and Ed25519 signing will be activated in Phase 2.",
            });
          }}
          className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-surface-0 rounded-input text-xs font-semibold hover:bg-ink-700 transition-colors shadow-sm self-start md:self-auto"
        >
          <Plus className="w-4 h-4 text-brass-600" />
          Issue New Order
        </button>
      </div>

      {/* Case Management Overview (CAS-01) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="text-xs text-text-600 mb-1">Active Cases on Bench</div>
          <div className="text-2xl font-bold font-mono text-ink-900">2</div>
          <div className="text-[11px] text-text-600 mt-2">Seeded Delhi High Court Matters</div>
        </div>

        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="text-xs text-text-600 mb-1">Issued Orders in DAG</div>
          <div className="text-2xl font-bold font-mono text-ink-900">3</div>
          <div className="text-[11px] text-verdict-green font-medium mt-2">Append-only cryptographic chain active</div>
        </div>

        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="text-xs text-text-600 mb-1">Signing Bench Key</div>
          <div className="text-xs font-mono font-semibold text-ink-900 truncate mt-2">
            DLHC-DB-04 (Ed25519)
          </div>
          <div className="text-[11px] text-text-600 mt-1">Status: ACTIVE (Local 0600 storage)</div>
        </div>
      </div>

      {/* Seeded Cases List */}
      <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-border-200 flex items-center justify-between">
          <h2 className="font-semibold text-sm text-ink-900">Bench Case Registry</h2>
          <span className="text-xs text-text-600 font-mono">Filtered by bench: DLHC-DB-04</span>
        </div>

        <div className="divide-y divide-border-200/60">
          <div className="p-4 hover:bg-surface-50 transition-colors flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-ink-900">
                  DLHC01-048291-2026
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-verdict-amberBg text-verdict-amber font-medium">
                  STAY_VACATED
                </span>
              </div>
              <div className="text-xs text-text-900 font-medium mt-1">
                Ramesh Kumar vs. Municipal Corporation of Delhi &amp; Ors. (W.P.(C) 8821/2026)
              </div>
              <div className="text-[11px] text-text-600 mt-0.5">
                3 orders in DAG (#101 Interim Stay, #102 Modified, #103 Vacated)
              </div>
            </div>

            <button
              onClick={() => {
                toast({
                  type: "info",
                  title: "Case Detail (Phase 2)",
                  message: "Interactive DAG viewer opens in Phase 2.",
                });
              }}
              className="text-xs font-medium text-ink-700 hover:text-ink-900 inline-flex items-center gap-1"
            >
              View DAG <ArrowUpRight className="w-3.5 h-3.5 text-brass-600" />
            </button>
          </div>

          <div className="p-4 hover:bg-surface-50 transition-colors flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-ink-900">
                  DLHC01-073190-2026
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-verdict-green/10 text-verdict-green font-medium">
                  BAIL_GRANTED
                </span>
              </div>
              <div className="text-xs text-text-900 font-medium mt-1">
                State vs. Aman Verma &amp; Anr. (Bail Appln. 1104/2026)
              </div>
              <div className="text-[11px] text-text-600 mt-0.5">
                Surety deposit obligation, CrPC 439 to BNSS 483 statute mapping
              </div>
            </div>

            <button
              onClick={() => {
                toast({
                  type: "info",
                  title: "Case Detail (Phase 2)",
                  message: "Interactive DAG viewer opens in Phase 2.",
                });
              }}
              className="text-xs font-medium text-ink-700 hover:text-ink-900 inline-flex items-center gap-1"
            >
              View DAG <ArrowUpRight className="w-3.5 h-3.5 text-brass-600" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

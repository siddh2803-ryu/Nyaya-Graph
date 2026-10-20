"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Scale, Plus, ArrowUpRight, FolderPlus, X } from "lucide-react";
import { useToast } from "@/components/Toast";

export interface CaseItem {
  case_cnr: string;
  case_title: string;
  court_name: string;
  bench_id: string;
  current_legal_state: string;
  head_order_id?: string | null;
  assigned_lawyers: string[];
  order_count: number;
}

export default function CourtPortalPage() {
  const { toast } = useToast();
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);

  // New Case Form state
  const [cnr, setCnr] = useState("DLHC01-088210-2026");
  const [title, setTitle] = useState("Sunil Mehra vs. Delhi Development Authority & Ors.");
  const [court, setCourt] = useState("High Court of Delhi");
  const [bench, setBench] = useState("DLHC-DB-04");
  const [submitting, setSubmitting] = useState(false);

  const fetchCases = async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/cases");
      if (res.ok) {
        const data = await res.json();
        setCases(data);
      }
    } catch (err) {
      console.error("Failed to load cases:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCases();
  }, []);

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await fetch("/api/cases", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          case_cnr: cnr,
          case_title: title,
          court_name: court,
          bench_id: bench,
          assigned_lawyer_ids: ["actor-lawyer-9921"],
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.message || "Failed to create case");
      }

      toast({
        type: "success",
        title: "Case Created (CAS-01)",
        message: `Registered matter ${cnr} on bench ${bench}.`,
      });

      setModalOpen(false);
      fetchCases();
    } catch (err: any) {
      toast({
        type: "error",
        title: "Registration Failed",
        message: err.message || "Could not register case",
      });
    } finally {
      setSubmitting(false);
    }
  };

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
            Case registry filtered by bench: <strong className="text-text-900 font-mono">DLHC-DB-04</strong>
          </p>
        </div>

        <button
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-surface-0 rounded-input text-xs font-semibold hover:bg-ink-700 transition-colors shadow-sm self-start md:self-auto"
        >
          <FolderPlus className="w-4 h-4 text-brass-600" />
          Register New Case
        </button>
      </div>

      {/* Case Registry Table */}
      <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-border-200 flex items-center justify-between">
          <h2 className="font-semibold text-sm text-ink-900">Registered Matters</h2>
          <span className="text-xs text-text-600 font-mono">{cases.length} cases listed</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-text-600">Loading bench registry...</div>
        ) : cases.length === 0 ? (
          <div className="p-8 text-center text-xs text-text-600">No cases found for this bench.</div>
        ) : (
          <div className="divide-y divide-border-200/60">
            {cases.map((c) => (
              <div key={c.case_cnr} className="p-4 hover:bg-surface-50 transition-colors flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-ink-900">
                      {c.case_cnr}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-surface-50 border border-border-200 font-medium font-mono text-ink-900">
                      {c.current_legal_state}
                    </span>
                  </div>
                  <div className="text-xs text-text-900 font-medium mt-1">
                    {c.case_title}
                  </div>
                  <div className="text-[11px] text-text-600 mt-0.5">
                    {c.order_count} orders recorded in Case-State DAG
                  </div>
                </div>

                <Link
                  href={`/court/cases/${c.case_cnr}`}
                  className="px-3 py-1.5 rounded-input bg-surface-50 hover:bg-surface-0 border border-border-200 text-xs font-medium text-ink-900 inline-flex items-center gap-1.5 transition-colors shadow-xs"
                >
                  Manage Orders <ArrowUpRight className="w-3.5 h-3.5 text-brass-600" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Register New Case Modal (CAS-01, CAS-02, CAS-03) */}
      {modalOpen && (
        <div className="fixed inset-0 bg-ink-900/40 backdrop-blur-xs flex items-center justify-center z-50 p-4 animate-in fade-in duration-150">
          <div className="bg-surface-0 rounded-card shadow-2xl border border-border-200 max-w-lg w-full p-6">
            <div className="flex items-center justify-between pb-4 border-b border-border-200 mb-4">
              <h3 className="font-semibold text-base text-ink-900">Register New Judicial Case</h3>
              <button
                onClick={() => setModalOpen(false)}
                className="text-text-600 hover:text-text-900 p-1 rounded"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateCase} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-text-900 mb-1">
                  Case Number Record (CNR)
                </label>
                <input
                  type="text"
                  required
                  value={cnr}
                  onChange={(e) => setCnr(e.target.value)}
                  placeholder="e.g. DLHC01-088210-2026"
                  className="w-full text-xs font-mono border border-border-200 rounded-input p-2.5 focus:border-brass-600 focus:outline-none"
                />
                <p className="text-[11px] text-text-600 mt-1">Must match pattern: [A-Z]{"{4}"}\d{"{2}"}-\d{"{6}"}-\d{"{4}"}</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-text-900 mb-1">
                  Case Title
                </label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Ramesh Kumar vs. MCD & Ors."
                  className="w-full text-xs border border-border-200 rounded-input p-2.5 focus:border-brass-600 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-text-900 mb-1">
                    Court Name
                  </label>
                  <input
                    type="text"
                    required
                    value={court}
                    onChange={(e) => setCourt(e.target.value)}
                    className="w-full text-xs border border-border-200 rounded-input p-2.5 focus:border-brass-600 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-text-900 mb-1">
                    Bench ID
                  </label>
                  <input
                    type="text"
                    required
                    value={bench}
                    onChange={(e) => setBench(e.target.value)}
                    className="w-full text-xs font-mono border border-border-200 rounded-input p-2.5 focus:border-brass-600 focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 pt-4 border-t border-border-200">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 border border-border-200 rounded-input text-xs font-medium hover:bg-surface-50 text-text-900"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-ink-900 text-surface-0 rounded-input text-xs font-semibold hover:bg-ink-700 disabled:opacity-50"
                >
                  {submitting ? "Registering..." : "Register Case"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

"use client";

import React, { useEffect, useState, use } from "react";
import Link from "next/link";
import { Scale, Plus, ArrowLeft, Download, FileText, CheckCircle2 } from "lucide-react";
import { DagTimeline } from "@/components/DagTimeline";

export default function CaseDetailPage({ params }: { params: Promise<{ cnr: string }> }) {
  const resolvedParams = use(params);
  const cnr = resolvedParams.cnr;

  const [caseData, setCaseData] = useState<any>(null);
  const [dagData, setDagData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [cRes, dRes] = await Promise.all([
          fetch(`/api/cases/${cnr}`),
          fetch(`/api/cases/${cnr}/dag`),
        ]);

        if (cRes.ok) setCaseData(await cRes.json());
        if (dRes.ok) setDagData(await dRes.json());
      } catch (err) {
        console.error("Failed to load case detail:", err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [cnr]);

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-12 text-center text-xs text-text-600">Loading case timeline...</div>;
  }

  if (!caseData) {
    return <div className="max-w-6xl mx-auto px-4 py-12 text-center text-xs text-verdict-red">Case not found.</div>;
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Back button */}
      <Link
        href="/court"
        className="inline-flex items-center gap-1.5 text-xs text-text-600 hover:text-ink-900 mb-6 font-medium"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Bench Cases
      </Link>

      {/* Case Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8 pb-6 border-b border-border-200">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs font-bold text-brass-600">
              {caseData.case_cnr}
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-surface-50 border border-border-200 font-semibold text-ink-900">
              {caseData.current_legal_state}
            </span>
          </div>
          <h1 className="text-2xl font-serif font-bold text-ink-900">
            {caseData.case_title}
          </h1>
          <p className="text-xs text-text-600 mt-1">
            {caseData.court_name} · Bench: <strong className="text-text-900 font-mono">{caseData.bench_id}</strong>
          </p>
        </div>

        <Link
          href={`/court/cases/${cnr}/orders/new`}
          className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-surface-0 rounded-input text-xs font-semibold hover:bg-ink-700 transition-colors shadow-sm self-start md:self-auto"
        >
          <Plus className="w-4 h-4 text-brass-600" />
          Issue New Order
        </Link>
      </div>

      {/* Temporal Case-State DAG */}
      <div className="mb-8">
        <DagTimeline
          caseCnr={cnr}
          currentLegalState={caseData.current_legal_state}
          nodes={dagData?.nodes || []}
          edges={dagData?.edges || []}
          portalBase="/court"
        />
      </div>

      {/* Orders List */}
      <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-border-200 flex items-center justify-between">
          <h2 className="font-semibold text-sm text-ink-900">Judicial Orders in DAG</h2>
          <span className="text-xs text-text-600 font-mono">{dagData?.nodes?.length || 0} orders issued</span>
        </div>

        {dagData?.nodes?.length === 0 ? (
          <div className="p-8 text-center text-xs text-text-600">
            No orders issued yet. Click &quot;Issue New Order&quot; to begin the judicial chain.
          </div>
        ) : (
          <div className="divide-y divide-border-200/60">
            {dagData?.nodes?.map((n: any) => {
              const d = n.data;
              return (
                <div key={d.order_id} className="p-4 hover:bg-surface-50 transition-colors flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/court/orders/${d.order_id}`}
                        className="font-mono text-xs font-bold text-ink-900 hover:text-brass-600"
                      >
                        {d.order_id}
                      </Link>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-surface-50 border border-border-200 font-semibold text-ink-900">
                        {d.state_effect}
                      </span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        d.derived_status === "IN_FORCE"
                          ? "bg-verdict-green/15 text-verdict-green"
                          : d.derived_status === "VACATED"
                          ? "bg-verdict-red/15 text-verdict-red"
                          : "bg-verdict-amberBg text-verdict-amber"
                      }`}>
                        {d.derived_status}
                      </span>
                    </div>
                    <div className="text-[11px] text-text-600 mt-1 font-mono">
                      Issued: {d.issued_at} | Root: {d.merkle_root.slice(0, 8)}...
                    </div>
                    {d.status_reason && (
                      <div className="text-[11px] text-verdict-red font-medium mt-0.5">
                        {d.status_reason}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <Link
                      href={`/court/orders/${d.order_id}`}
                      className="px-3 py-1.5 rounded-input bg-surface-50 hover:bg-surface-0 border border-border-200 text-xs font-medium text-ink-900 transition-colors"
                    >
                      View Details
                    </Link>
                    <a
                      href={`/api/orders/${d.order_id}/pdf`}
                      download
                      className="px-3 py-1.5 rounded-input bg-ink-900 hover:bg-ink-700 text-surface-0 text-xs font-medium transition-colors inline-flex items-center gap-1.5"
                    >
                      <Download className="w-3.5 h-3.5" /> PDF
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

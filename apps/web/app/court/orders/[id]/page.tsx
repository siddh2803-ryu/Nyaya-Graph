"use client";

import React, { useEffect, useState, use } from "react";
import Link from "next/link";
import { Scale, ArrowLeft, Download, ShieldCheck, CheckCircle2, GitBranch } from "lucide-react";
import { MerkleInspector } from "@/components/MerkleInspector";

export default function OrderDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const orderId = resolvedParams.id;

  const [orderData, setOrderData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const res = await fetch(`/api/orders/${orderId}`);
        if (res.ok) {
          const data = await res.json();
          setOrderData(data);
        }
      } catch (err) {
        console.error("Failed to load order detail:", err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [orderId]);

  if (loading) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-center text-xs text-text-600">Loading judicial order...</div>;
  }

  if (!orderData) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-center text-xs text-verdict-red">Order not found.</div>;
  }

  const o = orderData.order;
  const s = orderData.status;

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Back to Case */}
      <Link
        href={`/court/cases/${o.case_cnr}`}
        className="inline-flex items-center gap-1.5 text-xs text-text-600 hover:text-ink-900 mb-6 font-medium"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Case DAG
      </Link>

      {/* Issuance Success Header */}
      <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-sm mb-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-border-200">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="font-mono text-sm font-bold text-ink-900">{o.order_id}</span>
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                s?.status === "IN_FORCE"
                  ? "bg-verdict-green/15 text-verdict-green border border-verdict-green/30"
                  : s?.status === "VACATED"
                  ? "bg-verdict-red/15 text-verdict-red border border-verdict-red/30"
                  : "bg-verdict-amberBg text-verdict-amber border border-verdict-amber/30"
              }`}>
                {s?.status || "IN_FORCE"}
              </span>
            </div>
            <div className="text-xs text-text-600 font-mono">
              Case CNR: <Link href={`/court/cases/${o.case_cnr}`} className="text-brass-600 hover:underline">{o.case_cnr}</Link> · Bench: {o.bench_id}
            </div>
          </div>

          <a
            href={orderData.pdf_url}
            download
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-ink-900 hover:bg-ink-700 text-surface-0 rounded-input text-xs font-semibold transition-colors shadow-sm self-start md:self-auto"
          >
            <Download className="w-4 h-4 text-brass-600" />
            Download Official Stamped PDF (PDF-01)
          </a>
        </div>

        {/* Order Metadata Strip */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4 text-xs">
          <div>
            <span className="text-text-600 block text-[11px]">State Effect:</span>
            <strong className="font-mono text-ink-900">{o.state_effect}</strong>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Issued At:</span>
            <strong className="font-mono text-ink-900">{o.issued_at}</strong>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Ed25519 Signature:</span>
            <strong className="font-mono text-verdict-green flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" /> Validated
            </strong>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Clause Count:</span>
            <strong className="font-mono text-ink-900">{orderData.clauses.length} clauses</strong>
          </div>
        </div>
      </div>

      {/* Merkle Inspector (VIS-01) */}
      <div className="mb-8">
        <MerkleInspector
          merkleTree={orderData.merkle_tree}
          rootHex={o.merkle_root}
          clauses={orderData.clauses}
        />
      </div>

      {/* Quick Link back to DAG */}
      <div className="text-center pt-4">
        <Link
          href={`/court/cases/${o.case_cnr}`}
          className="inline-flex items-center gap-2 text-xs font-semibold text-brass-600 hover:underline"
        >
          <GitBranch className="w-4 h-4" />
          View this order in the Case-State DAG timeline
        </Link>
      </div>
    </div>
  );
}

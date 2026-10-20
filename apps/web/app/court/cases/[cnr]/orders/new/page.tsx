"use client";

import React, { useEffect, useState, use } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Scale, ArrowLeft, ShieldCheck, CheckCircle2, AlertCircle } from "lucide-react";
import { ClauseEditor, ClauseItem } from "@/components/ClauseEditor";
import { useToast } from "@/components/Toast";

const STATE_EFFECTS = [
  { value: "INTERIM_STAY_GRANTED", label: "INTERIM_STAY_GRANTED", desc: "Grants ad-interim stay on actions/demolitions" },
  { value: "EX_PARTE_STAY_GRANTED", label: "EX_PARTE_STAY_GRANTED", desc: "Urgent ex-parte interim injunction" },
  { value: "STAY_MODIFIED", label: "STAY_MODIFIED", desc: "Modifies previous stay order conditions or deposit amount" },
  { value: "STAY_VACATED", label: "STAY_VACATED", desc: "Vacates prior stay chain with immediate effect" },
  { value: "BAIL_GRANTED", label: "BAIL_GRANTED", desc: "Directs release on personal bond and surety" },
  { value: "BAIL_CANCELLED", label: "BAIL_CANCELLED", desc: "Cancels bail for breach of conditions" },
  { value: "DISPOSED", label: "DISPOSED", desc: "Final disposal of matter; terminates interim relief" },
  { value: "NO_STATE_CHANGE", label: "NO_STATE_CHANGE", desc: "Procedural directions without altering legal status" },
];

export default function NewOrderPage({ params }: { params: Promise<{ cnr: string }> }) {
  const resolvedParams = use(params);
  const cnr = resolvedParams.cnr;
  const router = useRouter();
  const { toast } = useToast();

  const [caseData, setCaseData] = useState<any>(null);
  const [existingOrders, setExistingOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Order Form State
  const [stateEffect, setStateEffect] = useState("INTERIM_STAY_GRANTED");
  const [parentOrderId, setParentOrderId] = useState<string>("");
  const [clauses, setClauses] = useState<ClauseItem[]>([
    {
      id: "1",
      type: "HEADER_META",
      text: "IN THE HIGH COURT OF DELHI AT NEW DELHI\nBEFORE HON'BLE DIVISION BENCH IV",
    },
    {
      id: "2",
      type: "FACTS",
      text: "The petitioner challenges the immediate demolition action initiated without statutory notice.",
    },
    {
      id: "3",
      type: "OPERATIVE_DIRECTIVE",
      text: "Ad-interim stay granted subject to deposit of Rs. 5,00,000 within 7 days.",
    },
  ]);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [cRes, dRes] = await Promise.all([
          fetch(`/api/cases/${cnr}`),
          fetch(`/api/cases/${cnr}/dag`),
        ]);

        if (cRes.ok) setCaseData(await cRes.json());
        if (dRes.ok) {
          const dag = await dRes.json();
          const ords = dag.nodes || [];
          setExistingOrders(ords);
          if (ords.length > 0) {
            // Default parent to latest order
            setParentOrderId(ords[ords.length - 1].id);
            setStateEffect("STAY_MODIFIED");
          }
        }
      } catch (err) {
        console.error("Failed to load case data:", err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [cnr]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate clause requirements (ISS-01)
    const headerCount = clauses.filter((c) => c.type === "HEADER_META").length;
    const operativeCount = clauses.filter((c) => c.type === "OPERATIVE_DIRECTIVE").length;

    if (headerCount !== 1) {
      toast({
        type: "error",
        title: "Validation Error",
        message: "Order must contain exactly one HEADER_META clause.",
      });
      return;
    }

    if (operativeCount < 1) {
      toast({
        type: "error",
        title: "Validation Error",
        message: "Order must contain at least one OPERATIVE_DIRECTIVE clause.",
      });
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch(`/api/cases/${cnr}/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          state_effect: stateEffect,
          parent_order_id: existingOrders.length > 0 ? parentOrderId : null,
          clauses: clauses.map((c) => ({
            type: c.type,
            text: c.text,
          })),
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.message || "Failed to issue order");
      }

      const issued = await res.json();
      toast({
        type: "success",
        title: "Order Signed & Stamped (ISS-08)",
        message: `Order ${issued.order_id} issued with Ed25519 signature and signed QR.`,
      });

      router.push(`/court/orders/${issued.order_id}`);
    } catch (err: any) {
      toast({
        type: "error",
        title: "Issuance Failed",
        message: err.message || "Could not issue judicial order",
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-center text-xs text-text-600">Loading issuance editor...</div>;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Back button */}
      <Link
        href={`/court/cases/${cnr}`}
        className="inline-flex items-center gap-1.5 text-xs text-text-600 hover:text-ink-900 mb-6 font-medium"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Case Overview
      </Link>

      {/* Header */}
      <div className="mb-6 pb-4 border-b border-border-200">
        <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-brass-600 mb-1">
          <Scale className="w-3.5 h-3.5" />
          <span>JUDICIAL ISSUANCE WORKFLOW (JOURNEY J1 &amp; J2)</span>
        </div>
        <h1 className="text-2xl font-serif font-bold text-ink-900">
          Issue &amp; Sign Judicial Order
        </h1>
        <p className="text-xs text-text-600 mt-1">
          Case: <strong className="text-text-900">{caseData?.case_title}</strong> ({cnr})
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Step 1: Parent & State Effect Picker */}
        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm space-y-4">
          <h2 className="text-sm font-semibold text-ink-900">1. State Effect &amp; DAG Parentage (ISS-03)</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-text-900 mb-1">
                State Effect
              </label>
              <select
                value={stateEffect}
                onChange={(e) => setStateEffect(e.target.value)}
                className="w-full text-xs font-mono font-medium bg-surface-50 border border-border-200 rounded-input p-2.5 text-ink-900 focus:border-brass-600 focus:outline-none"
              >
                {STATE_EFFECTS.map((eff) => (
                  <option key={eff.value} value={eff.value}>
                    {eff.label}
                  </option>
                ))}
              </select>
              <p className="text-[11px] text-text-600 mt-1">
                {STATE_EFFECTS.find((e) => e.value === stateEffect)?.desc}
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-text-900 mb-1">
                Parent Order in DAG
              </label>
              {existingOrders.length === 0 ? (
                <div className="p-2.5 bg-surface-50 border border-border-200 rounded-input text-xs font-mono text-text-600">
                  First Order of Case (Genesis — No Parent)
                </div>
              ) : (
                <select
                  value={parentOrderId}
                  onChange={(e) => setParentOrderId(e.target.value)}
                  className="w-full text-xs font-mono font-medium bg-surface-50 border border-border-200 rounded-input p-2.5 text-ink-900 focus:border-brass-600 focus:outline-none"
                >
                  {existingOrders.map((ord: any) => (
                    <option key={ord.id} value={ord.id}>
                      {ord.id} ({ord.data.state_effect} - {ord.data.derived_status})
                    </option>
                  ))}
                </select>
              )}
              <p className="text-[11px] text-text-600 mt-1">
                Parent order in case DAG that this order supersedes or follows.
              </p>
            </div>
          </div>
        </div>

        {/* Step 2: Structured Clause Editor */}
        <div className="p-5 bg-surface-0 rounded-card border border-border-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink-900">2. Structured Clause Editor (ISS-01)</h2>
            <span className="text-xs text-text-600">RFC 6962 Leaf Hashing Unit</span>
          </div>

          <ClauseEditor clauses={clauses} onChange={setClauses} />
        </div>

        {/* Step 3: Review Summary Card (Journey J1 Step 4) */}
        <div className="p-5 bg-ink-900 text-surface-0 rounded-card shadow-sm space-y-3">
          <div className="flex items-center justify-between border-b border-ink-700 pb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-border-200">
              Issuance Summary Card (J1)
            </span>
            <span className="text-xs font-mono font-semibold text-brass-600">
              Bench: {caseData?.bench_id || "DLHC-DB-04"}
            </span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div>
              <span className="text-border-200 block text-[11px]">Clauses Count:</span>
              <strong className="font-mono">{clauses.length} clauses</strong>
            </div>
            <div>
              <span className="text-border-200 block text-[11px]">State Effect:</span>
              <strong className="font-mono text-brass-600">{stateEffect}</strong>
            </div>
            <div>
              <span className="text-border-200 block text-[11px]">Parent Order:</span>
              <strong className="font-mono">{parentOrderId || "None (Genesis)"}</strong>
            </div>
            <div>
              <span className="text-border-200 block text-[11px]">Signing Key:</span>
              <strong className="font-mono">Ed25519 Active</strong>
            </div>
          </div>
        </div>

        {/* Sign & Issue Button */}
        <div className="flex items-center justify-end gap-3 pt-4">
          <Link
            href={`/court/cases/${cnr}`}
            className="px-5 py-2.5 border border-border-200 rounded-input text-xs font-medium hover:bg-surface-0 text-text-900 transition-colors"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-ink-900 text-surface-0 rounded-input text-xs font-semibold hover:bg-ink-700 transition-colors shadow-md disabled:opacity-50"
          >
            <ShieldCheck className="w-4 h-4 text-brass-600" />
            {submitting ? "Signing & Stamping PDF..." : "Sign and Issue Order (ISS-05)"}
          </button>
        </div>
      </form>
    </div>
  );
}

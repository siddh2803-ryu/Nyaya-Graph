"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  UploadCloud,
  FileText,
  ShieldCheck,
  Printer,
  RotateCcw,
  Sparkles,
  ExternalLink,
  Info,
} from "lucide-react";
import { useToast } from "@/components/Toast";
import { VerdictBanner } from "@/components/VerdictBanner";
import { CheckRow } from "@/components/CheckRow";
import { DiffViewer } from "@/components/DiffViewer";
import { MerkleInspector } from "@/components/MerkleInspector";
import { DagTimeline } from "@/components/DagTimeline";

interface VerificationCheck {
  signature: "pass" | "fail" | "skipped" | "offline";
  integrity: "pass" | "fail" | "skipped" | "offline";
  status: "pass" | "fail" | "skipped" | "offline";
}

interface VerificationLeaf {
  index: number;
  type: string;
  state: "intact" | "redacted" | "tampered";
  display_text: string;
  leaf_hash: string;
  diff?: {
    expected: string;
    found: string;
    tokens: Array<{ type: "equal" | "removed" | "added"; text: string }>;
  } | null;
}

interface VerificationResult {
  verdict: "GREEN" | "AMBER" | "RED";
  reason_codes: string[];
  order_id: string | null;
  case_cnr: string | null;
  case_title: string | null;
  court_name: string | null;
  bench_id: string | null;
  issued_at: string | null;
  checks: VerificationCheck;
  leaves: VerificationLeaf[];
  status: {
    derived_status: string;
    affecting_order_id: string | null;
    reason: string;
  };
  duration_ms: number;
}

const SAMPLE_FIXTURES = [
  { id: "ORD-2026-1018-02", label: "F1: Genuine In-Force (Case B Bail)", file: "F01_in_force_untouched.pdf" },
  { id: "ORD-FIX-01", label: "F2: Tampered Operative (₹5L -> ₹50K)", file: "F02_operative_clause_tampered.pdf" },
  { id: "ORD-2026-1012-01", label: "F6: Superseded / Vacated (Case A #101)", file: "F06_superseded_vacated.pdf" },
  { id: "ORD-FIX-MOD-01", label: "F7: Modified Order", file: "F07_modified_order.pdf" },
  { id: "ORD-FIX-01", label: "F10: XMP Stripped (QR Recovery)", file: "F10_xmp_stripped.pdf" },
];

export default function VerifyPage() {
  const { toast } = useToast();
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState<VerificationResult | null>(null);
  const [activeTab, setActiveTab] = useState<"audit" | "tree" | "dag">("audit");

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleFile = async (file: File) => {
    if (!file.name.endsWith(".pdf") && file.type !== "application/pdf") {
      toast({
        type: "error",
        title: "Unsupported File",
        message: "Only PDF documents (up to 10 MB) are accepted for forensic verification.",
      });
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      toast({
        type: "error",
        title: "File Too Large",
        message: "Document exceeds maximum upload size of 10 MB.",
      });
      return;
    }

    setSelectedFile(file);
    await executeVerify(file);
  };

  const executeVerify = async (file: File) => {
    setVerifying(true);
    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch("http://localhost:8000/api/verify", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({ message: "Verification failed" }));
        throw new Error(err.message || "Verification request failed");
      }

      const data: VerificationResult = await res.json();
      setResult(data);
      toast({
        type: data.verdict === "GREEN" ? "success" : data.verdict === "AMBER" ? "info" : "error",
        title: `Verification Complete: ${data.verdict}`,
        message: `Processed in ${data.duration_ms} ms.`,
      });
    } catch (err: any) {
      toast({
        type: "error",
        title: "Verification Error",
        message: err.message || "Failed to communicate with verification API.",
      });
    } finally {
      setVerifying(false);
    }
  };

  const loadFixtureByOrderId = async (orderId: string) => {
    setVerifying(true);
    try {
      const res = await fetch("http://localhost:8000/api/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ order_id: orderId }),
      });

      if (!res.ok) {
        throw new Error("Fixture verification failed");
      }

      const data: VerificationResult = await res.json();
      setResult(data);
      setSelectedFile(new File([], `${orderId}.pdf`));
      toast({
        type: data.verdict === "GREEN" ? "success" : data.verdict === "AMBER" ? "info" : "error",
        title: `Fixture Verified: ${data.verdict}`,
        message: `Verdict: ${data.verdict} (${data.reason_codes.join(", ")})`,
      });
    } catch (err: any) {
      toast({
        type: "error",
        title: "Load Error",
        message: err.message || "Could not load fixture",
      });
    } finally {
      setVerifying(false);
    }
  };

  const resetVerification = () => {
    setSelectedFile(null);
    setResult(null);
    setActiveTab("audit");
  };

  const tamperedLeaves = result?.leaves.filter((l) => l.state === "tampered") || [];

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 md:py-12">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-verdict-green/10 text-verdict-green text-xs font-semibold mb-3 border border-verdict-green/20">
          <ShieldCheck className="w-3.5 h-3.5" />
          Public Verification Surface (No Login Required)
        </div>
        <h1 className="text-2xl md:text-3xl font-serif font-bold text-ink-900 tracking-tight">
          Forensic Judicial Order Verifier
        </h1>
        <p className="text-sm text-text-600 max-w-xl mx-auto mt-2">
          Drop any court order PDF to verify bench Ed25519 signature validity, clause-level Merkle integrity, and temporal Case-State DAG enforceability.
        </p>

        {/* Quick-Load Sample Fixtures */}
        {!result && (
          <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs font-medium text-text-600 mr-1 flex items-center gap-1">
              <Sparkles className="w-3 h-3 text-brass-600" />
              Demo Fixtures:
            </span>
            {SAMPLE_FIXTURES.map((f) => (
              <button
                key={f.label}
                type="button"
                onClick={() => loadFixtureByOrderId(f.id)}
                disabled={verifying}
                className="text-xs font-medium px-2.5 py-1 rounded-md bg-surface-50 border border-border-200 text-ink-900 hover:border-brass-600 hover:bg-brass-600/5 transition-colors disabled:opacity-50"
              >
                {f.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {!result ? (
        /* Upload Dropzone (VER-01) */
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`relative border-2 border-dashed rounded-card p-10 md:p-14 text-center transition-all bg-surface-0 shadow-sm ${
            dragActive
              ? "border-brass-600 bg-brass-600/5 ring-4 ring-brass-600/20"
              : "border-border-200 hover:border-text-600"
          }`}
        >
          <input
            type="file"
            id="file-upload"
            accept=".pdf,application/pdf"
            onChange={handleChange}
            disabled={verifying}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            aria-label="Upload PDF for verification"
          />

          <div className="w-16 h-16 rounded-full bg-brass-600/10 text-brass-600 flex items-center justify-center mx-auto mb-4">
            <UploadCloud className="w-8 h-8" />
          </div>

          <h3 className="text-base md:text-lg font-serif font-bold text-ink-900">
            {verifying ? "Executing Forensic Checks..." : "Drag and drop court order PDF here"}
          </h3>
          <p className="text-xs md:text-sm text-text-600 mt-1 max-w-sm mx-auto">
            Files are processed strictly in-memory and discarded. Accepts standard court PDFs up to 10 MB.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <label
              htmlFor="file-upload"
              className={`px-4 py-2 rounded-input text-xs md:text-sm font-semibold text-white bg-ink-900 hover:bg-ink-700 shadow-sm cursor-pointer transition-colors ${
                verifying ? "opacity-50 cursor-not-allowed" : ""
              }`}
            >
              {verifying ? "Analyzing Hashes & Signatures..." : "Choose File"}
            </label>
          </div>
        </div>
      ) : (
        /* Verification Results View (VER-06 to VER-11) */
        <div className="space-y-6">
          {/* Action Bar */}
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={resetVerification}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-input text-xs font-semibold text-text-700 bg-surface-50 border border-border-200 hover:bg-surface-0 transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Verify Another Document
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-input text-xs font-semibold text-ink-900 bg-surface-0 border border-border-200 hover:border-brass-600 shadow-xs transition-colors"
            >
              <Printer className="w-3.5 h-3.5" />
              Print Audit Certificate (VER-11)
            </button>
          </div>

          {/* 1. Verdict Banner */}
          <VerdictBanner
            verdict={result.verdict}
            reasonCodes={result.reason_codes}
            statusReason={result.status.reason}
            affectingOrderId={result.status.affecting_order_id}
          />

          {/* 2. Document & Case Metadata Card */}
          <div className="rounded-card border border-border-200 bg-surface-0 p-5 shadow-xs">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-text-600 mb-3">
              Order Provenance & Record
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
              <div>
                <span className="text-text-600 block">Order ID</span>
                <span className="font-mono font-bold text-ink-900 text-sm">
                  {result.order_id || "Unregistered"}
                </span>
              </div>
              <div>
                <span className="text-text-600 block">Case CNR</span>
                {result.case_cnr ? (
                  <Link
                    href={`/court/cases/${result.case_cnr}`}
                    className="font-mono font-semibold text-brass-600 hover:underline inline-flex items-center gap-1"
                  >
                    {result.case_cnr} <ExternalLink className="w-3 h-3" />
                  </Link>
                ) : (
                  <span className="text-text-600">N/A</span>
                )}
              </div>
              <div>
                <span className="text-text-600 block">Issuing Bench</span>
                <span className="font-semibold text-ink-900">
                  {result.bench_id || "Unknown"}
                </span>
              </div>
              <div>
                <span className="text-text-600 block">Verification Latency</span>
                <span className="font-mono font-semibold text-emerald-700">
                  {result.duration_ms} ms (Target &lt; 3,000 ms)
                </span>
              </div>
            </div>
            {result.case_title && (
              <div className="mt-3 pt-3 border-t border-border-200 text-xs">
                <span className="text-text-600">Case Title:</span>{" "}
                <span className="font-semibold text-ink-900">{result.case_title}</span>
              </div>
            )}
          </div>

          {/* 3. Three Deterministic Checks (CheckRow) */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-text-600">
              Three-Tier Deterministic Security Checks
            </h3>
            <CheckRow
              checkNumber={1}
              title="Digital Signature (PyNaCl Ed25519)"
              subtitle="Rebuilds canonical c14n-v1 payload and verifies signature against Delhi High Court public key registry"
              status={result.checks.signature}
              detail={
                result.checks.signature === "pass"
                  ? "Signature validated against official bench verification key."
                  : "Cryptographic signature mismatch or unauthorized signing key."
              }
            />
            <CheckRow
              checkNumber={2}
              title="Clause-Level Merkle Tree Integrity (RFC 6962)"
              subtitle="Re-salts and hashes each clause independently; compares reconstructed root to signed root"
              status={result.checks.integrity}
              detail={
                result.checks.integrity === "pass"
                  ? `All ${result.leaves.length} clauses cryptographically match the bench Merkle root.`
                  : `Integrity failed: detected content alteration in ${tamperedLeaves.length} clause(s).`
              }
            />
            <CheckRow
              checkNumber={3}
              title="Temporal Case-State DAG Enforceability"
              subtitle="Queries append-only DAG to confirm order has not been superseded, vacated, or case disposed"
              status={result.checks.status}
              detail={result.status.reason}
            />
          </div>

          {/* 4. Localized Tamper Word Diff (if any tampered clauses exist) */}
          {tamperedLeaves.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="inline-block w-2.5 h-2.5 rounded-full bg-red-600 animate-pulse"></span>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-red-700">
                  Tamper Localisation & Word-Level Diff (VER-04)
                </h3>
              </div>
              {tamperedLeaves.map((leaf) => (
                <DiffViewer
                  key={leaf.index}
                  clauseIndex={leaf.index}
                  clauseType={leaf.type}
                  expectedText={leaf.diff?.expected || "[Original text not in document]"}
                  foundText={leaf.diff?.found || leaf.display_text}
                  tokens={leaf.diff?.tokens || []}
                />
              ))}
            </div>
          )}

          {/* 5. Forensic Inspectors Tabs */}
          <div className="border-t border-border-200 pt-6">
            <div className="flex items-center gap-4 border-b border-border-200 mb-6">
              <button
                type="button"
                onClick={() => setActiveTab("audit")}
                className={`pb-3 text-sm font-semibold transition-colors border-b-2 ${
                  activeTab === "audit"
                    ? "border-ink-900 text-ink-900"
                    : "border-transparent text-text-600 hover:text-ink-900"
                }`}
              >
                Clause Audit Breakdown ({result.leaves.length})
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("tree")}
                className={`pb-3 text-sm font-semibold transition-colors border-b-2 ${
                  activeTab === "tree"
                    ? "border-ink-900 text-ink-900"
                    : "border-transparent text-text-600 hover:text-ink-900"
                }`}
              >
                Merkle Tree Inspector (VIS-01)
              </button>
              {result.case_cnr && (
                <button
                  type="button"
                  onClick={() => setActiveTab("dag")}
                  className={`pb-3 text-sm font-semibold transition-colors border-b-2 ${
                    activeTab === "dag"
                      ? "border-ink-900 text-ink-900"
                      : "border-transparent text-text-600 hover:text-ink-900"
                  }`}
                >
                  Case DAG Timeline (VIS-03)
                </button>
              )}
            </div>

            {/* Tab: Clause Audit Breakdown */}
            {activeTab === "audit" && (
              <div className="space-y-3">
                {result.leaves.map((c) => {
                  const isTampered = c.state === "tampered";
                  const isRedacted = c.state === "redacted";
                  return (
                    <div
                      key={c.index}
                      className={`p-4 rounded-card border transition-all ${
                        isTampered
                          ? "bg-red-50/40 border-red-300"
                          : isRedacted
                          ? "bg-surface-50 border-dashed border-border-200 opacity-80"
                          : "bg-surface-0 border-border-200"
                      }`}
                    >
                      <div className="flex items-center justify-between text-xs mb-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-text-600">
                            [C{c.index + 1}]
                          </span>
                          <span className="px-2 py-0.5 rounded font-mono bg-ink-900/5 text-ink-900 font-medium">
                            {c.type}
                          </span>
                        </div>
                        <span
                          className={`text-xs font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
                            isTampered
                              ? "bg-red-100 text-red-800 border border-red-200"
                              : isRedacted
                              ? "bg-gray-100 text-gray-700 border border-gray-200"
                              : "bg-emerald-100 text-emerald-800 border border-emerald-200"
                          }`}
                        >
                          {c.state}
                        </span>
                      </div>
                      <p className={`text-xs md:text-sm font-sans ${isRedacted ? "italic text-text-600" : "text-ink-900"}`}>
                        {c.display_text}
                      </p>
                      <div className="mt-2 text-[10px] font-mono text-text-600">
                        Leaf Hash: <code className="bg-surface-50 px-1 py-0.5 rounded">{c.leaf_hash}</code>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Tab: Merkle Tree Inspector */}
            {activeTab === "tree" && (
              <MerkleInspector
                rootHex={result.leaves[0]?.leaf_hash || ""}
                clauses={result.leaves.map((l) => ({
                  index: l.index,
                  type: l.type,
                  display_text: l.display_text,
                  leaf_hash: l.leaf_hash,
                  redacted: l.state === "redacted",
                }))}
              />
            )}

            {/* Tab: Case DAG Timeline */}
            {activeTab === "dag" && result.case_cnr && (
              <div className="bg-surface-0 p-6 rounded-card border border-border-200">
                <DagTimeline caseCnr={result.case_cnr} activeOrderId={result.order_id || undefined} />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

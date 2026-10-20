import Link from "next/link";
import { Scale, Briefcase, FileSearch, ArrowRight, ShieldCheck, GitBranch, EyeOff, Bot } from "lucide-react";

export default function Home() {
  return (
    <div className="max-w-6xl mx-auto px-4 py-12 md:py-16">
      {/* Hero Header */}
      <div className="text-center max-w-3xl mx-auto mb-16">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brass-600/10 text-brass-600 text-xs font-semibold mb-4 border border-brass-600/20">
          Reforged &apos;26 BPIT Delhi · Team Eclipse
        </div>
        <h1 className="text-3xl md:text-5xl font-serif font-bold text-ink-900 tracking-tight mb-4">
          Judicial Order Integrity &amp; Temporal Enforceability
        </h1>
        <p className="text-base md:text-lg text-text-600 leading-relaxed">
          Verify Indian court orders in under 3 seconds down to the exact word, and instantly detect whether an authentic order has been vacated, modified, or stayed.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/verify"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-input bg-ink-900 text-surface-0 font-medium hover:bg-ink-700 transition-colors shadow-md text-sm"
          >
            <FileSearch className="w-4 h-4 text-brass-600" />
            Verify a Document (Public)
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/court"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-input bg-surface-0 text-ink-900 font-medium border border-border-200 hover:bg-surface-50 transition-colors text-sm"
          >
            <Scale className="w-4 h-4 text-ink-700" />
            Open Court Portal
          </Link>
        </div>
      </div>

      {/* The Four Pillars Summary (Section 1.5) */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-16">
        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <ShieldCheck className="w-5 h-5 text-verdict-green" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Clause-Level Merkle Tree</h3>
          <p className="text-xs text-text-600 leading-relaxed">
            Tamper detection pinpointed to the exact clause and words (RFC 6962 tree hash + Ed25519 signature).
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <GitBranch className="w-5 h-5 text-brass-600" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Case-State DAG</h3>
          <p className="text-xs text-text-600 leading-relaxed">
            Anti-replay protection dynamically deriving whether an order is in force, modified, or vacated.
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <EyeOff className="w-5 h-5 text-ink-700" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Selective Disclosure</h3>
          <p className="text-xs text-text-600 leading-relaxed">
            Redact sensitive facts and witness details while the operative order cryptographically verifies.
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-sm">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <Bot className="w-5 h-5 text-verdict-amber" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Obligation Extractor</h3>
          <p className="text-xs text-text-600 leading-relaxed">
            Deadlines, surety amounts, and IPC-to-BNS statute mapping with strict regex fallback.
          </p>
        </div>
      </div>

      {/* Role Navigation Cards (Section 7.6) */}
      <h2 className="text-lg font-semibold text-ink-900 mb-6 text-center">
        Explore Portals by Stakeholder Role
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Link
          href="/court"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-sm hover:shadow-md"
        >
          <div className="flex items-center justify-between mb-4">
            <div className="w-10 h-10 rounded bg-ink-900 text-surface-0 flex items-center justify-center font-bold">
              <Scale className="w-5 h-5" />
            </div>
            <span className="text-xs font-mono font-medium text-brass-600">ISSUER PORTAL</span>
          </div>
          <h3 className="text-base font-semibold text-ink-900 mb-2 group-hover:text-brass-600 transition-colors">
            Court Issuance Portal
          </h3>
          <p className="text-xs text-text-600 mb-4 leading-relaxed">
            Draft structured clauses, bind parent orders in the case DAG, sign with Ed25519 bench key, and stamp PDF with signed QR &amp; XMP manifest.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Enter as Registrar <ArrowRight className="w-3.5 h-3.5 text-brass-600" />
          </div>
        </Link>

        <Link
          href="/vault"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-sm hover:shadow-md"
        >
          <div className="flex items-center justify-between mb-4">
            <div className="w-10 h-10 rounded bg-ink-700 text-surface-0 flex items-center justify-center font-bold">
              <Briefcase className="w-5 h-5" />
            </div>
            <span className="text-xs font-mono font-medium text-brass-600">LAWYER VAULT</span>
          </div>
          <h3 className="text-base font-semibold text-ink-900 mb-2 group-hover:text-brass-600 transition-colors">
            Lawyer Intelligence Vault
          </h3>
          <p className="text-xs text-text-600 mb-4 leading-relaxed">
            Organize cases by timeline, review AI obligations with clause source highlights, map IPC/CrPC citations to BNS/BNSS, and export redacted copies.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Enter as Advocate <ArrowRight className="w-3.5 h-3.5 text-brass-600" />
          </div>
        </Link>

        <Link
          href="/verify"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-sm hover:shadow-md"
        >
          <div className="flex items-center justify-between mb-4">
            <div className="w-10 h-10 rounded bg-verdict-green text-surface-0 flex items-center justify-center font-bold">
              <FileSearch className="w-5 h-5" />
            </div>
            <span className="text-xs font-mono font-medium text-verdict-green">PUBLIC VERIFIER</span>
          </div>
          <h3 className="text-base font-semibold text-ink-900 mb-2 group-hover:text-brass-600 transition-colors">
            Forensic Verifier
          </h3>
          <p className="text-xs text-text-600 mb-4 leading-relaxed">
            Drop any court order PDF to check bench signature validity, inspect clause-level Merkle tree integrity, and evaluate current enforceability in under 3 seconds.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Verify Order Now <ArrowRight className="w-3.5 h-3.5 text-verdict-green" />
          </div>
        </Link>
      </div>
    </div>
  );
}

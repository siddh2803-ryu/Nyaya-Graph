import Link from "next/link";
import {
  Scale,
  Briefcase,
  FileSearch,
  ArrowRight,
  ShieldCheck,
  GitBranch,
  EyeOff,
  ScrollText,
  Lock,
  CheckCircle2,
  FileCode,
  Layers,
  Terminal,
} from "lucide-react";

export default function Home() {
  return (
    <div className="max-w-6xl mx-auto px-4 py-12 md:py-16">
      {/* Hero Header */}
      <div className="text-center max-w-4xl mx-auto mb-16">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded bg-ink-900/5 text-ink-900 text-xs font-mono font-semibold mb-4 border border-border-200">
          <ShieldCheck className="w-3.5 h-3.5 text-brass-600" />
          <span>JUDICIAL DOCUMENT INTEGRITY AND TEMPORAL ENFORCEMENT</span>
        </div>
        <h1 className="text-3xl md:text-5xl font-serif font-bold text-ink-900 tracking-tight mb-4">
          Cryptographic Authentication and Temporal Verification for Indian Court Orders
        </h1>
        <p className="text-base md:text-lg text-text-600 leading-relaxed max-w-3xl mx-auto">
          Verify judicial orders in under 3 seconds down to the exact word using RFC 6962 Merkle trees.
          Instantly detect whether an authentic order has been stayed, vacated, or superseded across
          an append-only Case-State Directed Acyclic Graph.
        </p>

        {/* Primary Action Buttons */}
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Link
            href="/verify"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-input bg-ink-900 text-surface-0 font-medium hover:bg-ink-700 transition-colors shadow-sm text-sm"
          >
            <FileSearch className="w-4 h-4 text-brass-600" />
            Verify a Document (Public)
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/court"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-input bg-surface-0 text-ink-900 font-medium border border-border-200 hover:bg-surface-50 transition-colors text-sm shadow-xs"
          >
            <Scale className="w-4 h-4 text-ink-700" />
            Court Issuance Portal
          </Link>
          <Link
            href="/vault"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-input bg-surface-0 text-ink-900 font-medium border border-border-200 hover:bg-surface-50 transition-colors text-sm shadow-xs"
          >
            <Briefcase className="w-4 h-4 text-brass-600" />
            Lawyer Vault
          </Link>
        </div>
      </div>

      {/* The Four Core Pillars */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-16">
        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-xs">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <ShieldCheck className="w-5 h-5 text-verdict-green" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Clause-Level Merkle Tree</h3>
          <p className="text-xs text-text-600 leading-relaxed font-sans">
            Tamper detection pinpointed to the exact clause and word using RFC 6962 tree hashes,
            canonicalized clauses (c14n-v1), individual cryptographic salts, and Ed25519 digital signatures.
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-xs">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <GitBranch className="w-5 h-5 text-brass-600" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Case-State DAG</h3>
          <p className="text-xs text-text-600 leading-relaxed font-sans">
            Anti-replay protection dynamically deriving whether an order is in force, modified, or vacated.
            Prevents fraudulent execution of vacated interim orders or disposed litigation.
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-xs">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <EyeOff className="w-5 h-5 text-ink-700" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Selective Disclosure</h3>
          <p className="text-xs text-text-600 leading-relaxed font-sans">
            Redact sensitive factual narratives and witness details while the operative judicial directive
            remains cryptographically verifiable against the issuing bench public key.
          </p>
        </div>

        <div className="p-6 bg-surface-0 rounded-card border border-border-200 shadow-xs">
          <div className="w-10 h-10 rounded-input bg-ink-900/5 flex items-center justify-center mb-4 text-ink-900">
            <ScrollText className="w-5 h-5 text-verdict-amber" />
          </div>
          <h3 className="font-semibold text-sm text-ink-900 mb-2">Statutory Obligation Engine</h3>
          <p className="text-xs text-text-600 leading-relaxed font-sans">
            Grounded regex extraction of compliance deadlines and surety amounts, with deterministic
            mapping from legacy IPC and CrPC citations to the new Bharatiya Nyaya Sanhita (BNS) and BNSS.
          </p>
        </div>
      </div>

      {/* Engineering Architecture & Security Specification */}
      <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm p-6 md:p-8 mb-16">
        <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 mb-6 border-b border-border-200 gap-2">
          <div>
            <span className="text-xs font-mono font-semibold text-brass-600 uppercase tracking-wider block mb-1">
              Deterministic Verification Architecture
            </span>
            <h2 className="text-xl font-serif font-bold text-ink-900">
              Cryptographic Execution Pipeline
            </h2>
          </div>
          <div className="flex items-center gap-2 text-xs font-mono text-text-600 bg-surface-50 px-3 py-1.5 rounded border border-border-200">
            <Lock className="w-3.5 h-3.5 text-verdict-green" />
            <span>RFC 6962 · Ed25519 · SHA-256</span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="space-y-2 p-4 rounded-card bg-surface-50 border border-border-200/80">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-ink-900">
              <span className="w-5 h-5 rounded bg-ink-900 text-surface-0 flex items-center justify-center text-[10px]">
                1
              </span>
              <span>Canonical Payload (c14n-v1)</span>
            </div>
            <p className="text-xs text-text-600 leading-relaxed font-sans">
              Judicial text is normalized via UTF-8 NFC whitespace canonicalization. Each clause is paired
              with a 16-byte cryptographically secure random salt to safeguard against dictionary attacks.
            </p>
          </div>

          <div className="space-y-2 p-4 rounded-card bg-surface-50 border border-border-200/80">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-ink-900">
              <span className="w-5 h-5 rounded bg-ink-900 text-surface-0 flex items-center justify-center text-[10px]">
                2
              </span>
              <span>Bench Digital Signature</span>
            </div>
            <p className="text-xs text-text-600 leading-relaxed font-sans">
              The root digest and case metadata are signed using the issuing High Court bench Ed25519 private
              key and embedded directly into standard PDF XMP metadata and signed QR code matrices.
            </p>
          </div>

          <div className="space-y-2 p-4 rounded-card bg-surface-50 border border-border-200/80">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-ink-900">
              <span className="w-5 h-5 rounded bg-ink-900 text-surface-0 flex items-center justify-center text-[10px]">
                3
              </span>
              <span>Append-Only Case DAG</span>
            </div>
            <p className="text-xs text-text-600 leading-relaxed font-sans">
              Orders are hashed to prior case nodes via immutable DAG links. Legal standing (IN_FORCE,
              MODIFIED, VACATED, DISPOSED) is resolved dynamically through graph traversal, never mutated in place.
            </p>
          </div>
        </div>

        <div className="mt-6 pt-6 border-t border-border-200 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono">
          <div>
            <span className="text-text-600 block text-[11px]">Processing Latency:</span>
            <span className="font-semibold text-ink-900">Target &lt; 3,000 ms</span>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Memory Retention:</span>
            <span className="font-semibold text-verdict-green">0 Bytes Persisted</span>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Signature Standard:</span>
            <span className="font-semibold text-ink-900">Ed25519 (RFC 8032)</span>
          </div>
          <div>
            <span className="text-text-600 block text-[11px]">Digest Algorithm:</span>
            <span className="font-semibold text-ink-900">RFC 6962 SHA-256</span>
          </div>
        </div>
      </div>

      {/* Role Navigation Cards */}
      <h2 className="text-lg font-serif font-bold text-ink-900 mb-6 text-center">
        Explore Judicial Workflows by Stakeholder Role
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Link
          href="/court"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-xs hover:shadow-md"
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
          <p className="text-xs text-text-600 mb-4 leading-relaxed font-sans">
            Draft structured clauses, bind parent orders in the case DAG, sign with Ed25519 bench key,
            and stamp PDF documents with signed QR codes and XMP manifests.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Enter as Registrar <ArrowRight className="w-3.5 h-3.5 text-brass-600" />
          </div>
        </Link>

        <Link
          href="/vault"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-xs hover:shadow-md"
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
          <p className="text-xs text-text-600 mb-4 leading-relaxed font-sans">
            Organize cases by timeline, review compliance obligations with clause source highlights,
            map IPC/CrPC citations to BNS/BNSS, and export redacted copies.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Enter as Advocate <ArrowRight className="w-3.5 h-3.5 text-brass-600" />
          </div>
        </Link>

        <Link
          href="/verify"
          className="group p-6 bg-surface-0 rounded-card border border-border-200 hover:border-brass-600 transition-all shadow-xs hover:shadow-md"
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
          <p className="text-xs text-text-600 mb-4 leading-relaxed font-sans">
            Drop any court order PDF to check bench signature validity, inspect clause-level Merkle tree
            integrity, and evaluate current enforceability in under 3 seconds.
          </p>
          <div className="text-xs font-medium text-ink-900 flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
            Verify Order Now <ArrowRight className="w-3.5 h-3.5 text-verdict-green" />
          </div>
        </Link>
      </div>
    </div>
  );
}

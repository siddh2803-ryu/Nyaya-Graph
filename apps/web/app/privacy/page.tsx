import React from "react";
import Link from "next/link";
import { ShieldCheck, ArrowLeft, Lock, FileCheck, Database, EyeOff, Server, AlertCircle } from "lucide-react";

export const metadata = {
  title: "Privacy Policy | NyayaGraph Judicial Verification Platform",
  description:
    "Comprehensive privacy policy detailing cryptographic document processing, zero-retention forensic verification, and DPDP Act 2023 compliance for NyayaGraph.",
};

export default function PrivacyPolicyPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-8 md:py-12">
      {/* Breadcrumb / Back Link */}
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs text-text-600 hover:text-ink-900 mb-6 font-medium"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Platform Overview
      </Link>

      {/* Header */}
      <div className="border-b border-border-200 pb-6 mb-8">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded bg-verdict-green/10 text-verdict-green text-xs font-semibold mb-3 border border-verdict-green/20 font-mono">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>DATA INTEGRITY AND PRIVACY CHARTER</span>
        </div>
        <h1 className="text-3xl md:text-4xl font-serif font-bold text-ink-900 tracking-tight">
          Privacy Policy
        </h1>
        <p className="text-sm text-text-600 mt-2">
          Effective Date: October 20, 2026 · Governing System: NyayaGraph Judicial Platform
        </p>
      </div>

      {/* Policy Summary Callout */}
      <div className="p-5 rounded-card bg-surface-0 border border-border-200 mb-8 shadow-xs">
        <h2 className="text-sm font-semibold text-ink-900 mb-2 flex items-center gap-2">
          <Lock className="w-4 h-4 text-brass-600" />
          Core Architectural Privacy Guarantee
        </h2>
        <p className="text-xs text-text-600 leading-relaxed font-sans">
          NyayaGraph is engineered on a zero-retention principle for public document verification.
          When you upload an Indian court order PDF to the Forensic Verifier, the document byte stream
          is evaluated strictly in volatile server RAM to inspect the XMP metadata manifest, calculate
          RFC 6962 clause hashes, and verify the bench Ed25519 signature. The document file is immediately
          discarded upon completing the response and is never stored on disk, written to long-term databases,
          or shared with third-party service providers.
        </p>
      </div>

      {/* Policy Sections */}
      <div className="space-y-10 text-text-900 font-sans text-sm leading-relaxed">
        {/* Section 1 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              01
            </span>
            Scope and Institutional Jurisdiction
          </h2>
          <p className="text-text-600">
            This Privacy Policy governs data processing activities conducted through the NyayaGraph
            platform, including the Court Issuance Surface, Lawyer Intelligence Vault, and Forensic
            Document Verifier. The platform operates in alignment with the e-Courts National Policy,
            the Information Technology Act, 2000, and the Digital Personal Data Protection Act, 2023
            (DPDP Act 2023) of India.
          </p>
          <p className="text-text-600">
            NyayaGraph functions as a cryptographic trust layer for judicial orders. It establishes
            non-repudiation, clause-level integrity, and temporal case standing without indexing or
            commercializing confidential litigation records.
          </p>
        </section>

        {/* Section 2 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              02
            </span>
            Forensic Verifier: In-Memory Processing Protocol
          </h2>
          <p className="text-text-600">
            When an advocate, litigant, compliance officer, or member of the public submits a court order
            for forensic analysis via the public verifier:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Volatile Memory Extraction:</strong> The uploaded PDF is ingested as an ephemeral
              byte array into volatile system memory. The engine extracts the embedded signed QR code or
              XMP manifest stream.
            </li>
            <li>
              <strong>Cryptographic Validation:</strong> The Merkle leaf hashes, canonicalized clauses
              (under schema c14n-v1), and bench Ed25519 digital signatures are computed deterministically.
            </li>
            <li>
              <strong>Zero Disk Persistence:</strong> The raw PDF bytes, unredacted paragraphs, and
              temporary file representations are purged from active memory upon response dispatch. No copy
              of the document is saved to local storage, S3/blob buckets, or cached logs.
            </li>
            <li>
              <strong>Diagnostic Ephemeral Logs:</strong> Audit logs retain only non-identifying operational
              telemetry: execution latency in milliseconds, deterministic verdict code (GREEN, AMBER, RED),
              and verification timestamp.
            </li>
          </ul>
        </section>

        {/* Section 3 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              03
            </span>
            Case-State DAG: Append-Only Public Registry Data
          </h2>
          <p className="text-text-600">
            To prevent fraud involving vacated, modified, or stayed court orders (such as presenting a
            vacated interim stay to stall lawful administrative actions), NyayaGraph maintains an
            append-only Directed Acyclic Graph (DAG) for registered matters.
          </p>
          <p className="text-text-600">
            Data committed to the public Case-State DAG is restricted to public record elements:
          </p>
          <div className="bg-surface-0 rounded-card p-4 border border-border-200 font-mono text-xs text-text-700 space-y-1">
            <div>• Case CNR (Case Number Record formatted according to e-Courts standards)</div>
            <div>• Order Identifier (e.g., ORD-2026-1020-01)</div>
            <div>• Bench Identifier (e.g., DLHC-DB-04)</div>
            <div>• RFC 6962 Merkle Root Digest (32-byte SHA-256 hash)</div>
            <div>• Parent Node Hash and State Effect Designation (e.g., INTERIM_STAY_GRANTED, STAY_VACATED)</div>
            <div>• Issuance Timestamp (UTC ISO 8601)</div>
          </div>
          <p className="text-text-600">
            The append-only DAG registers cryptographically enforce immutability: once a node is issued,
            it cannot be modified or deleted in place. Supersessions are represented strictly as descendant
            nodes linking to the prior node hash.
          </p>
        </section>

        {/* Section 4 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              04
            </span>
            Merkle Selective Disclosure and Redaction Privacy
          </h2>
          <p className="text-text-600">
            Under Section 4 of the NyayaGraph architecture, counsel and authorized court officers can
            generate selectively redacted document exports. This capability protects sensitive factual
            narratives, witness identities, minors, or proprietary commercial secrets:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Independent Clause Salting:</strong> Each clause is hashed with a distinct,
              cryptographically secure 16-byte random salt. This prevents dictionary attacks and
              rainbow-table reconstructions of redacted text.
            </li>
            <li>
              <strong>Operative Verifiability:</strong> In a redacted export, sensitive clauses are replaced
              with their pre-computed leaf hash and salt. The operative directive remains unredacted and
              continues to verify mathematically against the bench Merkle root and Ed25519 signature.
            </li>
            <li>
              <strong>Non-Transmission of Hidden Content:</strong> Redacted text remains exclusively on
              counsel's local machine; only the cryptographic proof hashes are transmitted for verification.
            </li>
          </ul>
        </section>

        {/* Section 5 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              05
            </span>
            Digital Personal Data Protection Act, 2023 (DPDP Act) Compliance
          </h2>
          <p className="text-text-600">
            NyayaGraph adheres strictly to the data minimization and purpose limitation requirements
            codified under the DPDP Act 2023:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Data Fiduciary Obligations:</strong> The platform processes judicial records solely
              for verifying non-repudiation and legal enforceability.
            </li>
            <li>
              <strong>Exemption for Lawful Judicial Functions:</strong> In accordance with statutory provisions
              governing courts and judicial record maintenance, public order details are processed to uphold
              the administration of justice.
            </li>
            <li>
              <strong>No Automated Profiling:</strong> NyayaGraph does not perform behavioral profiling,
              tracking across third-party websites, or sale of user verification patterns to commercial aggregators.
            </li>
            <li>
              <strong>Data Localization:</strong> All cryptographic nodes, verification endpoints, and
              database instances are hosted within secure computational centers in India.
            </li>
          </ul>
        </section>

        {/* Section 6 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              06
            </span>
            Bench Key Custody and Cryptographic Governance
          </h2>
          <p className="text-text-600">
            Ed25519 private keys used to sign judicial orders are strictly controlled by designated
            High Court benches. Keys are generated with strict filesystem permissions (`0600`), isolated
            from git version control, and managed according to institutional cryptographic security standards.
          </p>
          <p className="text-text-600">
            Public verification keys are openly published via the public key registry, enabling any third
            party to independently verify signatures without requiring a proprietary account or active internet
            session (offline verification mode).
          </p>
        </section>

        {/* Section 7 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              07
            </span>
            Rights of Litigants, Advocates, and Inquiries
          </h2>
          <p className="text-text-600">
            Litigants and advocates wishing to query the cryptographic status of any case record or report
            a revoked bench key may contact the Registry Governance Officer:
          </p>
          <div className="bg-surface-0 rounded-card p-4 border border-border-200 text-xs space-y-1.5">
            <div><strong>Institutional Office:</strong> High Court of Delhi Digital Records Division</div>
            <div><strong>Designation:</strong> Judicial Cryptographic Registry Administrator</div>
            <div><strong>Communications:</strong> registry-support@delhihighcourt.nic.in</div>
            <div><strong>Physical Address:</strong> High Court of Delhi, Shershah Road, New Delhi 110503</div>
          </div>
        </section>
      </div>

      {/* Footer Navigation */}
      <div className="mt-12 pt-6 border-t border-border-200 flex items-center justify-between text-xs">
        <Link
          href="/"
          className="text-brass-600 hover:text-ink-900 font-semibold transition-colors"
        >
          Return to Platform Homepage
        </Link>
        <Link
          href="/terms"
          className="text-text-600 hover:text-ink-900 transition-colors"
        >
          Read Terms and Conditions
        </Link>
      </div>
    </div>
  );
}

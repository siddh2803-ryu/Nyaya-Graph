import React from "react";
import Link from "next/link";
import { Scale, ArrowLeft, ShieldCheck, FileCheck2, AlertTriangle, BookOpen, KeyRound } from "lucide-react";

export const metadata = {
  title: "Terms and Conditions | NyayaGraph Judicial Verification Platform",
  description:
    "Terms of service and legal conditions governing cryptographic verification, bench signing, and temporal enforcement under the NyayaGraph platform.",
};

export default function TermsAndConditionsPage() {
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
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded bg-brass-600/10 text-brass-600 text-xs font-semibold mb-3 border border-brass-600/20 font-mono">
          <Scale className="w-3.5 h-3.5" />
          <span>LEGAL TERMS OF SERVICE</span>
        </div>
        <h1 className="text-3xl md:text-4xl font-serif font-bold text-ink-900 tracking-tight">
          Terms and Conditions
        </h1>
        <p className="text-sm text-text-600 mt-2">
          Effective Date: October 20, 2026 · Platform: NyayaGraph Judicial Infrastructure
        </p>
      </div>

      {/* Notice Banner */}
      <div className="p-5 rounded-card bg-surface-0 border border-border-200 mb-8 shadow-xs">
        <h2 className="text-sm font-semibold text-ink-900 mb-2 flex items-center gap-2">
          <FileCheck2 className="w-4 h-4 text-brass-600" />
          Evidentiary Notice and Digital Admissibility
        </h2>
        <p className="text-xs text-text-600 leading-relaxed font-sans">
          NyayaGraph verification certificates provide mathematical, cryptographic verification of
          document authenticity and temporal status. They are engineered to support electronic evidence
          admissibility under Section 63 of the Bharatiya Sakshya Adhiniyam, 2023 (formerly Section 65B of the
          Indian Evidence Act, 1872). A cryptographic pass certificate attests to non-tampering and active
          standing against the judicial Directed Acyclic Graph, but does not displace the inherent supervisory
          powers of the court.
        </p>
      </div>

      {/* Terms Sections */}
      <div className="space-y-10 text-text-900 font-sans text-sm leading-relaxed">
        {/* Section 1 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              01
            </span>
            Acceptance of Platform Terms
          </h2>
          <p className="text-text-600">
            By accessing or utilizing the NyayaGraph platform (including the Public Forensic Verifier,
            Court Issuance Portal, Lawyer Intelligence Vault, or associated REST/JSON endpoints), you
            agree to be legally bound by these Terms and Conditions. If you do not accept these terms in
            their entirety, you are not authorized to use the platform.
          </p>
          <p className="text-text-600">
            These terms apply equally to judicial bench officers, court registrars, advocates, litigants,
            and members of the public accessing verification endpoints.
          </p>
        </section>

        {/* Section 2 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              02
            </span>
            Cryptographic Integrity and Three-Tier Verification
          </h2>
          <p className="text-text-600">
            Verification outputs provided by NyayaGraph execute a deterministic three-tier security pipeline:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Layer 1 (Digital Signature Validation):</strong> Evaluates whether the canonicalized
              document payload c14n-v1 is signed by a valid, unrevoked Ed25519 bench key listed in the official
              public key directory.
            </li>
            <li>
              <strong>Layer 2 (Clause-Level Merkle Tree Hash):</strong> Verifies each clause independently
              against the signed RFC 6962 Merkle root. Any textual modification (including altered dates, amounts,
              or party names) results in a deterministic RED verdict and word-level diff highlight.
            </li>
            <li>
              <strong>Layer 3 (Case-State DAG Standing):</strong> Traverses the append-only Case-State Directed
              Acyclic Graph to establish whether an order remains in force, has been modified by an ad-interim
              hearing, or has been vacated or rendered functus officio by case disposal.
            </li>
          </ul>
        </section>

        {/* Section 3 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              03
            </span>
            Court Issuance Portal and Key Custody Rules
          </h2>
          <p className="text-text-600">
            Access to the Court Issuance Surface is strictly reserved for authorized judicial bench officers
            and court registry administrators:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Key Custody:</strong> Bench Ed25519 private keys must be maintained in secured,
              hardware-enforced environments or protected air-gapped systems. Unauthorized extraction or
              duplication of private signing keys is an offense under Section 66C and 66D of the Information
              Technology Act, 2000.
            </li>
            <li>
              <strong>Clause Structuring Conformance:</strong> Orders must comply with canonical structural rules:
              exactly one HEADER_META clause and at least one OPERATIVE_DIRECTIVE clause.
            </li>
            <li>
              <strong>Append-Only Integrity:</strong> Once signed and committed to the DAG, judicial nodes
              cannot be retroactively altered or deleted. Corrective directives must be issued as child nodes
              with explicit state effect tags (e.g., STAY_MODIFIED or STAY_VACATED).
            </li>
          </ul>
        </section>

        {/* Section 4 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              04
            </span>
            Public Forensic Verifier Usage and Limitations
          </h2>
          <p className="text-text-600">
            The Public Forensic Verifier is made available to lawyers, government authorities, banks, and
            citizens to verify judicial documents without fees or mandatory account creation:
          </p>
          <ul className="list-disc pl-6 space-y-2 text-text-600 text-xs">
            <li>
              <strong>Acceptable Formats:</strong> The verifier accepts standard PDF files up to 10 MB containing
              an embedded XMP cryptographic manifest or signed QR code.
            </li>
            <li>
              <strong>Rate Limiting:</strong> Automated batch queries or high-frequency polling exceeding
              reasonable verification patterns are subject to automatic IP-level throttling to ensure platform
              availability.
            </li>
            <li>
              <strong>No Liability for Altered External Files:</strong> NyayaGraph accurately detects whether a file
              is authentic or tampered. The platform is not responsible for fraudulent submissions attempted by
              unauthorized external actors.
            </li>
          </ul>
        </section>

        {/* Section 5 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              05
            </span>
            Merkle Selective Disclosure Protocol
          </h2>
          <p className="text-text-600">
            When advocates or litigants generate redacted copies of court orders:
          </p>
          <p className="text-text-600 text-xs">
            The selective disclosure mechanism allows counsel to mask non-operative clauses (such as sensitive
            facts, trade secrets, or protected witness testimonies) while retaining the cryptographic proof
            of the operative directive against the bench public key. Any user presenting a redacted order must
            preserve the original pre-computed salts and leaf hashes. Modifying even one unredacted character in an
            operative clause invalidates the entire Merkle root and yields a RED verdict.
          </p>
        </section>

        {/* Section 6 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              06
            </span>
            Statutory Transition and Obligation Extraction Engine
          </h2>
          <p className="text-text-600">
            The statutory translation feature provides deterministic, regex-grounded cross-referencing between
            provisions of the Indian Penal Code, 1860 (IPC) / Code of Criminal Procedure, 1973 (CrPC) and the
            Bharatiya Nyaya Sanhita, 2023 (BNS) / Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS).
          </p>
          <p className="text-text-600 text-xs">
            This mapping is provided as an analytical aid. Practitioners must independently cross-verify
            specific statutory language, transitional saving clauses (Section 531 of the BNSS, 2023), and
            applicable High Court notifications before filing formal pleadings or executing court decrees.
          </p>
        </section>

        {/* Section 7 */}
        <section className="space-y-3">
          <h2 className="text-xl font-serif font-bold text-ink-900 flex items-center gap-2">
            <span className="font-mono text-xs text-brass-600 font-bold bg-surface-50 px-2 py-0.5 rounded border border-border-200">
              07
            </span>
            Governing Law and Dispute Resolution
          </h2>
          <p className="text-text-600">
            These Terms and Conditions are governed by and construed in accordance with the laws of India.
            Any legal dispute or claim arising out of the operation or use of this platform shall be subject
            to the exclusive jurisdiction of the Courts at New Delhi, India.
          </p>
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
          href="/privacy"
          className="text-text-600 hover:text-ink-900 transition-colors"
        >
          Read Privacy Policy
        </Link>
      </div>
    </div>
  );
}

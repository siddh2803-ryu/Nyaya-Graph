import React from "react";
import Link from "next/link";
import { Scale, ShieldCheck, GitBranch, FileSearch, Lock } from "lucide-react";

export function Footer() {
  return (
    <footer className="bg-ink-900 border-t border-ink-700 text-surface-0 mt-20">
      <div className="max-w-7xl mx-auto px-4 md:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-12">
          {/* Col 1: Platform Brand and Mission */}
          <div className="space-y-4">
            <Link href="/" className="inline-flex items-center gap-2">
              <div className="w-8 h-8 rounded bg-brass-600 flex items-center justify-center font-bold text-white shadow-sm">
                <Scale className="w-5 h-5 text-surface-0" />
              </div>
              <span className="font-semibold text-lg tracking-tight text-surface-0">
                NyayaGraph
              </span>
            </Link>
            <p className="text-xs text-border-200/80 leading-relaxed font-sans">
              Anti-fraud judicial document verification platform helping citizens, advocates, and
              institutions detect forged court orders, tampered clauses, and superseded directives
              across append-only judicial directed acyclic graphs.
            </p>
            <div className="flex items-center gap-2 pt-1 text-[11px] text-border-200/60 font-mono">
              <Lock className="w-3.5 h-3.5 text-brass-600" />
              <span>Ed25519 Bench Signing · RFC 6962 Proofs</span>
            </div>
          </div>

          {/* Col 2: Judicial Portals */}
          <div>
            <h4 className="text-xs font-semibold text-brass-600 uppercase tracking-wider mb-4 font-mono">
              Judicial Surfaces
            </h4>
            <ul className="space-y-2.5 text-xs text-border-200">
              <li>
                <Link
                  href="/verify"
                  className="hover:text-surface-0 transition-colors inline-flex items-center gap-1.5"
                >
                  <FileSearch className="w-3.5 h-3.5 text-brass-600" />
                  Forensic Order Verifier
                </Link>
              </li>
              <li>
                <Link
                  href="/court"
                  className="hover:text-surface-0 transition-colors inline-flex items-center gap-1.5"
                >
                  <Scale className="w-3.5 h-3.5 text-brass-600" />
                  Court Issuance Portal
                </Link>
              </li>
              <li>
                <Link
                  href="/vault"
                  className="hover:text-surface-0 transition-colors inline-flex items-center gap-1.5"
                >
                  <GitBranch className="w-3.5 h-3.5 text-brass-600" />
                  Lawyer Intelligence Vault
                </Link>
              </li>
              <li>
                <span className="text-border-200/50 cursor-default">
                  Registry Key Custody Service
                </span>
              </li>
            </ul>
          </div>

          {/* Col 3: Cryptographic Specifications */}
          <div>
            <h4 className="text-xs font-semibold text-brass-600 uppercase tracking-wider mb-4 font-mono">
              Cryptographic Standards
            </h4>
            <ul className="space-y-2 text-xs text-border-200/80 font-mono">
              <li className="flex items-center justify-between">
                <span>Clause Hashing:</span>
                <span className="text-surface-0 font-semibold">RFC 6962 SHA-256</span>
              </li>
              <li className="flex items-center justify-between">
                <span>Bench Signature:</span>
                <span className="text-surface-0 font-semibold">Ed25519 (RFC 8032)</span>
              </li>
              <li className="flex items-center justify-between">
                <span>Normalization:</span>
                <span className="text-surface-0 font-semibold">c14n-v1 (UTF-8 NFC)</span>
              </li>
              <li className="flex items-center justify-between">
                <span>Temporal Logic:</span>
                <span className="text-surface-0 font-semibold">Append-Only DAG</span>
              </li>
              <li className="flex items-center justify-between">
                <span>Statute Grounding:</span>
                <span className="text-surface-0 font-semibold">IPC/CrPC to BNS/BNSS</span>
              </li>
            </ul>
          </div>

          {/* Col 4: Legal & Compliance */}
          <div>
            <h4 className="text-xs font-semibold text-brass-600 uppercase tracking-wider mb-4 font-mono">
              Legal and Compliance
            </h4>
            <ul className="space-y-2.5 text-xs text-border-200">
              <li>
                <Link
                  href="/privacy"
                  className="hover:text-surface-0 transition-colors inline-flex items-center gap-1.5"
                >
                  <ShieldCheck className="w-3.5 h-3.5 text-verdict-green" />
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link
                  href="/terms"
                  className="hover:text-surface-0 transition-colors inline-flex items-center gap-1.5"
                >
                  <ShieldCheck className="w-3.5 h-3.5 text-verdict-green" />
                  Terms and Conditions
                </Link>
              </li>
              <li>
                <span className="text-border-200/70 text-[11px] block mt-1">
                  DPDP Act 2023 Compliant: Uploaded forensic PDFs are evaluated in volatile RAM and never retained.
                </span>
              </li>
              <li>
                <span className="text-border-200/70 text-[11px] block">
                  Bharatiya Sakshya Adhiniyam, 2023 (BSA): Cryptographic hash proofs support digital admissibility.
                </span>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="pt-8 border-t border-ink-700/80 flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-border-200/70">
          <div className="flex flex-wrap items-center gap-4">
            <span>
              &copy; {new Date().getFullYear()} NyayaGraph · Built by{" "}
              <a
                href="https://github.com/siddh2803-ryu/Nyaya-Graph"
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-surface-0 transition-colors"
              >
                siddh2803-ryu
              </a>
            </span>
            <span className="text-border-200/40">|</span>
            <span>Anti-Fraud Document Verification Framework</span>
          </div>

          <div className="flex items-center gap-4 font-mono text-[11px]">
            <Link href="/privacy" className="hover:text-surface-0 transition-colors">
              Privacy Policy
            </Link>
            <span className="text-border-200/40">·</span>
            <Link href="/terms" className="hover:text-surface-0 transition-colors">
              Terms and Conditions
            </Link>
            <span className="text-border-200/40">·</span>
            <span className="text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
              Verification Engine Active
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}

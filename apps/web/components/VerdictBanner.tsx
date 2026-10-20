"use client";

import React from "react";
import { CheckCircle2, AlertTriangle, XCircle, ArrowRight } from "lucide-react";
import Link from "next/link";

interface VerdictBannerProps {
  verdict: "GREEN" | "AMBER" | "RED";
  reasonCodes: string[];
  statusReason?: string;
  affectingOrderId?: string | null;
}

export function VerdictBanner({
  verdict,
  reasonCodes,
  statusReason,
  affectingOrderId,
}: VerdictBannerProps) {
  const isGreen = verdict === "GREEN";
  const isAmber = verdict === "AMBER";
  const isRed = verdict === "RED";

  let title = "Genuine & Currently Enforceable";
  let description =
    statusReason || "This order is cryptographically authentic, untampered, and currently in full force.";
  let badgeColor = "bg-emerald-100 text-emerald-800 border-emerald-300";
  let containerBg = "bg-emerald-50/80 border-emerald-500 text-emerald-950";
  let Icon = CheckCircle2;
  let iconColor = "text-emerald-600";

  if (isAmber) {
    if (reasonCodes.includes("MODIFIED")) {
      title = "Order Modified by Subsequent Hearing";
      description =
        statusReason || "This order is cryptographically valid, but its operative terms were modified by a later order.";
    } else {
      title = "Status Offline / Unknown";
      description =
        statusReason || "Cryptographic integrity verified, but live DAG registry was unreachable.";
    }
    badgeColor = "bg-amber-100 text-amber-900 border-amber-300";
    containerBg = "bg-amber-50/90 border-amber-500 text-amber-950";
    Icon = AlertTriangle;
    iconColor = "text-amber-600";
  } else if (isRed) {
    if (reasonCodes.includes("TAMPERED")) {
      title = "Document Tampered / Corrupted";
      description =
        statusReason || "Cryptographic failure: document text or salts do not match the bench's signed Merkle root.";
    } else if (reasonCodes.includes("SUPERSEDED")) {
      title = "Order Vacated / No Longer Enforceable";
      description =
        statusReason || "This order was genuine when issued, but has since been vacated or the case disposed.";
    } else if (reasonCodes.includes("SIGNATURE_INVALID")) {
      title = "Invalid Cryptographic Signature";
      description =
        statusReason || "The digital signature does not match the bench key or authorized registry.";
    } else if (reasonCodes.includes("KEY_REVOKED")) {
      title = "Bench Signing Key Revoked";
      description =
        statusReason || "The key used to sign this order was revoked prior to the order issuance date.";
    } else {
      title = "Unrecognized Document";
      description =
        statusReason || "No valid NyayaGraph cryptographic manifest or signed QR code detected.";
    }
    badgeColor = "bg-red-100 text-red-900 border-red-300";
    containerBg = "bg-red-50/90 border-red-500 text-red-950";
    Icon = XCircle;
    iconColor = "text-red-600";
  }

  return (
    <div
      className={`w-full rounded-card border-2 p-6 md:p-8 shadow-sm transition-all ${containerBg}`}
      role="alert"
      aria-live="polite"
    >
      <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className="mt-1 flex-shrink-0">
            <Icon className={`w-8 h-8 md:w-10 md:h-10 ${iconColor}`} />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-1.5">
              <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border uppercase tracking-wider ${badgeColor}`}>
                VERDICT: {verdict}
              </span>
              {reasonCodes.map((code) => (
                <span
                  key={code}
                  className="text-xs font-mono font-medium px-2 py-0.5 rounded bg-surface-0/60 border border-current/20"
                >
                  {code}
                </span>
              ))}
            </div>
            <h2 className="text-2xl md:text-3xl font-serif font-bold tracking-tight text-ink-900">
              {title}
            </h2>
            <p className="text-sm md:text-base text-text-700 mt-2 max-w-2xl leading-relaxed">
              {description}
            </p>

            {affectingOrderId && (
              <div className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-md bg-surface-0/80 border border-current/20 text-xs font-medium">
                <span>Affecting Order:</span>
                <code className="font-mono font-bold">{affectingOrderId}</code>
                <Link
                  href={`/court/orders/${affectingOrderId}`}
                  className="inline-flex items-center gap-1 text-ink-900 font-semibold underline hover:text-brass-600"
                >
                  View Order <ArrowRight className="w-3 h-3" />
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Big Verdict Status Pill */}
        <div className="flex-shrink-0 self-start md:self-center">
          <div className={`px-4 py-2 rounded-xl font-serif font-bold text-lg text-center shadow-xs border ${
            isGreen
              ? "bg-emerald-600 text-white border-emerald-700"
              : isAmber
              ? "bg-amber-600 text-white border-amber-700"
              : "bg-red-600 text-white border-red-700"
          }`}>
            {verdict}
          </div>
        </div>
      </div>
    </div>
  );
}

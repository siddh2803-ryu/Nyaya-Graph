"use client";

import React, { useState } from "react";
import { ShieldCheck, Copy, Check, EyeOff, AlertCircle } from "lucide-react";
import { useToast } from "./Toast";

export interface MerkleNodeData {
  hash: string;
  type: "root" | "internal" | "leaf";
  leaf_index?: number;
  clause_type?: string;
  is_redacted?: boolean;
  is_tampered?: boolean;
  left?: MerkleNodeData;
  right?: MerkleNodeData;
}

interface MerkleInspectorProps {
  merkleTree?: MerkleNodeData;
  rootHex: string;
  clauses?: Array<{
    index: number;
    type: string;
    display_text?: string;
    leaf_hash: string;
    redacted?: boolean;
  }>;
}

export function MerkleInspector({
  merkleTree,
  rootHex,
  clauses = [],
}: MerkleInspectorProps) {
  const { toast } = useToast();
  const [copiedHash, setCopiedHash] = useState<string | null>(null);

  const copyToClipboard = (hash: string) => {
    navigator.clipboard.writeText(hash);
    setCopiedHash(hash);
    toast({
      type: "success",
      title: "Hash Copied",
      message: `${hash.slice(0, 16)}... copied to clipboard`,
    });
    setTimeout(() => setCopiedHash(null), 2000);
  };

  return (
    <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm p-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6 pb-4 border-b border-border-200">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-verdict-green" />
          <h3 className="font-semibold text-sm text-ink-900">
            Clause-Level Merkle Tree (VIS-01)
          </h3>
        </div>

        {/* Signed Root Chip */}
        <div className="flex items-center gap-2 bg-surface-50 px-3 py-1.5 rounded-input border border-border-200 text-xs">
          <span className="text-text-600 font-medium">Signed Root:</span>
          <span className="font-mono font-bold text-ink-900 truncate max-w-[140px] md:max-w-[200px]">
            {rootHex}
          </span>
          <button
            onClick={() => copyToClipboard(rootHex)}
            className="text-text-600 hover:text-ink-900 p-0.5 rounded focus:outline-none"
            aria-label="Copy signed root hash"
          >
            {copiedHash === rootHex ? <Check className="w-3.5 h-3.5 text-verdict-green" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Visual Leaves Hierarchy */}
      <div className="space-y-3">
        <div className="text-xs font-semibold text-text-600 uppercase tracking-wider mb-2">
          Leaves (Clause Digests)
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {clauses.map((c) => {
            const isRedacted = Boolean(c.redacted);
            return (
              <div
                key={c.index}
                className={`p-3 rounded-card border transition-all ${
                  isRedacted
                    ? "bg-surface-50 border-redacted-grey/40 text-redacted-grey"
                    : "bg-surface-0 border-verdict-green/40 hover:border-verdict-green shadow-xs"
                }`}
              >
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-ink-900 bg-surface-50 px-1.5 py-0.5 rounded border border-border-200">
                      C{c.index + 1}
                    </span>
                    <span className="text-[11px] font-mono font-semibold text-text-600">
                      {c.type}
                    </span>
                  </div>

                  {isRedacted ? (
                    <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-redacted-grey/10 text-redacted-grey">
                      <EyeOff className="w-3 h-3" /> REDACTED
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-verdict-green/10 text-verdict-green font-semibold">
                      <Check className="w-3 h-3" /> INTACT
                    </span>
                  )}
                </div>

                {/* Clause display text preview */}
                <div className="text-xs font-serif line-clamp-2 text-text-900 mb-2">
                  {isRedacted ? "[REDACTED BY COUNSEL - VERIFIED BY LEAF HASH]" : c.display_text}
                </div>

                {/* Leaf Hash Chip */}
                <div className="flex items-center justify-between pt-1.5 border-t border-border-200/50 text-[11px] font-mono">
                  <span className="text-text-600 truncate max-w-[200px]" title={c.leaf_hash}>
                    0x{c.leaf_hash.slice(0, 16)}...
                  </span>
                  <button
                    onClick={() => copyToClipboard(c.leaf_hash)}
                    className="text-text-600 hover:text-ink-900"
                    aria-label={`Copy leaf hash for C${c.index + 1}`}
                  >
                    {copiedHash === c.leaf_hash ? <Check className="w-3 h-3 text-verdict-green" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

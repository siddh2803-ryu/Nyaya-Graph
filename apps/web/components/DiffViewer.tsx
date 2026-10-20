"use client";

import React, { useState } from "react";
import { ArrowLeftRight, Columns, AlignJustify } from "lucide-react";

interface DiffToken {
  type: "equal" | "removed" | "added";
  text: string;
}

interface DiffViewerProps {
  clauseIndex: number;
  clauseType: string;
  expectedText: string;
  foundText: string;
  tokens?: DiffToken[];
}

export function DiffViewer({
  clauseIndex,
  clauseType,
  expectedText,
  foundText,
  tokens = [],
}: DiffViewerProps) {
  const [mode, setMode] = useState<"inline" | "split">("inline");

  return (
    <div className="rounded-card border border-red-200 bg-surface-0 shadow-sm overflow-hidden my-4">
      {/* Diff Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-red-50 border-b border-red-200 text-xs">
        <div className="flex items-center gap-2">
          <span className="font-mono font-bold px-2 py-0.5 rounded bg-red-200 text-red-900">
            [C{clauseIndex + 1} · {clauseType}]
          </span>
          <span className="font-semibold text-red-950">
            Tamper Localisation (VER-04 / VIS-02)
          </span>
        </div>
        <div className="flex items-center gap-1 bg-surface-0 rounded-md border border-border-200 p-0.5">
          <button
            type="button"
            onClick={() => setMode("inline")}
            className={`px-2 py-1 rounded text-xs flex items-center gap-1 font-medium transition-colors ${
              mode === "inline"
                ? "bg-ink-900 text-white"
                : "text-text-600 hover:text-ink-900"
            }`}
          >
            <AlignJustify className="w-3 h-3" />
            Inline
          </button>
          <button
            type="button"
            onClick={() => setMode("split")}
            className={`px-2 py-1 rounded text-xs flex items-center gap-1 font-medium transition-colors ${
              mode === "split"
                ? "bg-ink-900 text-white"
                : "text-text-600 hover:text-ink-900"
            }`}
          >
            <Columns className="w-3 h-3" />
            Side-by-Side
          </button>
        </div>
      </div>

      {/* Diff Body */}
      <div className="p-4 text-sm font-sans leading-relaxed">
        {mode === "inline" ? (
          <div className="p-3 rounded bg-surface-50 border border-border-200">
            {tokens.length > 0 ? (
              tokens.map((token, i) => {
                if (token.type === "removed") {
                  return (
                    <span
                      key={i}
                      className="bg-red-100 text-red-800 line-through px-1 py-0.5 rounded font-mono font-semibold mx-0.5"
                    >
                      {token.text}
                    </span>
                  );
                } else if (token.type === "added") {
                  return (
                    <span
                      key={i}
                      className="bg-emerald-100 text-emerald-900 underline decoration-2 px-1 py-0.5 rounded font-mono font-semibold mx-0.5"
                    >
                      {token.text}
                    </span>
                  );
                }
                return <span key={i}>{token.text} </span>;
              })
            ) : (
              <div>
                <div className="text-red-700 line-through mb-2 font-mono">
                  {expectedText}
                </div>
                <div className="text-emerald-800 font-mono font-bold">
                  {foundText}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-3 rounded bg-red-50/60 border border-red-200">
              <div className="text-xs font-semibold uppercase tracking-wider text-red-800 mb-1 flex items-center justify-between">
                <span>Expected Canonical Text</span>
                <span className="font-mono text-[10px]">Authoritative (Signed)</span>
              </div>
              <p className="text-xs font-mono text-ink-900 whitespace-pre-wrap">
                {expectedText}
              </p>
            </div>
            <div className="p-3 rounded bg-amber-50/60 border border-amber-200">
              <div className="text-xs font-semibold uppercase tracking-wider text-amber-800 mb-1 flex items-center justify-between">
                <span>Found Document Text</span>
                <span className="font-mono text-[10px] text-red-700 font-bold">TAMPERED</span>
              </div>
              <p className="text-xs font-mono text-ink-900 whitespace-pre-wrap">
                {foundText}
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

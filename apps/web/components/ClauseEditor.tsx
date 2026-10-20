"use client";

import React, { useState } from "react";
import { Plus, Trash2, Upload, AlertCircle } from "lucide-react";
import { useToast } from "./Toast";

export type ClauseType =
  | "HEADER_META"
  | "FACTS"
  | "SUBMISSIONS"
  | "FINDINGS"
  | "OPERATIVE_DIRECTIVE"
  | "OTHER";

export interface ClauseItem {
  id: string;
  type: ClauseType;
  text: string;
}

interface ClauseEditorProps {
  clauses: ClauseItem[];
  onChange: (clauses: ClauseItem[]) => void;
}

const CLAUSE_TYPES: { value: ClauseType; label: string; desc: string }[] = [
  { value: "HEADER_META", label: "HEADER_META", desc: "Court, bench, case number, date (Required exactly 1)" },
  { value: "FACTS", label: "FACTS", desc: "Case background and factual narrative" },
  { value: "SUBMISSIONS", label: "SUBMISSIONS", desc: "Counsel arguments and legal citations" },
  { value: "FINDINGS", label: "FINDINGS", desc: "Court observations and judicial reasoning" },
  { value: "OPERATIVE_DIRECTIVE", label: "OPERATIVE_DIRECTIVE", desc: "Binding relief, stays, bail, directives (At least 1 required)" },
  { value: "OTHER", label: "OTHER", desc: "Compliance dates, next hearing scheduling" },
];

export function ClauseEditor({ clauses, onChange }: ClauseEditorProps) {
  const { toast } = useToast();
  const [uploading, setUploading] = useState(false);

  const addClause = () => {
    if (clauses.length >= 50) {
      toast({ type: "warning", title: "Clause Limit", message: "Maximum 50 clauses permitted per order." });
      return;
    }
    const newClause: ClauseItem = {
      id: Math.random().toString(36).substring(2, 9),
      type: "OTHER",
      text: "",
    };
    onChange([...clauses, newClause]);
  };

  const updateClause = (id: string, updates: Partial<ClauseItem>) => {
    onChange(clauses.map((c) => (c.id === id ? { ...c, ...updates } : c)));
  };

  const removeClause = (id: string) => {
    if (clauses.length <= 2) {
      toast({ type: "warning", title: "Minimum Clauses", message: "Orders require a minimum of 2 clauses." });
      return;
    }
    onChange(clauses.filter((c) => c.id !== id));
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    try {
      const res = await fetch("/api/orders/prefill", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.message || "Failed to split document");
      }

      const data = await res.json();
      const importedClauses: ClauseItem[] = data.clauses.map((c: any) => ({
        id: Math.random().toString(36).substring(2, 9),
        type: c.type,
        text: c.text,
      }));

      onChange(importedClauses);
      toast({
        type: "success",
        title: "Clauses Pre-Filled (ISS-02)",
        message: `Parsed ${importedClauses.length} clauses from ${file.name}. Review boundaries before signing.`,
      });
    } catch (err: any) {
      toast({
        type: "error",
        title: "Pre-Fill Failed",
        message: err.message || "Could not parse document",
      });
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const headerCount = clauses.filter((c) => c.type === "HEADER_META").length;
  const operativeCount = clauses.filter((c) => c.type === "OPERATIVE_DIRECTIVE").length;

  return (
    <div className="space-y-4">
      {/* Top action bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-surface-50 border border-border-200 rounded-input">
        <div className="flex items-center gap-3 text-xs">
          <span className={`px-2 py-0.5 rounded font-mono ${headerCount === 1 ? "bg-verdict-green/10 text-verdict-green" : "bg-verdict-red/10 text-verdict-red font-semibold"}`}>
            HEADER_META: {headerCount}/1
          </span>
          <span className={`px-2 py-0.5 rounded font-mono ${operativeCount >= 1 ? "bg-verdict-green/10 text-verdict-green" : "bg-verdict-red/10 text-verdict-red font-semibold"}`}>
            OPERATIVE_DIRECTIVE: {operativeCount} (min 1)
          </span>
          <span className="text-text-600 font-mono">
            Total Clauses: {clauses.length}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {/* ISS-02: Pre-fill file upload */}
          <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 bg-surface-0 border border-border-200 hover:border-text-600 rounded-input text-xs font-medium text-ink-900 transition-colors">
            <Upload className="w-3.5 h-3.5 text-brass-600" />
            <span>{uploading ? "Parsing..." : "Upload Draft (ISS-02)"}</span>
            <input
              type="file"
              accept=".pdf,.txt"
              className="hidden"
              onChange={handleFileUpload}
              disabled={uploading}
            />
          </label>

          <button
            type="button"
            onClick={addClause}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-ink-900 hover:bg-ink-700 text-surface-0 rounded-input text-xs font-medium transition-colors"
          >
            <Plus className="w-3.5 h-3.5 text-brass-600" />
            Add Clause
          </button>
        </div>
      </div>

      {/* Warnings if constraints not met */}
      {(headerCount !== 1 || operativeCount < 1) && (
        <div className="flex items-center gap-2 p-3 bg-verdict-amberBg text-verdict-amber rounded-input text-xs border border-verdict-amber/30">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <div>
            Order validation requirement: Exactly one <strong>HEADER_META</strong> and at least one <strong>OPERATIVE_DIRECTIVE</strong> clause must be present before signing.
          </div>
        </div>
      )}

      {/* Clauses list */}
      <div className="space-y-3">
        {clauses.map((clause, idx) => (
          <div
            key={clause.id}
            className="p-4 bg-surface-0 rounded-card border border-border-200 shadow-sm focus-within:border-brass-600 transition-all"
          >
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-bold text-ink-900 bg-surface-50 px-2 py-0.5 rounded border border-border-200">
                  C{idx + 1}
                </span>

                <select
                  value={clause.type}
                  onChange={(e) => updateClause(clause.id, { type: e.target.value as ClauseType })}
                  className="text-xs font-semibold bg-surface-50 border border-border-200 rounded px-2.5 py-1 text-ink-900 focus:outline-none focus:border-brass-600"
                >
                  {CLAUSE_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>

              {clauses.length > 2 && (
                <button
                  type="button"
                  onClick={() => removeClause(clause.id)}
                  className="text-text-600 hover:text-verdict-red p-1 rounded transition-colors"
                  aria-label={`Delete Clause C${idx + 1}`}
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>

            <textarea
              rows={3}
              value={clause.text}
              onChange={(e) => updateClause(clause.id, { text: e.target.value })}
              placeholder={`Enter text for clause C${idx + 1}...`}
              className="w-full text-xs font-serif leading-relaxed text-text-900 border border-border-200/80 rounded-input p-2.5 focus:outline-none focus:border-brass-600 placeholder:text-text-600/50"
            />
          </div>
        ))}
      </div>
    </div>
  );
}

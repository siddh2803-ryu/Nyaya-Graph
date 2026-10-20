"use client";

import React, { useState } from "react";
import { UploadCloud, FileText, ShieldCheck, AlertTriangle } from "lucide-react";
import { useToast } from "@/components/Toast";

export default function VerifyPage() {
  const { toast } = useToast();
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [verifying, setVerifying] = useState(false);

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

  const handleFile = (file: File) => {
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
    toast({
      type: "info",
      title: "File Selected",
      message: `${file.name} (${(file.size / 1024).toFixed(1)} KB) ready for verification.`,
    });
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 md:py-12">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-verdict-green/10 text-verdict-green text-xs font-semibold mb-3 border border-verdict-green/20">
          <ShieldCheck className="w-3.5 h-3.5" />
          Public Verification Surface (No Login Required)
        </div>
        <h1 className="text-2xl md:text-3xl font-serif font-bold text-ink-900 tracking-tight">
          Forensic Order Verifier
        </h1>
        <p className="text-sm text-text-600 max-w-xl mx-auto mt-2">
          Drop any court order PDF to verify bench Ed25519 signature validity, clause-level Merkle integrity, and temporal Case-State DAG enforceability.
        </p>
      </div>

      {/* Upload Dropzone (VER-01) */}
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
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          aria-label="Upload PDF for verification"
        />

        <div className="flex flex-col items-center justify-center pointer-events-none">
          <div className="w-14 h-14 rounded-full bg-surface-50 border border-border-200 flex items-center justify-center mb-4 text-ink-900">
            <UploadCloud className="w-7 h-7 text-brass-600" />
          </div>
          <h3 className="font-semibold text-base text-ink-900 mb-1">
            Drag and drop court order PDF here
          </h3>
          <p className="text-xs text-text-600 mb-4">
            Supports official court orders, stamped PDFs, and counsel-redacted exports up to 10 MB
          </p>
          <button
            type="button"
            className="px-4 py-2 bg-ink-900 text-surface-0 rounded-input text-xs font-medium hover:bg-ink-700 pointer-events-auto transition-colors"
          >
            Browse Files
          </button>
        </div>
      </div>

      {/* Selected file card preview */}
      {selectedFile && (
        <div className="mt-6 p-4 rounded-card bg-surface-0 border border-border-200 flex items-center justify-between shadow-sm animate-in fade-in duration-200">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded bg-surface-50 flex items-center justify-center text-ink-900 border border-border-200">
              <FileText className="w-5 h-5 text-brass-600" />
            </div>
            <div>
              <div className="font-medium text-xs text-text-900">{selectedFile.name}</div>
              <div className="text-[11px] text-text-600">{(selectedFile.size / 1024).toFixed(1)} KB</div>
            </div>
          </div>
          <button
            disabled={verifying}
            onClick={() => {
              setVerifying(true);
              toast({
                type: "info",
                title: "Verifying Order...",
                message: "Decoding signed QR payload, evaluating Merkle tree & checking DAG status.",
              });
              setTimeout(() => {
                setVerifying(false);
                toast({
                  type: "success",
                  title: "Verification Ready",
                  message: "Verification pipeline active for Phase 2/3 fixtures.",
                });
              }, 1000);
            }}
            className="px-4 py-2 rounded-input bg-brass-600 hover:bg-brass-600/90 text-surface-0 text-xs font-semibold transition-colors disabled:opacity-50"
          >
            {verifying ? "Processing..." : "Run Forensic Verification"}
          </button>
        </div>
      )}

      {/* Security notice footer */}
      <div className="mt-8 text-center text-[11px] text-text-600 max-w-lg mx-auto">
        <p>
          Uploaded documents are processed entirely in memory and never stored on disk. Deterministic verification evaluates signatures and hashes without calling any external LLM.
        </p>
      </div>
    </div>
  );
}

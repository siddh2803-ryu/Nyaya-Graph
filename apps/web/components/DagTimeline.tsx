"use client";

import React from "react";
import Link from "next/link";
import { GitBranch, Clock, ArrowRight, ShieldCheck, AlertTriangle } from "lucide-react";

export interface DagNodeItem {
  id: string;
  data: {
    order_id: string;
    state_effect: string;
    derived_status: "IN_FORCE" | "MODIFIED" | "VACATED" | "DISPOSED";
    affected_by_order_id?: string | null;
    status_reason?: string | null;
    issued_at: string;
    merkle_root: string;
  };
}

export interface DagEdgeItem {
  id: string;
  source: string;
  target: string;
}

interface DagTimelineProps {
  caseCnr: string;
  currentLegalState?: string;
  nodes?: DagNodeItem[];
  edges?: DagEdgeItem[];
  portalBase?: "/court" | "/vault";
  activeOrderId?: string;
}

export function DagTimeline({
  caseCnr,
  currentLegalState = "UNKNOWN",
  nodes: initialNodes,
  edges: initialEdges = [],
  portalBase = "/court",
  activeOrderId,
}: DagTimelineProps) {
  const [nodes, setNodes] = React.useState<DagNodeItem[]>(initialNodes || []);
  const [edges, setEdges] = React.useState<DagEdgeItem[]>(initialEdges || []);
  const [legalState, setLegalState] = React.useState(currentLegalState);

  React.useEffect(() => {
    if (initialNodes && initialNodes.length > 0) {
      setNodes(initialNodes);
      setEdges(initialEdges);
      setLegalState(currentLegalState);
      return;
    }

    if (caseCnr) {
      fetch(`http://localhost:8000/api/cases/${caseCnr}/dag`)
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (data && data.nodes) {
            setNodes(data.nodes);
            setEdges(data.edges || []);
            if (data.current_legal_state) {
              setLegalState(data.current_legal_state);
            }
          }
        })
        .catch(() => {});
    }
  }, [caseCnr, initialNodes, initialEdges, currentLegalState]);
  const getStatusBadge = (status: string) => {
    switch (status) {
      case "IN_FORCE":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-verdict-green/15 text-verdict-green border border-verdict-green/30">IN FORCE</span>;
      case "MODIFIED":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-verdict-amberBg text-verdict-amber border border-verdict-amber/30">MODIFIED</span>;
      case "VACATED":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-verdict-red/15 text-verdict-red border border-verdict-red/30">VACATED</span>;
      case "DISPOSED":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-ink-700/15 text-ink-700 border border-ink-700/30">DISPOSED</span>;
      default:
        return null;
    }
  };

  return (
    <div className="bg-surface-0 rounded-card border border-border-200 shadow-sm p-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6 pb-4 border-b border-border-200">
        <div className="flex items-center gap-2">
          <GitBranch className="w-5 h-5 text-brass-600" />
          <h3 className="font-semibold text-sm text-ink-900">
            Case-State DAG Timeline (VIS-03)
          </h3>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="text-text-600">Current Legal State:</span>
          <span className="font-mono font-bold px-2 py-0.5 rounded bg-surface-50 border border-border-200 text-ink-900">
            {currentLegalState}
          </span>
        </div>
      </div>

      {/* Screen Reader Accessible List (Section 7.8) */}
      <div className="sr-only">
        <h4>Accessible Order Sequence:</h4>
        <ol>
          {nodes.map((n) => (
            <li key={n.id}>
              Order {n.data.order_id}, Effect: {n.data.state_effect}, Standing: {n.data.derived_status}
              {n.data.affected_by_order_id ? ` (by ${n.data.affected_by_order_id})` : ""}, Issued: {n.data.issued_at}
            </li>
          ))}
        </ol>
      </div>

      {/* Visual Timeline Nodes */}
      {nodes.length === 0 ? (
        <div className="py-8 text-center text-xs text-text-600">
          No orders issued for this case yet. The case is in FILED state.
        </div>
      ) : (
        <div className="relative">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {nodes.map((node, idx) => {
              const d = node.data;
              const isVacated = d.derived_status === "VACATED";
              const isModified = d.derived_status === "MODIFIED";
              const isInForce = d.derived_status === "IN_FORCE";

              return (
                <div
                  key={node.id}
                  className={`p-4 rounded-card border transition-all relative ${
                    isInForce
                      ? "bg-surface-0 border-verdict-green/60 shadow-sm"
                      : isVacated
                      ? "bg-surface-50 border-verdict-red/40 opacity-80"
                      : "bg-surface-50 border-border-200"
                  }`}
                >
                  {/* Sequence number */}
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[11px] font-mono font-bold text-text-600">
                      Node #{idx + 1}
                    </span>
                    {getStatusBadge(d.derived_status)}
                  </div>

                  {/* Order ID */}
                  <Link
                    href={`${portalBase}/orders/${d.order_id}`}
                    className="font-mono text-xs font-bold text-ink-900 hover:text-brass-600 transition-colors block mb-1"
                  >
                    {d.order_id}
                  </Link>

                  {/* State effect */}
                  <div className="text-xs font-medium text-ink-700 mb-2">
                    {d.state_effect}
                  </div>

                  {/* Vacated / Modified Reason */}
                  {d.status_reason && (
                    <div className="text-[11px] text-verdict-red mb-2 bg-verdict-red/5 p-1.5 rounded border border-verdict-red/20 font-medium">
                      {d.status_reason}
                    </div>
                  )}

                  {/* Issued timestamp & root */}
                  <div className="text-[10px] text-text-600 flex items-center justify-between pt-2 border-t border-border-200/60 font-mono">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3 text-text-600" />
                      {d.issued_at.slice(0, 10)}
                    </span>
                    <span title={d.merkle_root}>
                      Root: {d.merkle_root.slice(0, 6)}...
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

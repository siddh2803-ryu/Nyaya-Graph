"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ShieldCheck, Scale, Briefcase, FileSearch, UserCheck, ChevronDown } from "lucide-react";
import { useToast } from "./Toast";

export interface Actor {
  actor_id: string;
  role: "ISSUER" | "LAWYER" | "ADMIN";
  display_name: string;
  bench_id?: string | null;
  bar_id?: string | null;
}

export function RoleSwitcher() {
  const pathname = usePathname();
  const router = useRouter();
  const { toast } = useToast();

  const [currentActor, setCurrentActor] = useState<Actor | null>(null);
  const [availableActors, setAvailableActors] = useState<Actor[]>([]);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  // Fetch initial actors and active session
  useEffect(() => {
    async function loadData() {
      try {
        const [actorsRes, sessionRes] = await Promise.all([
          fetch("/api/actors"),
          fetch("/api/session"),
        ]);

        if (actorsRes.ok) {
          const actors = await actorsRes.json();
          setAvailableActors(actors);
        }

        if (sessionRes.ok) {
          const session = await sessionRes.json();
          if (session) {
            setCurrentActor(session);
          }
        }
      } catch (err) {
        console.error("Failed to load session/actors:", err);
      }
    }
    loadData();
  }, []);

  const switchActor = async (targetActor: Actor, targetRoute?: string) => {
    setLoading(true);
    setDropdownOpen(false);
    try {
      const res = await fetch("/api/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ actor_id: targetActor.actor_id }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.message || "Failed to switch role");
      }

      const updated = await res.json();
      setCurrentActor(updated);

      toast({
        type: "success",
        title: `Switched to ${updated.role}`,
        message: `Active actor: ${updated.display_name}`,
      });

      if (targetRoute) {
        router.push(targetRoute);
      }
    } catch (err: any) {
      toast({
        type: "error",
        title: "Role Switch Failed",
        message: err.message || "Could not switch profile",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleTabClick = (tabRole: "ISSUER" | "LAWYER" | "VERIFIER", route: string) => {
    if (tabRole === "VERIFIER") {
      router.push(route);
      return;
    }

    if (currentActor?.role === tabRole) {
      router.push(route);
      return;
    }

    // Fast-path: find default actor for this role
    const matchingActor = availableActors.find((a) => a.role === tabRole);
    if (matchingActor) {
      switchActor(matchingActor, route);
    } else {
      router.push(route);
    }
  };

  return (
    <header className="fixed top-0 left-0 right-0 h-14 bg-ink-900 border-b border-ink-700 z-40 text-surface-0 px-4 md:px-8">
      <div className="max-w-7xl mx-auto h-full flex items-center justify-between">
        {/* Brand / Logo */}
        <Link href="/" className="flex items-center gap-2 group focus:outline-none">
          <div className="w-8 h-8 rounded bg-brass-600 flex items-center justify-center font-bold text-white shadow-sm">
            <Scale className="w-5 h-5 text-surface-0" />
          </div>
          <span className="font-semibold text-lg tracking-tight text-surface-0 group-hover:text-brass-600 transition-colors">
            NyayaGraph
          </span>
          <span className="text-[10px] uppercase font-mono tracking-widest bg-ink-700 text-border-200 px-1.5 py-0.5 rounded">
            v3.0
          </span>
        </Link>

        {/* SHL-01: Persistent Three Navigation Tabs */}
        <nav className="flex items-center gap-1 md:gap-2">
          <button
            onClick={() => handleTabClick("ISSUER", "/court")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-sm font-medium transition-colors ${
              pathname.startsWith("/court")
                ? "bg-brass-600 text-surface-0"
                : "text-border-200 hover:text-surface-0 hover:bg-ink-700"
            }`}
          >
            <Scale className="w-4 h-4" />
            <span className="hidden sm:inline">Court Portal</span>
          </button>

          <button
            onClick={() => handleTabClick("LAWYER", "/vault")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-sm font-medium transition-colors ${
              pathname.startsWith("/vault")
                ? "bg-brass-600 text-surface-0"
                : "text-border-200 hover:text-surface-0 hover:bg-ink-700"
            }`}
          >
            <Briefcase className="w-4 h-4" />
            <span className="hidden sm:inline">Lawyer Vault</span>
          </button>

          <button
            onClick={() => handleTabClick("VERIFIER", "/verify")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-sm font-medium transition-colors ${
              pathname.startsWith("/verify")
                ? "bg-brass-600 text-surface-0"
                : "text-border-200 hover:text-surface-0 hover:bg-ink-700"
            }`}
          >
            <FileSearch className="w-4 h-4" />
            <span className="hidden sm:inline">Forensic Verifier</span>
          </button>
        </nav>

        {/* SHL-02: Active Role & Actor Indicator with Quick Switcher */}
        <div className="relative">
          <button
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-2 px-2.5 py-1.5 rounded bg-ink-700 hover:bg-ink-700/80 text-xs font-mono border border-border-200/30 transition-all focus:outline-none"
            aria-label="Switch active role profile"
            disabled={loading}
          >
            <UserCheck className="w-3.5 h-3.5 text-brass-600 flex-shrink-0" />
            <div className="flex flex-col text-left">
              <span className="font-semibold text-surface-0 leading-tight">
                {currentActor ? currentActor.role : "PUBLIC / UNSET"}
              </span>
              <span className="text-[10px] text-border-200 truncate max-w-[120px] md:max-w-[160px]">
                {currentActor ? currentActor.display_name : "Click to select persona"}
              </span>
            </div>
            <ChevronDown className="w-3 h-3 text-border-200 ml-1" />
          </button>

          {/* Persona selector dropdown */}
          {dropdownOpen && (
            <div className="absolute right-0 mt-2 w-72 bg-surface-0 text-text-900 rounded-card shadow-xl border border-border-200 py-2 z-50 animate-in fade-in slide-in-from-top-1 duration-150">
              <div className="px-3 py-1.5 border-b border-border-200 text-[11px] font-semibold text-text-600 uppercase tracking-wider">
                Select Demo Identity (1-Click)
              </div>
              <div className="divide-y divide-border-200/60 max-h-80 overflow-y-auto">
                {availableActors.map((actor) => {
                  const isActive = currentActor?.actor_id === actor.actor_id;
                  return (
                    <button
                      key={actor.actor_id}
                      onClick={() => switchActor(actor)}
                      className={`w-full text-left px-3 py-2 text-xs flex items-center justify-between hover:bg-surface-50 transition-colors ${
                        isActive ? "bg-surface-50 font-medium text-brass-600" : ""
                      }`}
                    >
                      <div>
                        <div className="font-semibold text-text-900">{actor.display_name}</div>
                        <div className="text-[11px] text-text-600 font-mono">
                          Role: {actor.role} {actor.bench_id ? `(${actor.bench_id})` : ""}
                          {actor.bar_id ? `(${actor.bar_id})` : ""}
                        </div>
                      </div>
                      {isActive && <span className="w-2 h-2 rounded-full bg-verdict-green" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

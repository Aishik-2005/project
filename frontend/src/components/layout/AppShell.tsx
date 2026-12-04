"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  AlertTriangle,
  BarChart3,
  BookOpenCheck,
  BrainCircuit,
  CopyCheck,
  FileText,
  FlaskConical,
  Inbox,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Settings,
  ShieldAlert,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { apiFetch, clearTokens, getAccessToken, getWebSocketUrl } from "@/lib/api";
import { getSupabaseBrowserClient } from "@/lib/supabase/client";
import { AshokaChakra, TirangaBar } from "@/components/ui/DeshbhaktiRibbon";
import { FloatingBackground } from "@/components/ui/FloatingBackground";
import { UserProfile } from "@/types/civicpredict";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Executive Dashboard", icon: LayoutDashboard },
  { href: "/grievances", label: "Grievances", icon: Inbox },
  { href: "/predictions", label: "SLA Risk Predictor", icon: BrainCircuit },
  { href: "/escalations", label: "Escalation Center", icon: ShieldAlert },
  { href: "/duplicates", label: "Duplicate Detection", icon: CopyCheck },
  { href: "/wards", label: "Ward GIS Intelligence", icon: MapPin },
  { href: "/departments", label: "Department Analytics", icon: BarChart3 },
  { href: "/simulation", label: "Stress Test Lab", icon: FlaskConical },
  { href: "/knowledge", label: "Knowledge Assistant", icon: BookOpenCheck },
  { href: "/audit-logs", label: "Audit Logs", icon: FileText },
  { href: "/settings", label: "SLA Policies & Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) {
      router.push("/login");
      return;
    }

    const cachedUser = sessionStorage.getItem("cp_user_profile");
    if (cachedUser) {
      try {
        setUser(JSON.parse(cachedUser) as UserProfile);
      } catch {
        sessionStorage.removeItem("cp_user_profile");
      }
    } else {
      apiFetch<UserProfile>("/auth/me")
        .then((profile) => {
          setUser(profile);
          sessionStorage.setItem("cp_user_profile", JSON.stringify(profile));
        })
        .catch(() => {
          clearTokens();
          router.push("/login");
        });
    }

    const supabase = getSupabaseBrowserClient();
    if (supabase) {
      // Broadcast channel works with custom FastAPI JWT auth; postgres_changes activates when Supabase Auth session exists
      const channel = supabase
        .channel("civicpredict-dashboard")
        .on("broadcast", { event: "dashboard_update" }, (payload) => {
          window.dispatchEvent(new CustomEvent("civicpredict:realtime", { detail: payload }));
        })
        .on(
          "postgres_changes",
          { event: "*", schema: "public", table: "grievances" },
          (payload) => {
            window.dispatchEvent(new CustomEvent("civicpredict:realtime", { detail: payload }));
          }
        )
        .on(
          "postgres_changes",
          { event: "*", schema: "public", table: "grievance_timeline" },
          (payload) => {
            window.dispatchEvent(new CustomEvent("civicpredict:realtime", { detail: payload }));
          }
        )
        .on(
          "postgres_changes",
          { event: "*", schema: "public", table: "escalation_history" },
          (payload) => {
            window.dispatchEvent(new CustomEvent("civicpredict:realtime", { detail: payload }));
          }
        )
        .subscribe((status) => {
          setWsConnected(status === "SUBSCRIBED");
        });

      return () => {
        void supabase.removeChannel(channel);
      };
    }

    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(getWebSocketUrl());
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => setWsConnected(false);
      ws.onerror = () => setWsConnected(false);
    } catch {
      setWsConnected(false);
    }

    return () => {
      if (ws) ws.close();
    };
  }, [router]);

  const handleLogout = () => {
    clearTokens();
    router.push("/login");
  };

  return (
    <div className="min-h-screen flex bg-gradient-to-br from-orange-50/40 via-white to-emerald-50/40 text-slate-900 relative">
      <FloatingBackground variant="light" />

      {/* Mobile Drawer Backdrop */}
      {mobileNavOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/60 backdrop-blur-xs md:hidden"
          onClick={() => setMobileNavOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Aesthetic Dark Slate Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 shrink-0 bg-slate-950 text-slate-100 flex flex-col justify-between border-r border-slate-800/80 transition-transform duration-200 md:static md:translate-x-0 md:z-20 ${
          mobileNavOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div>
          <TirangaBar />
          <div className="p-5 border-b border-slate-800/80 flex items-center justify-between gap-2">
            <Link
              href="/"
              onClick={() => setMobileNavOpen(false)}
              className="flex items-center gap-3 hover:opacity-90 transition-opacity min-w-0"
            >
              <div className="w-9 h-9 rounded-xl bg-white flex items-center justify-center shadow-md shadow-indigo-500/20 shrink-0">
                <AshokaChakra className="w-6 h-6" />
              </div>
              <div className="min-w-0">
                <h1 className="font-headline text-title-lg text-white leading-tight tracking-tight">
                  CivicPredict
                </h1>
                <p className="font-mono text-[10px] text-orange-300 uppercase tracking-wider truncate">
                  Jan Seva · SLA v2.4
                </p>
              </div>
            </Link>
            <button
              type="button"
              onClick={() => setMobileNavOpen(false)}
              aria-label="Close navigation menu"
              className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <nav className="p-3 flex flex-col gap-1" aria-label="Main Navigation">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => setMobileNavOpen(false)}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-xl font-body text-body-sm transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-blue-700 to-emerald-600 text-white font-medium shadow-md shadow-blue-900/30"
                      : "text-slate-400 hover:bg-slate-900 hover:text-slate-100"
                  }`}
                >
                  <Icon className={`w-4 h-4 shrink-0 ${isActive ? "text-white" : "text-slate-400"}`} />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-slate-800/80 flex flex-col gap-3 bg-slate-900/40">
          {user && (
            <div className="text-xs">
              <p className="font-semibold text-white truncate">{user.full_name}</p>
              <p className="text-slate-400 truncate text-[11px]">{user.designation}</p>
              <span className="inline-block mt-1.5 px-2 py-0.5 rounded-md bg-indigo-500/20 border border-indigo-400/20 text-indigo-300 text-[10px] font-mono">
                {user.role}
              </span>
            </div>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-rose-600 text-slate-200 hover:text-white text-xs font-medium transition-colors cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        <header className="sticky top-0 z-20 bg-white/80 backdrop-blur-md border-b border-slate-200/80 shrink-0">
          <TirangaBar />
          <div className="h-14 px-4 md:px-6 flex items-center justify-between">
          <div className="flex items-center gap-2.5 text-body-sm text-slate-500">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              className="md:hidden p-1.5 rounded-lg text-slate-600 hover:bg-slate-100 cursor-pointer"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="inline-block w-2 h-2 rounded-full bg-emerald-500" />
            <span className="font-semibold text-slate-900">
              Bhubaneswar Municipal Corporation
            </span>
            <span className="text-slate-300">·</span>
            <span className="hidden sm:inline">Proactive SLA Intelligence</span>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5 text-xs font-mono">
              {wsConnected ? (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200/80">
                  <Wifi className="w-3 h-3" /> Live Stream
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 text-slate-600">
                  <WifiOff className="w-3 h-3" /> Sync Ready
                </span>
              )}
            </div>
            <Link
              href="/escalations"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 text-label-sm font-semibold hover:bg-rose-100 transition-colors"
            >
              <AlertTriangle className="w-3.5 h-3.5" />
              Escalation Queue
            </Link>
          </div>
          </div>
        </header>

        <main className="flex-1 p-6 md:p-8 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}

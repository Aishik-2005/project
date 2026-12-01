"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Lock,
  Mail,
  Phone,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { AshokaChakra, TirangaBar } from "@/components/ui/DeshbhaktiRibbon";
import { FloatingBackground } from "@/components/ui/FloatingBackground";
import { apiFetch, setTokens } from "@/lib/api";
import { Button } from "@/components/ui/button";

interface LoginTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export default function LoginPage() {
  const router = useRouter();
  const [authMode, setAuthMode] = useState<"email" | "phone">("email");
  const [identifier, setIdentifier] = useState("demo@gmail.com");
  const [password, setPassword] = useState("Demo@2026");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleModeSwitch = (mode: "email" | "phone") => {
    setAuthMode(mode);
    setError(null);
    if (mode === "email") {
      setIdentifier("demo@gmail.com");
      setPassword("Demo@2026");
    } else {
      setIdentifier("9876543210");
      setPassword("Demo@2026");
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const data = await apiFetch<LoginTokenResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ identifier, password }),
      });
      setTokens(data.access_token, data.refresh_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setError(null);
    setDemoLoading(true);
    try {
      const data = await apiFetch<LoginTokenResponse>("/auth/demo", {
        method: "POST",
      });
      setTokens(data.access_token, data.refresh_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative bg-slate-950 flex flex-col lg:flex-row">
      <FloatingBackground variant="dark" />
      {/* Left Brand Showcase */}
      <div className="relative z-10 lg:w-1/2 p-8 lg:p-14 flex flex-col justify-between bg-gradient-to-br from-slate-950/90 via-indigo-950/60 to-slate-950/90 text-white border-b lg:border-b-0 lg:border-r border-slate-800/80">
        <div>
          <TirangaBar className="mb-6 rounded-full" />
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-xs font-medium text-slate-400 hover:text-white transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Overview
          </Link>

          <div className="mt-10 flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-white flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <AshokaChakra className="w-7 h-7" />
            </div>
            <div>
              <h1 className="font-headline text-2xl font-bold tracking-tight">CivicPredict</h1>
              <p className="text-xs text-orange-300 font-medium">Seva Parmo Dharma · Digital India</p>
              <p className="text-xs font-mono text-indigo-300">BSCC · SLA Command Console</p>
            </div>
          </div>

          <h2 className="mt-8 font-headline text-3xl sm:text-4xl font-bold leading-tight text-white max-w-md">
            Proactive Governance for Every Municipal Ward.
          </h2>
          <p className="mt-4 text-slate-300 text-sm leading-relaxed max-w-md">
            Sign in using your registered Gmail / municipal email or mobile number to monitor live
            grievance queues, SLA breach predictions, and proactive escalations.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-2 gap-4 max-w-md">
          <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
            <p className="font-mono text-xs text-indigo-300">DEMO GMAIL</p>
            <p className="font-mono text-xs text-white mt-1">demo@gmail.com</p>
            <p className="font-mono text-[11px] text-slate-400">Pass: Demo@2026</p>
          </div>
          <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
            <p className="font-mono text-xs text-emerald-300">DEMO NUMBER</p>
            <p className="font-mono text-xs text-white mt-1">+91 9876543210</p>
            <p className="font-mono text-[11px] text-slate-400">Pass: Demo@2026</p>
          </div>
        </div>
      </div>

      {/* Right Auth Form */}
      <div className="lg:w-1/2 flex items-center justify-center p-6 sm:p-12 bg-slate-50">
        <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-xl shadow-slate-200/60 p-8 flex flex-col gap-6">
          <div>
            <h2 className="font-headline text-2xl font-bold text-slate-900">Officer Sign In</h2>
            <p className="text-sm text-slate-500 mt-1">
              Choose Gmail/Email or Phone Number authentication
            </p>
          </div>

          {/* Auth Mode Toggle */}
          <div className="grid grid-cols-2 gap-1.5 p-1 rounded-xl bg-slate-100 border border-slate-200/80">
            <button
              type="button"
              onClick={() => handleModeSwitch("email")}
              className={`flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                authMode === "email"
                  ? "bg-white text-indigo-600 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Mail className="w-3.5 h-3.5" />
              Gmail / Email
            </button>
            <button
              type="button"
              onClick={() => handleModeSwitch("phone")}
              className={`flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                authMode === "phone"
                  ? "bg-white text-indigo-600 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Phone className="w-3.5 h-3.5" />
              Mobile Number
            </button>
          </div>

          {error && (
            <div
              role="alert"
              className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-body text-xs font-medium"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="identifier" className="font-body text-xs font-semibold text-slate-700">
                {authMode === "email" ? "Gmail or Municipal Email" : "Registered Mobile Number"}
              </label>
              <div className="relative">
                {authMode === "email" ? (
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                ) : (
                  <Phone className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                )}
                <input
                  id="identifier"
                  type={authMode === "email" ? "email" : "tel"}
                  required
                  placeholder={authMode === "email" ? "demo@gmail.com" : "+91 9876543210"}
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm text-slate-900 focus:outline-none focus:bg-white focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/15 transition-all"
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="password" className="font-body text-xs font-semibold text-slate-700">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm text-slate-900 focus:outline-none focus:bg-white focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/15 transition-all"
                />
              </div>
            </div>

            <Button type="submit" size="lg" disabled={loading} className="w-full mt-1">
              {loading ? "Signing In..." : "Sign In to Console"}
              <ArrowRight className="w-4 h-4" />
            </Button>
          </form>

          <div className="relative flex items-center py-1">
            <div className="flex-grow border-t border-slate-200" />
            <span className="shrink mx-3 text-[11px] font-mono uppercase text-slate-400">
              Instant Sandbox
            </span>
            <div className="flex-grow border-t border-slate-200" />
          </div>

          <Button
            type="button"
            variant="outline"
            size="lg"
            onClick={handleDemoLogin}
            disabled={demoLoading}
            className="w-full border-indigo-200 bg-indigo-50/50 text-indigo-700 hover:bg-indigo-100/70"
          >
            <Sparkles className="w-4 h-4 text-indigo-600" />
            {demoLoading ? "Entering Demo..." : "One-Click Demo Officer Login"}
          </Button>

          <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1">
              <UserCheck className="w-3.5 h-3.5 text-emerald-600" /> Admin: admin@bscc.gov.in
            </span>
            <button
              type="button"
              onClick={() => {
                setAuthMode("email");
                setIdentifier("admin@bscc.gov.in");
                setPassword("CivicPredict@2026");
              }}
              className="text-indigo-600 font-semibold hover:underline cursor-pointer"
            >
              Fill Admin
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

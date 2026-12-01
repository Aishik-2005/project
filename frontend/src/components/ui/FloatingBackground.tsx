"use client";

import React from "react";

export function FloatingBackground({ variant = "light" }: { variant?: "light" | "dark" }) {
  const isDark = variant === "dark";
  return (
    <div
      aria-hidden="true"
      className="fixed inset-0 overflow-hidden pointer-events-none z-0"
    >
      {/* Soft glowing Tricolor-inspired gradient orbs */}
      <div
        className={`absolute -top-24 -left-24 w-96 h-96 rounded-full blur-3xl animate-float-orb ${
          isDark ? "bg-[#FF9933]/15" : "bg-[#FF9933]/20"
        }`}
      />
      <div
        className={`absolute top-1/3 -right-20 w-[420px] h-[420px] rounded-full blur-3xl animate-float-orb ${
          isDark ? "bg-[#138808]/15" : "bg-[#138808]/18"
        }`}
        style={{ animationDelay: "3s" }}
      />
      <div
        className={`absolute -bottom-28 left-1/3 w-80 h-80 rounded-full blur-3xl animate-float-orb ${
          isDark ? "bg-indigo-500/20" : "bg-blue-400/20"
        }`}
        style={{ animationDelay: "6s" }}
      />

      {/* Floating geometric civic diamonds */}
      <div
        className={`absolute top-24 left-[8%] w-16 h-16 rounded-2xl border animate-float-slow ${
          isDark
            ? "border-[#FF9933]/25 bg-[#FF9933]/10"
            : "border-[#FF9933]/40 bg-orange-50/60 shadow-sm"
        }`}
      />
      <div
        className={`absolute top-44 right-[10%] w-24 h-24 rounded-3xl border animate-float-medium ${
          isDark
            ? "border-[#138808]/25 bg-[#138808]/10"
            : "border-[#138808]/40 bg-emerald-50/60 shadow-sm"
        }`}
      />
      <div
        className={`absolute bottom-28 left-[15%] w-14 h-14 rounded-2xl border animate-float-medium ${
          isDark
            ? "border-blue-400/20 bg-blue-500/10"
            : "border-blue-300/60 bg-white/60 shadow-sm"
        }`}
        style={{ animationDelay: "2s" }}
      />
      <div
        className={`absolute bottom-20 right-[18%] w-20 h-20 rounded-2xl border animate-float-slow ${
          isDark
            ? "border-slate-700 bg-slate-800/30"
            : "border-[#138808]/35 bg-white/60 shadow-sm"
        }`}
        style={{ animationDelay: "4s" }}
      />
    </div>
  );
}

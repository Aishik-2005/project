"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Bell,
  CheckCircle2,
  ClipboardPlus,
  Handshake,
  Languages,
  Search,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { AshokaChakra, TirangaBar } from "@/components/ui/DeshbhaktiRibbon";
import { FloatingBackground } from "@/components/ui/FloatingBackground";
import { apiFetch, setTokens } from "@/lib/api";

interface DemoTokenResponse {
  access_token: string;
  refresh_token: string;
}

const COPY = {
  en: {
    subtitle: "Jan Seva · Bhubaneswar Municipal Helpdesk",
    citizenBtn: "Citizen Portal",
    officerBtn: "Officer Sign In",
    demoBtn: "Try Demo",
    demoOpening: "Opening...",
    pill: "Satyameva Jayate · Swachh Bharat · Digital India",
    heroTitle1: "Report Civic Issues & ",
    heroTitle2: "Build a Better Bharat.",
    heroDesc:
      "Every citizen deserves clean water, safe roads, and prompt service. Submit a grievance in 30 seconds or track live progress with full transparency.",
    citizenCardTag: "For Citizens (No Login)",
    citizenCardTitle: "Report or Track Issue",
    demoCardTag: "Instant Preview",
    demoCardTitle: "Try Officer Demo",
    demoCardLaunching: "Launching Demo...",
    trust1: "Sign in with Gmail or Mobile Number",
    trust2: "Citizen-Confirmed Closures",
    stepsHeading: "How It Works in 4 Simple Steps",
    stepsSub: "Designed for every citizen — simple, transparent, and accountable.",
    footer: "CivicPredict · Seva Parmo Dharma · Digital India · Jai Hind",
    steps: [
      {
        step: "1",
        icon: ClipboardPlus,
        title: "Register Grievance",
        desc: "Submit your civic issue in under 30 seconds — no account needed.",
        color: "bg-orange-50 text-[#FF9933] border-orange-200",
      },
      {
        step: "2",
        icon: Search,
        title: "Track Status",
        desc: "Check live progress anytime using your tracking number.",
        color: "bg-blue-50 text-[#000080] border-blue-200",
      },
      {
        step: "3",
        icon: Bell,
        title: "Get Updates",
        desc: "Officers receive smart alerts before any deadline is missed.",
        color: "bg-amber-50 text-amber-600 border-amber-200",
      },
      {
        step: "4",
        icon: Handshake,
        title: "Find a Solution",
        desc: "Confirm when the problem is fixed on the ground.",
        color: "bg-emerald-50 text-[#138808] border-emerald-200",
      },
    ],
  },
  hi: {
    subtitle: "जन सेवा · भुवनेश्वर नगर निगम हेल्पडेस्क",
    citizenBtn: "नागरिक पोर्टल",
    officerBtn: "अधिकारी लॉगिन",
    demoBtn: "डेमो देखें",
    demoOpening: "खुल रहा है...",
    pill: "सत्यमेव जयते · स्वच्छ भारत · डिजिटल इंडिया",
    heroTitle1: "अपनी समस्या दर्ज करें और ",
    heroTitle2: "स्वच्छ भारत का निर्माण करें।",
    heroDesc:
      "हर नागरिक स्वच्छ पानी, सुरक्षित सड़क और समय पर सेवा का हकदार है। 30 सेकंड में शिकायत दर्ज करें और पारदर्शी तरीके से लाइव स्थिति देखें।",
    citizenCardTag: "नागरिकों के लिए (बिना लॉगिन)",
    citizenCardTitle: "शिकायत दर्ज करें / स्थिति देखें",
    demoCardTag: "तुरंत पूर्वावलोकन",
    demoCardTitle: "अधिकारी डेमो चलाएं",
    demoCardLaunching: "डेमो शुरू हो रहा है...",
    trust1: "Gmail या मोबाइल नंबर से आसान लॉगिन",
    trust2: "नागरिक पुष्टि के बाद ही समाधान बंद",
    stepsHeading: "4 आसान चरणों में समाधान",
    stepsSub: "हर नागरिक के लिए सरल, पारदर्शी और जवाबदेह सेवा।",
    footer: "CivicPredict · सेवा परमो धर्मः · डिजिटल इंडिया · जय हिंद",
    steps: [
      {
        step: "1",
        icon: ClipboardPlus,
        title: "शिकायत दर्ज करें",
        desc: "बिना किसी अकाउंट के 30 सेकंड में अपनी समस्या भेजें।",
        color: "bg-orange-50 text-[#FF9933] border-orange-200",
      },
      {
        step: "2",
        icon: Search,
        title: "स्थिति जांचें",
        desc: "अपने ट्रैकिंग नंबर से कभी भी लाइव प्रगति देखें।",
        color: "bg-blue-50 text-[#000080] border-blue-200",
      },
      {
        step: "3",
        icon: Bell,
        title: "त्वरित अलर्ट",
        desc: "समय-सीमा से पहले अधिकारियों को स्वतः सूचना मिलती है।",
        color: "bg-amber-50 text-amber-600 border-amber-200",
      },
      {
        step: "4",
        icon: Handshake,
        title: "संपूर्ण समाधान",
        desc: "जमीन पर काम पूरा होने पर अपनी पुष्टि दें।",
        color: "bg-emerald-50 text-[#138808] border-emerald-200",
      },
    ],
  },
} as const;

export default function LandingPage() {
  const router = useRouter();
  const [demoLoading, setDemoLoading] = useState(false);
  const [lang, setLang] = useState<"en" | "hi">("en");
  const t = COPY[lang];

  const handleInstantDemo = async () => {
    setDemoLoading(true);
    try {
      const data = await apiFetch<DemoTokenResponse>("/auth/demo", {
        method: "POST",
      });
      setTokens(data.access_token, data.refresh_token);
      router.push("/dashboard");
    } catch {
      router.push("/login");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative bg-gradient-to-br from-orange-50/40 via-white to-emerald-50/40 text-slate-900 flex flex-col">
      <FloatingBackground variant="light" />

      {/* Tiranga Ribbon + Friendly Sticky Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
        <TirangaBar />
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-white border border-slate-200 flex items-center justify-center shadow-sm">
              <AshokaChakra className="w-7 h-7" />
            </div>
            <div>
              <span className="font-headline text-lg font-bold tracking-tight text-slate-900 block leading-none">
                CivicPredict
              </span>
              <span className="text-[11px] text-slate-500 font-medium">
                {t.subtitle}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border border-orange-200 bg-orange-50/70 text-orange-800 hover:bg-orange-100 transition-colors cursor-pointer"
              title="Switch Language / भाषा बदलें"
            >
              <Languages className="w-3.5 h-3.5" />
              {lang === "en" ? "हिन्दी" : "English"}
            </button>
            <Link
              href="/citizen"
              className="px-3.5 py-2 rounded-xl text-sm font-semibold text-[#138808] bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 transition-colors"
            >
              {t.citizenBtn}
            </Link>
            <Link
              href="/login"
              className="hidden sm:inline-flex px-3.5 py-2 rounded-xl text-sm font-semibold text-slate-700 hover:bg-slate-100 transition-colors"
            >
              {t.officerBtn}
            </Link>
            <button
              type="button"
              onClick={handleInstantDemo}
              disabled={demoLoading}
              className="hidden md:inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-[#FF9933] via-blue-700 to-[#138808] text-white shadow-sm hover:opacity-95 cursor-pointer disabled:opacity-60"
            >
              <Sparkles className="w-4 h-4" />
              {demoLoading ? t.demoOpening : t.demoBtn}
            </button>
          </div>
        </div>
      </header>

      {/* Main Hero */}
      <main className="relative z-10 flex-1">
        <section className="max-w-7xl mx-auto px-6 pt-12 pb-16 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 flex flex-col gap-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/95 border border-orange-200 shadow-2xs text-slate-800 text-xs font-semibold w-fit">
              <span className="w-2 h-2 rounded-full bg-[#FF9933] animate-pulse" />
              <span>{t.pill}</span>
              <span className="w-2 h-2 rounded-full bg-[#138808] animate-pulse" />
            </div>

            <h1 className="font-headline text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 leading-[1.15]">
              {t.heroTitle1}
              <span className="bg-gradient-to-r from-[#FF9933] via-[#000080] to-[#138808] bg-clip-text text-transparent">
                {t.heroTitle2}
              </span>
            </h1>

            <p className="text-slate-600 text-base sm:text-lg leading-relaxed">
              {t.heroDesc}
            </p>

            {/* Clear User-Friendly Action Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 pt-1">
              <Link
                href="/citizen"
                className="group p-4 rounded-2xl bg-gradient-to-br from-[#138808] to-emerald-700 text-white shadow-lg shadow-emerald-700/20 hover:shadow-xl transition-all flex items-center justify-between"
              >
                <div>
                  <span className="text-[11px] uppercase tracking-wider font-semibold text-emerald-100 block">
                    {t.citizenCardTag}
                  </span>
                  <span className="text-base font-bold">{t.citizenCardTitle}</span>
                </div>
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>

              <button
                type="button"
                onClick={handleInstantDemo}
                disabled={demoLoading}
                className="group p-4 rounded-2xl bg-white border border-orange-200 shadow-md hover:border-[#FF9933] hover:shadow-lg transition-all flex items-center justify-between text-left cursor-pointer"
              >
                <div>
                  <span className="text-[11px] uppercase tracking-wider font-semibold text-[#FF9933] block">
                    {t.demoCardTag}
                  </span>
                  <span className="text-base font-bold text-slate-900">
                    {demoLoading ? t.demoCardLaunching : t.demoCardTitle}
                  </span>
                </div>
                <Sparkles className="w-5 h-5 text-[#000080] group-hover:scale-110 transition-transform" />
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-5 text-xs text-slate-600 pt-1">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#138808]" /> {t.trust1}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <UserCheck className="w-4 h-4 text-[#000080]" /> {t.trust2}
              </span>
            </div>
          </div>

          {/* Floating Hero Visual */}
          <div className="lg:col-span-6">
            <div className="relative rounded-3xl overflow-hidden border-4 border-white shadow-2xl shadow-blue-900/10 bg-white">
              <TirangaBar />
              <img
                src="/images/civic-hero.jpg"
                alt="Submit Your Grievance, Grievance Redressal Cell, and Grievance Resolved"
                className="w-full h-auto object-cover"
              />
            </div>
          </div>
        </section>

        {/* Simple 4-Step Guide */}
        <section className="max-w-7xl mx-auto px-6 pb-20">
          <div className="text-center max-w-xl mx-auto mb-10">
            <h2 className="font-headline text-2xl sm:text-3xl font-bold text-slate-900">
              {t.stepsHeading}
            </h2>
            <p className="text-sm text-slate-600 mt-1.5">
              {t.stepsSub}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {t.steps.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.step}
                  className="p-6 rounded-2xl bg-white/90 backdrop-blur-sm border border-slate-200/80 shadow-sm hover:shadow-md transition-all flex flex-col gap-3"
                >
                  <div className="flex items-center justify-between">
                    <div className={`w-11 h-11 rounded-xl border flex items-center justify-center ${item.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className="font-mono text-xs font-bold text-slate-400">STEP {item.step}</span>
                  </div>
                  <h3 className="font-title text-base font-bold text-slate-900">{item.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="relative z-10 bg-white/80 backdrop-blur-sm border-t border-slate-200 text-center text-xs text-slate-600 font-medium">
        <div className="py-4 px-6">{t.footer}</div>
        <TirangaBar />
      </footer>
    </div>
  );
}

"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardPlus,
  Clock,
  Languages,
  MapPin,
  Search,
  Sparkles,
} from "lucide-react";
import { AshokaChakra, TirangaBar } from "@/components/ui/DeshbhaktiRibbon";
import { FloatingBackground } from "@/components/ui/FloatingBackground";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Grievance } from "@/types/civicpredict";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const WARDS_LIST = [
  { id: 1, label: "Ward 07 · Chandrasekharpur", lat: 20.3235, lng: 85.8175 },
  { id: 2, label: "Ward 11 · Patia North", lat: 20.3533, lng: 85.8198 },
  { id: 3, label: "Ward 16 · Nayapalli", lat: 20.2982, lng: 85.8142 },
  { id: 4, label: "Ward 19 · Rasulgarh", lat: 20.2936, lng: 85.8647 },
  { id: 5, label: "Ward 24 · Saheed Nagar", lat: 20.2882, lng: 85.8453 },
  { id: 6, label: "Ward 38 · Unit-VI / Capital", lat: 20.2687, lng: 85.8236 },
  { id: 7, label: "Ward 42 · Khandagiri", lat: 20.2589, lng: 85.7831 },
];

const CATEGORIES = [
  { label: "Water Pipe Leak / Outage", hiLabel: "पानी पाइप लीकेज / सप्लाई बंद", value: "Water Pipeline", deptId: 1 },
  { label: "Dirty / Contaminated Water", hiLabel: "गंदा / दूषित पानी", value: "Water Quality", deptId: 1 },
  { label: "Blocked Drain / Flooding", hiLabel: "नाली जाम / जलभराव", value: "Drainage", deptId: 3 },
  { label: "Road Pothole / Damage", hiLabel: "सड़क गड्ढा / मरम्मत", value: "Road Repair", deptId: 3 },
  { label: "Garbage / Sanitation", hiLabel: "कचरा / स्वच्छता", value: "Solid Waste", deptId: 2 },
  { label: "Street Light Not Working", hiLabel: "स्ट्रीट लाइट खराब", value: "Street Lighting", deptId: 4 },
  { label: "Footpath Encroachment", hiLabel: "अतिक्रमण शिकायत", value: "Encroachment", deptId: 5 },
];

const QUICK_TEMPLATES = [
  { catIdx: 0, en: "Water Leak", hi: "पानी रिसाव", title: "Burst water supply pipe leaking on main road" },
  { catIdx: 4, en: "Garbage Pickup", hi: "कचरा सफाई", title: "Uncollected garbage pile overflowing near colony" },
  { catIdx: 5, en: "Street Light Off", hi: "स्ट्रीट लाइट बंद", title: "Street light pole not working at night" },
  { catIdx: 3, en: "Road Pothole", hi: "सड़क गड्ढा", title: "Deep pothole causing traffic hazard on road" },
];

export default function CitizenTrackerPage() {
  const [lang, setLang] = useState<"en" | "hi">("en");
  const [tab, setTab] = useState<"track" | "submit">("track");
  const [grievances, setGrievances] = useState<Grievance[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"All" | "Open" | "In Progress" | "Resolved">("All");
  const [confirmed, setConfirmed] = useState<boolean | null>(null);
  const [comment, setComment] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // New complaint form
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [catIdx, setCatIdx] = useState(0);
  const [wardId, setWardId] = useState(5);
  const [gpsCoords, setGpsCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [gpsStatus, setGpsStatus] = useState<string | null>(null);
  const [createdBanner, setCreatedBanner] = useState<string | null>(null);

  const loadPublicList = async () => {
    try {
      const res = await fetch(`${API_BASE}/grievances/public/track`);
      const json = await res.json();
      const items: Grievance[] = json.data || [];
      setGrievances(items);
      if (items.length > 0 && selectedId === null) {
        setSelectedId(items[0].id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    void loadPublicList();
    try {
      const saved = localStorage.getItem("cp_citizen_draft");
      if (saved) {
        const draft = JSON.parse(saved) as {
          title?: string;
          description?: string;
          catIdx?: number;
          wardId?: number;
        };
        if (draft.title) setTitle(draft.title);
        if (draft.description) setDescription(draft.description);
        if (typeof draft.catIdx === "number") setCatIdx(draft.catIdx);
        if (typeof draft.wardId === "number") setWardId(draft.wardId);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    try {
      if (title || description) {
        localStorage.setItem(
          "cp_citizen_draft",
          JSON.stringify({ title, description, catIdx, wardId })
        );
      }
    } catch {
      // ignore storage errors
    }
  }, [title, description, catIdx, wardId]);

  const filteredGrievances = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return grievances.filter((g) => {
      const matchesStatus =
        statusFilter === "All" ||
        (statusFilter === "Open" && (g.official_status === "Pending" || g.official_status === "Assigned")) ||
        (statusFilter === "In Progress" && (g.official_status === "In Progress" || g.official_status === "Escalated")) ||
        (statusFilter === "Resolved" && g.official_status === "Resolved");
      const matchesQuery =
        !q ||
        g.complaint_number.toLowerCase().includes(q) ||
        g.title.toLowerCase().includes(q) ||
        (g.ward_number || "").toLowerCase().includes(q);
      return matchesStatus && matchesQuery;
    });
  }, [grievances, searchQuery, statusFilter]);

  const current =
    filteredGrievances.find((g) => g.id === selectedId) ??
    filteredGrievances[0] ??
    grievances.find((g) => g.id === selectedId) ??
    grievances[0];

  const handleDetectGps = () => {
    if (!navigator.geolocation) {
      setGpsStatus(lang === "hi" ? "GPS उपलब्ध नहीं है" : "GPS not supported on this device");
      return;
    }
    setGpsStatus(lang === "hi" ? "लोकेशन प्राप्त हो रही है..." : "Detecting location...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setGpsCoords({
          lat: Number(pos.coords.latitude.toFixed(5)),
          lng: Number(pos.coords.longitude.toFixed(5)),
        });
        setGpsStatus(
          lang === "hi"
            ? `लोकेशन जुड़ गई (${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)})`
            : `Location attached (${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)})`
        );
      },
      () => {
        setGpsStatus(lang === "hi" ? "वार्ड लोकेशन उपयोग होगी" : "Using selected ward coordinates");
      },
      { timeout: 6000 }
    );
  };

  const handleCreatePublic = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setCreatedBanner(null);
    const ward = WARDS_LIST.find((w) => w.id === wardId) ?? WARDS_LIST[0];
    const cat = CATEGORIES[catIdx] ?? CATEGORIES[0];
    try {
      const res = await fetch(`${API_BASE}/grievances/public/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          description,
          category: cat.value,
          ward_id: ward.id,
          department_id: cat.deptId,
          location_label: ward.label,
          latitude: gpsCoords?.lat ?? ward.lat,
          longitude: gpsCoords?.lng ?? ward.lng,
          priority: "High",
          sla_window_hours: 24,
        }),
      });
      if (res.ok) {
        const json = await res.json();
        const created: Grievance = json.data;
        setTitle("");
        setDescription("");
        setGpsCoords(null);
        setGpsStatus(null);
        localStorage.removeItem("cp_citizen_draft");
        await loadPublicList();
        setSelectedId(created.id);
        setCreatedBanner(
          lang === "hi"
            ? `शिकायत दर्ज हो गई! आपका ट्रैकिंग नंबर है: ${created.complaint_number}`
            : `Submitted! Your Tracking ID is ${created.complaint_number}`
        );
        setTab("track");
      }
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitFeedback = async () => {
    if (!current || confirmed === null) return;
    setSubmitting(true);
    setMessage(null);
    try {
      const res = await fetch(`${API_BASE}/grievances/${current.id}/citizen-feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmed_resolved: confirmed, comment: comment.trim() || null }),
      });
      if (res.ok) {
        setMessage(
          confirmed
            ? lang === "hi"
              ? "धन्यवाद! समाधान की पुष्टि सुरक्षित कर ली गई है।"
              : "Thank you! Resolution confirmed and saved."
            : lang === "hi"
              ? "असंतुष्ट के रूप में दर्ज — शिकायत पुनः खोल दी गई है।"
              : "Reported as still unresolved — ticket has been reopened and escalated."
        );
        setComment("");
        await loadPublicList();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  const stageStep =
    current?.official_status === "Resolved"
      ? 4
      : current?.official_status === "Escalated" || current?.official_status === "In Progress"
        ? 3
        : 2;

  const stageLabels =
    lang === "hi"
      ? ["दर्ज हुई", "विभाग को भेजी", "कार्य प्रगति पर", "समाधान हुआ"]
      : ["Submitted", "Assigned", "Working On It", "Resolved"];

  return (
    <div className="min-h-screen relative bg-gradient-to-br from-orange-50/35 via-white to-emerald-50/35 flex flex-col">
      <FloatingBackground variant="light" />

      <header className="sticky top-0 z-20 bg-white/85 backdrop-blur-md border-b border-slate-200">
        <TirangaBar />
        <div className="px-6 h-16 flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-white border border-slate-200 flex items-center justify-center shadow-xs">
              <AshokaChakra className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-headline text-base font-bold text-slate-900">
                {lang === "hi" ? "नागरिक सेवा पोर्टल" : "Nagrik Seva Portal"}
              </h1>
              <p className="text-[11px] text-slate-500">
                {lang === "hi"
                  ? "स्वच्छ भारत · शिकायत दर्ज करें व लाइव स्थिति देखें"
                  : "Jan Seva · Report Issues & Track Live Progress"}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border border-orange-200 bg-orange-50/70 text-orange-800 hover:bg-orange-100 cursor-pointer"
            >
              <Languages className="w-3.5 h-3.5" />
              {lang === "en" ? "हिन्दी" : "English"}
            </button>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900 px-3 py-1.5 rounded-lg hover:bg-slate-100"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> {lang === "hi" ? "मुख्य पृष्ठ" : "Home"}
            </Link>
          </div>
        </div>
      </header>

      <main className="relative z-10 max-w-2xl w-full mx-auto p-6 flex flex-col gap-5">
        {/* Friendly Tab Switcher */}
        <div className="grid grid-cols-2 gap-2 p-1.5 rounded-2xl bg-white border border-slate-200 shadow-xs">
          <button
            type="button"
            onClick={() => setTab("track")}
            className={`py-2.5 px-4 rounded-xl text-xs sm:text-sm font-semibold flex items-center justify-center gap-2 cursor-pointer transition-all ${
              tab === "track"
                ? "bg-gradient-to-r from-[#000080] to-blue-700 text-white shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Search className="w-4 h-4" />
            {lang === "hi" ? "स्थिति जांचें" : "Track My Complaint"}
          </button>
          <button
            type="button"
            onClick={() => setTab("submit")}
            className={`py-2.5 px-4 rounded-xl text-xs sm:text-sm font-semibold flex items-center justify-center gap-2 cursor-pointer transition-all ${
              tab === "submit"
                ? "bg-gradient-to-r from-[#138808] to-emerald-600 text-white shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <ClipboardPlus className="w-4 h-4" />
            {lang === "hi" ? "नई शिकायत दर्ज करें" : "Report New Issue"}
          </button>
        </div>

        {createdBanner && (
          <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-sm font-semibold">
            {createdBanner}
          </div>
        )}

        {tab === "submit" ? (
          <Card>
            <CardHeader>
              <CardTitle>
                {lang === "hi" ? "अपनी समस्या बताएं" : "Tell Us What Needs Fixing"}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* One-Click Quick Issue Templates */}
              <div className="mb-4">
                <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1">
                  <Sparkles className="w-3.5 h-3.5 text-[#FF9933]" />
                  {lang === "hi" ? "त्वरित विकल्प (एक क्लिक में भरें)" : "Quick Fill Common Issues"}
                </p>
                <div className="flex flex-wrap gap-2">
                  {QUICK_TEMPLATES.map((tpl) => (
                    <button
                      key={tpl.en}
                      type="button"
                      onClick={() => {
                        setCatIdx(tpl.catIdx);
                        setTitle(tpl.title);
                      }}
                      className="px-3 py-1.5 rounded-full text-xs font-semibold bg-orange-50/80 text-orange-900 border border-orange-200 hover:bg-orange-100 transition-colors cursor-pointer"
                    >
                      {lang === "hi" ? tpl.hi : tpl.en}
                    </button>
                  ))}
                </div>
              </div>

              <form onSubmit={handleCreatePublic} className="flex flex-col gap-4">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">
                    {lang === "hi" ? "समस्या का प्रकार" : "What is the problem?"}
                  </label>
                  <select
                    value={catIdx}
                    onChange={(e) => setCatIdx(Number(e.target.value))}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm"
                  >
                    {CATEGORIES.map((c, idx) => (
                      <option key={c.value} value={idx}>
                        {lang === "hi" ? c.hiLabel : c.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-xs font-semibold text-slate-700">
                      {lang === "hi" ? "स्थान / वार्ड चुनें" : "Where is it located? (Ward)"}
                    </label>
                    <button
                      type="button"
                      onClick={handleDetectGps}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#138808] hover:underline cursor-pointer"
                    >
                      <MapPin className="w-3 h-3" />
                      {lang === "hi" ? "मेरी GPS लोकेशन जोड़ें" : "Attach My GPS"}
                    </button>
                  </div>
                  <select
                    value={wardId}
                    onChange={(e) => setWardId(Number(e.target.value))}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm"
                  >
                    {WARDS_LIST.map((w) => (
                      <option key={w.id} value={w.id}>
                        {w.label}
                      </option>
                    ))}
                  </select>
                  {gpsStatus && (
                    <p className="text-[11px] text-emerald-700 mt-1 font-medium">{gpsStatus}</p>
                  )}
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">
                    {lang === "hi" ? "संक्षिप्त शीर्षक" : "Short Title"}
                  </label>
                  <input
                    required
                    placeholder={
                      lang === "hi"
                        ? "जैसे: मुख्य सड़क पर पानी का पाइप लीक हो रहा है"
                        : "e.g., Water pipe leaking near main road"
                    }
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm"
                  />
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">
                    {lang === "hi" ? "विस्तृत विवरण" : "Describe the issue"}
                  </label>
                  <textarea
                    required
                    rows={3}
                    placeholder={
                      lang === "hi"
                        ? "आस-पास की पहचान लिखें ताकि टीम आसानी से पहुंच सके..."
                        : "Share landmark or details so our field team can find it easily..."
                    }
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm"
                  />
                </div>

                <Button type="submit" size="lg" disabled={submitting} className="w-full">
                  {submitting
                    ? lang === "hi"
                      ? "दर्ज हो रहा है..."
                      : "Submitting..."
                    : lang === "hi"
                      ? "शिकायत दर्ज करें"
                      : "Submit Grievance"}
                </Button>
              </form>
            </CardContent>
          </Card>
        ) : (
          <>
            {/* Search & Status Filter for Easy Tracking */}
            <div className="bg-white p-3.5 rounded-2xl border border-slate-200 shadow-xs flex flex-col gap-3">
              <div className="relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={
                    lang === "hi"
                      ? "ट्रैकिंग नंबर (GRV-...) या वार्ड से खोजें..."
                      : "Search by Tracking ID (GRV-...), keyword, or ward..."
                  }
                  className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-900"
                />
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {(["All", "Open", "In Progress", "Resolved"] as const).map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => setStatusFilter(st)}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-semibold cursor-pointer transition-colors ${
                      statusFilter === st
                        ? "bg-[#000080] text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-3">
                <label htmlFor="ticket-select" className="text-xs font-semibold text-slate-600 whitespace-nowrap pl-1">
                  {lang === "hi" ? "शिकायत चुनें:" : "Select Complaint:"}
                </label>
                <select
                  id="ticket-select"
                  value={current?.id ?? ""}
                  onChange={(e) => {
                    setSelectedId(Number(e.target.value));
                    setConfirmed(null);
                    setMessage(null);
                  }}
                  className="flex-1 px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-mono text-xs text-slate-900"
                >
                  {(filteredGrievances.length > 0 ? filteredGrievances : grievances).map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.complaint_number} · {g.ward_number} ({g.official_status})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {current ? (
              <>
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs text-indigo-600 font-semibold">
                        {current.complaint_number}
                      </span>
                      <Badge
                        variant={
                          current.official_status === "Resolved"
                            ? "success"
                            : current.official_status === "Escalated"
                              ? "critical"
                              : "warning"
                        }
                      >
                        {current.official_status}
                      </Badge>
                    </div>
                    <CardTitle className="mt-1">{current.title}</CardTitle>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-4">
                    <p className="text-sm text-slate-600">{current.description}</p>

                    {/* Plain-Language 4-Stage Progress Bar */}
                    <div className="grid grid-cols-4 gap-2 pt-2">
                      {stageLabels.map((label, i) => {
                        const active = i + 1 <= stageStep;
                        return (
                          <div key={label} className="flex flex-col gap-1.5">
                            <div
                              className={`h-2 rounded-full ${
                                active ? "bg-[#138808]" : "bg-slate-200"
                              }`}
                            />
                            <span
                              className={`text-[11px] font-medium text-center ${
                                active ? "text-slate-900" : "text-slate-400"
                              }`}
                            >
                              {label}
                            </span>
                          </div>
                        );
                      })}
                    </div>

                    <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                      <span>
                        {lang === "hi" ? "संबद्ध विभाग:" : "Assigned Wing:"}{" "}
                        <strong className="text-slate-900">{current.department_name}</strong>
                      </span>
                      <span className="inline-flex items-center gap-1 font-mono">
                        <Clock className="w-3.5 h-3.5" /> {current.sla_left_label}
                      </span>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>
                      {lang === "hi"
                        ? "क्या समस्या का समाधान हो गया?"
                        : "Was This Fixed on the Ground?"}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-4">
                    <p className="text-xs text-slate-600">
                      {lang === "hi"
                        ? "यदि काम पूरा नहीं हुआ है, तो 'अभी भी अधूरा है' चुनें — शिकायत स्वतः उच्च अधिकारी को भेज दी जाएगी।"
                        : "Help us keep city services honest. If you mark Still Unresolved, we automatically reopen and escalate it."}
                    </p>

                    {message && (
                      <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
                        {message}
                      </div>
                    )}

                    <div className="grid grid-cols-2 gap-3">
                      <button
                        type="button"
                        onClick={() => setConfirmed(true)}
                        className={`py-2.5 px-3 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition-all ${
                          confirmed === true
                            ? "bg-emerald-50 border-emerald-500 text-emerald-800"
                            : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        {lang === "hi" ? "हाँ, समाधान हो गया" : "Yes, Resolved"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmed(false)}
                        className={`py-2.5 px-3 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition-all ${
                          confirmed === false
                            ? "bg-rose-50 border-rose-500 text-rose-800"
                            : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        <AlertTriangle className="w-4 h-4" />
                        {lang === "hi" ? "अभी भी अधूरा है" : "Still Unresolved"}
                      </button>
                    </div>

                    <textarea
                      rows={2}
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                      placeholder={lang === "hi" ? "वैकल्पिक टिप्पणी..." : "Optional note..."}
                      className="w-full p-3 rounded-xl border border-slate-200 text-xs"
                    />

                    <Button
                      type="button"
                      disabled={confirmed === null || submitting}
                      onClick={handleSubmitFeedback}
                      className="w-full"
                    >
                      {submitting
                        ? lang === "hi"
                          ? "सहेजा जा रहा है..."
                          : "Saving..."
                        : lang === "hi"
                          ? "पुष्टि दर्ज करें"
                          : "Submit Confirmation"}
                    </Button>
                  </CardContent>
                </Card>
              </>
            ) : (
              <Card className="p-6 text-center text-sm text-slate-500">
                {lang === "hi" ? "शिकायतें लोड हो रही हैं..." : "Loading complaints..."}
              </Card>
            )}
          </>
        )}
      </main>
    </div>
  );
}

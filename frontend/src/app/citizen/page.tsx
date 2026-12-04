"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowLeft,
  BookOpenCheck,
  CheckCircle2,
  ClipboardPlus,
  Clock,
  FileUp,
  Languages,
  MapPin,
  MessageSquarePlus,
  Moon,
  Search,
  ShieldCheck,
  Sparkles,
  Star,
  Sun,
  X,
} from "lucide-react";
import { AshokaChakra, TirangaBar } from "@/components/ui/DeshbhaktiRibbon";
import { FloatingBackground } from "@/components/ui/FloatingBackground";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { publicApiFetch } from "@/lib/api";
import {
  Grievance,
  PublicCitizenGuidanceResponse,
  PublicOtpSendResponse,
  PublicOtpVerifyResponse,
} from "@/types/civicpredict";

const WARDS_LIST = [
  { id: 1, label: "Ward 07 · Chandrasekharpur", lat: 20.3235, lng: 85.8175 },
  { id: 2, label: "Ward 11 · Patia North", lat: 20.3533, lng: 85.8198 },
  { id: 3, label: "Ward 16 · Nayapalli", lat: 20.2982, lng: 85.8142 },
  { id: 4, label: "Ward 19 · Rasulgarh", lat: 20.2936, lng: 85.8647 },
  { id: 5, label: "Ward 24 · Saheed Nagar", lat: 20.2882, lng: 85.8453 },
  { id: 6, label: "Ward 38 · Unit-VI / Capital", lat: 20.2687, lng: 85.8236 },
  { id: 7, label: "Ward 42 · Khandagiri", lat: 20.2589, lng: 85.7831 },
];

interface BmcCategoryItem {
  bmcLabel: string;
  hiLabel: string;
  orLabel: string;
  subCategories: string[];
  mappedCategory: string;
  deptId: number;
}

const BMC_CATEGORIES: BmcCategoryItem[] = [
  {
    bmcLabel: "Street Light",
    hiLabel: "स्ट्रीट लाइट",
    orLabel: "ଷ୍ଟ୍ରିଟ୍ ଲାଇଟ୍",
    subCategories: [
      "Repairing of street tube light",
      "LED luminaire outage on pole",
      "Feeder pillar / timer fault",
      "New street light installation request",
    ],
    mappedCategory: "Street Lighting",
    deptId: 4,
  },
  {
    bmcLabel: "Waterlogging",
    hiLabel: "जलभराव / नाली",
    orLabel: "ଜଳବନ୍ଦୀ / ଡ୍ରେନ୍",
    subCategories: [
      "Stormwater culvert overflow",
      "Blocked roadside drain / desilting needed",
      "Broken open drain slab / manhole cover",
    ],
    mappedCategory: "Drainage",
    deptId: 3,
  },
  {
    bmcLabel: "FSSM (faecal sludge and septage management)",
    hiLabel: "सेप्टेज / सीवरेज प्रबंधन",
    orLabel: "ସେପ୍ଟେଜ୍ ଓ ସ୍ୱରେଜ୍",
    subCategories: [
      "Septic tank desludging request",
      "Sewerage overflow in residential lane",
      "Sewage line cross-contamination",
    ],
    mappedCategory: "Drainage",
    deptId: 3,
  },
  {
    bmcLabel: "Sewage line Encroachment",
    hiLabel: "सीवर लाइन अतिक्रमण",
    orLabel: "ସ୍ୱେରେଜ୍ ଜବରଦଖଲ",
    subCategories: [
      "Construction blocking stormwater/sewage drain",
      "Unauthorized footpath / drain cover encroachment",
    ],
    mappedCategory: "Encroachment",
    deptId: 5,
  },
  {
    bmcLabel: "Solid Waste Management",
    hiLabel: "ठोस अपशिष्ट प्रबंधन",
    orLabel: "କଠିନ ବର୍ଜ୍ୟବସ୍ତୁ ପରିଚାଳନା",
    subCategories: [
      "Door-to-door garbage collection missed",
      "Overflowing community dustbin / compactor",
      "Street sweeping / market waste clearance",
    ],
    mappedCategory: "Solid Waste",
    deptId: 2,
  },
  {
    bmcLabel: "Public Health-Bhubaneswar municipal corporation",
    hiLabel: "जन स्वास्थ्य एवं पेयजल",
    orLabel: "ଜନସ୍ୱାସ୍ଥ୍ୟ ଓ ପାନୀୟ ଜଳ",
    subCategories: [
      "Contaminated / foul-smelling drinking water",
      "Main water supply pipeline burst / leakage",
      "Mosquito fogging / sanitation drive request",
    ],
    mappedCategory: "Water Quality",
    deptId: 1,
  },
  {
    bmcLabel: "Essential Services",
    hiLabel: "आवश्यक नागरिक सेवाएं",
    orLabel: "ଅତ୍ୟାବଶ୍ୟକ ନାଗରିକ ସେବା",
    subCategories: [
      "Low household tap water pressure",
      "Broken potable water junction valve",
      "Deep pothole / road carriageway restoration",
    ],
    mappedCategory: "Water Pipeline",
    deptId: 1,
  },
  {
    bmcLabel: "Smart city related issues",
    hiLabel: "स्मार्ट सिटी एवं सड़कें",
    orLabel: "ସ୍ମାର୍ଟ ସିଟି ଓ ରାସ୍ତା",
    subCategories: [
      "Pothole / damaged bituminous road",
      "Smart signage / public WiFi outage",
      "Bus Stops - BQS maintenance",
    ],
    mappedCategory: "Road Repair",
    deptId: 3,
  },
  {
    bmcLabel: "Park Related Issues",
    hiLabel: "पार्क संबंधित समस्या",
    orLabel: "ପାର୍କ ସମ୍ବନ୍ଧୀୟ ସମସ୍ୟା",
    subCategories: [
      "Park lighting / pathway repair",
      "Garden waste & maintenance",
    ],
    mappedCategory: "Solid Waste",
    deptId: 2,
  },
  {
    bmcLabel: "ABC(Animal Birth Control) Program",
    hiLabel: "पशु नियंत्रण / आवारा पशु",
    orLabel: "ପଶୁ ନିୟନ୍ତ୍ରଣ (ABC)",
    subCategories: [
      "Stray Dog (Puppies / Adult Dog)",
      "Stray Cattle (Cow / Bull)",
      "ABC sterilization request",
    ],
    mappedCategory: "Solid Waste",
    deptId: 2,
  },
  {
    bmcLabel: "Community and Public toilet",
    hiLabel: "सामुदायिक एवं सार्वजनिक शौचालय",
    orLabel: "ସାର୍ବଜନୀନ ଶୌଚାଳୟ",
    subCategories: [
      "Public toilet water & sanitation maintenance",
      "Electrical / door repair in public toilet",
    ],
    mappedCategory: "Solid Waste",
    deptId: 2,
  },
  {
    bmcLabel: "Miscellaneous Grievance",
    hiLabel: "अन्य नागरिक शिकायत",
    orLabel: "ଅନ୍ୟାନ୍ୟ ଅଭିଯୋଗ",
    subCategories: [
      "Holding Tax Assessment / Online Citizen Services",
      "Deviation of Approved Plan / UAP",
      "General civic complaint",
    ],
    mappedCategory: "Encroachment",
    deptId: 5,
  },
];

export default function CitizenTrackerPage() {
  const [lang, setLang] = useState<"en" | "hi" | "or">("en");
  const tr = (en: string, hi: string, orText: string) =>
    lang === "hi" ? hi : lang === "or" ? orText : en;
  const [darkMode, setDarkMode] = useState(false);
  const [tab, setTab] = useState<"submit" | "track" | "suggestions">("submit");
  const [grievances, setGrievances] = useState<Grievance[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"All" | "Open" | "In Progress" | "Resolved">("All");
  const [confirmed, setConfirmed] = useState<boolean | null>(null);
  const [comment, setComment] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [submittedConfirmedValue, setSubmittedConfirmedValue] = useState<boolean | null>(null);
  const [websiteRating, setWebsiteRating] = useState<number>(0);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [ratingSubmitting, setRatingSubmitting] = useState(false);
  const [ratingSubmitted, setRatingSubmitted] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Bhubaneswar.Me 4-step wizard state
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [citizenName, setCitizenName] = useState("");
  const [citizenMobile, setCitizenMobile] = useState("");
  const [citizenEmail, setCitizenEmail] = useState("");
  const [grievanceType, setGrievanceType] = useState<"Complaint" | "Suggestion">("Complaint");
  const [catIdx, setCatIdx] = useState(0);
  const [subCategory, setSubCategory] = useState(BMC_CATEGORIES[0].subCategories[0]);
  const [description, setDescription] = useState("");
  const [attachmentName, setAttachmentName] = useState<string | null>(null);

  // Step 2: Area info
  const [wardId, setWardId] = useState(5);
  const [landmark, setLandmark] = useState("");
  const [gpsCoords, setGpsCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [gpsStatus, setGpsStatus] = useState<string | null>(null);
  const [lastSubmitted, setLastSubmitted] = useState<Grievance | null>(null);

  // RAG Citizen Guidance state
  const [ragLoading, setRagLoading] = useState(false);
  const [ragGuidance, setRagGuidance] = useState<PublicCitizenGuidanceResponse | null>(null);

  // OTP Verification Modal state
  const [sessionId, setSessionId] = useState("");
  const [otpChannel, setOtpChannel] = useState<"email" | "sms">("email");
  const [otpModalOpen, setOtpModalOpen] = useState(false);
  const [otpInput, setOtpInput] = useState("");
  const [otpVerified, setOtpVerified] = useState(false);
  const [verificationToken, setVerificationToken] = useState<string | null>(null);
  const [otpVerifiedContactKey, setOtpVerifiedContactKey] = useState("");
  const [otpBusy, setOtpBusy] = useState(false);
  const [otpError, setOtpError] = useState<string | null>(null);
  const [otpDestination, setOtpDestination] = useState<string | null>(null);
  const [resendCooldown, setResendCooldown] = useState(0);

  const selectedCategory = BMC_CATEGORIES[catIdx] ?? BMC_CATEGORIES[0];

  const loadPublicList = async () => {
    setErrorBanner(null);
    try {
      const items = await publicApiFetch<Grievance[]>("/grievances/public/track");
      setGrievances(items);
      if (items.length > 0 && selectedId === null) {
        setSelectedId(items[0].id);
      }
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to load public grievances.");
    }
  };

  useEffect(() => {
    void loadPublicList();
    try {
      const savedTheme = localStorage.getItem("cp_citizen_theme");
      if (savedTheme === "dark") setDarkMode(true);
      let sid = localStorage.getItem("cp_citizen_session_id");
      if (!sid) {
        sid = typeof crypto !== "undefined" && crypto.randomUUID ? crypto.randomUUID() : `sess-${Date.now()}`;
        localStorage.setItem("cp_citizen_session_id", sid);
      }
      setSessionId(sid);
    } catch {
      setSessionId(`sess-${Date.now()}`);
    }
  }, []);

  useEffect(() => {
    if (resendCooldown <= 0) return;
    const timer = setInterval(() => {
      setResendCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [resendCooldown]);

  useEffect(() => {
    setFeedbackSubmitted(false);
    setSubmittedConfirmedValue(null);
    setWebsiteRating(0);
    setHoverRating(0);
    setRatingSubmitted(false);
    setMessage(null);
  }, [selectedId]);

  const toggleDarkMode = () => {
    setDarkMode((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("cp_citizen_theme", next ? "dark" : "light");
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  };

  const handleCategoryChange = (newIdx: number) => {
    setCatIdx(newIdx);
    const nextCat = BMC_CATEGORIES[newIdx] ?? BMC_CATEGORIES[0];
    setSubCategory(nextCat.subCategories[0] || "General");
    setRagGuidance(null);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) {
      setAttachmentName(null);
      return;
    }
    const allowedExt = [".jpeg", ".jpg", ".png", ".pdf", ".doc", ".docx"];
    const lower = file.name.toLowerCase();
    if (!allowedExt.some((ext) => lower.endsWith(ext))) {
      setErrorBanner("Only jpeg, jpg, png, pdf, doc, docx files are allowed.");
      e.target.value = "";
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setErrorBanner("Attachment exceeds maximum size of 5 MB.");
      e.target.value = "";
      return;
    }
    setErrorBanner(null);
    setAttachmentName(file.name);
  };

  const handleFetchRagGuidance = async () => {
    setRagLoading(true);
    setErrorBanner(null);
    try {
      const res = await publicApiFetch<PublicCitizenGuidanceResponse>("/knowledge/public/citizen-guidance", {
        method: "POST",
        body: JSON.stringify({
          category: selectedCategory.bmcLabel,
          sub_category: subCategory,
          description: description.trim() || `${selectedCategory.bmcLabel}: ${subCategory}`,
        }),
      });
      setRagGuidance(res);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Unable to load RAG policy guidance.");
    } finally {
      setRagLoading(false);
    }
  };

  const contactKey = `${citizenName.trim()}|${citizenEmail.trim().toLowerCase()}|${citizenMobile.trim()}`;

  const sendOtp = async () => {
    setOtpBusy(true);
    setOtpError(null);
    setErrorBanner(null);
    const activeSessionId = sessionId || `sess-${Date.now()}`;
    if (!sessionId) setSessionId(activeSessionId);
    try {
      const res = await publicApiFetch<PublicOtpSendResponse>("/grievances/public/otp/send", {
        method: "POST",
        body: JSON.stringify({
          session_id: activeSessionId,
          full_name: citizenName.trim(),
          email: citizenEmail.trim(),
          mobile: citizenMobile.trim(),
          channel: otpChannel,
        }),
      });
      setOtpDestination(res.masked_destination);
      setResendCooldown(res.resend_cooldown_seconds || 60);
      setOtpModalOpen(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to send OTP.";
      if (otpModalOpen) {
        setOtpError(msg);
      } else {
        setErrorBanner(msg);
      }
    } finally {
      setOtpBusy(false);
    }
  };

  const handleVerifyOtp = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!/^\d{6}$/.test(otpInput.trim())) {
      setOtpError("Please enter the 6-digit OTP.");
      return;
    }
    setOtpBusy(true);
    setOtpError(null);
    try {
      const res = await publicApiFetch<PublicOtpVerifyResponse>("/grievances/public/otp/verify", {
        method: "POST",
        body: JSON.stringify({
          session_id: sessionId,
          mobile: citizenMobile.trim(),
          otp: otpInput.trim(),
        }),
      });
      if (res.verified && res.verification_token) {
        setOtpVerified(true);
        setVerificationToken(res.verification_token);
        setOtpVerifiedContactKey(contactKey);
        setOtpModalOpen(false);
        setOtpInput("");
        setStep(2);
      }
    } catch (err) {
      setOtpError(err instanceof Error ? err.message : "Invalid OTP.");
    } finally {
      setOtpBusy(false);
    }
  };

  const handleStep1Continue = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorBanner(null);
    if (citizenName.trim().length < 2) {
      setErrorBanner("Please enter your full name.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(citizenEmail.trim())) {
      setErrorBanner("Please enter a valid email address.");
      return;
    }
    if (!/^[6-9]\d{9}$/.test(citizenMobile.trim())) {
      setErrorBanner("Please enter a valid 10-digit Indian mobile number (starting with 6-9).");
      return;
    }
    if (description.trim().length < 5) {
      setErrorBanner("Please describe your complaint or suggestion (at least 5 characters).");
      return;
    }
    if (otpVerified && verificationToken && otpVerifiedContactKey === contactKey) {
      setStep(2);
      return;
    }
    await sendOtp();
  };

  const handleUseGps = () => {
    if (!navigator.geolocation) {
      setGpsStatus("GPS not supported in this browser.");
      return;
    }
    setGpsStatus("Detecting location...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setGpsCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        setGpsStatus(`GPS captured (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`);
      },
      () => setGpsStatus("Unable to read GPS; selected ward coordinates will be used.")
    );
  };

  const handleFinalSubmit = async () => {
    setSubmitting(true);
    setErrorBanner(null);
    const ward = WARDS_LIST.find((w) => w.id === wardId) ?? WARDS_LIST[0];
    const title = `[${grievanceType}] ${selectedCategory.bmcLabel} — ${subCategory}`.slice(0, 200);
    const fullDescription = [
      description.trim(),
      `Citizen: ${citizenName.trim()} (${citizenMobile.trim()}${citizenEmail.trim() ? `, ${citizenEmail.trim()}` : ""})`,
      landmark.trim() ? `Landmark: ${landmark.trim()}` : null,
      attachmentName ? `Attachment noted: ${attachmentName}` : null,
    ]
      .filter(Boolean)
      .join(" | ");

    try {
      if (!verificationToken || !sessionId) {
        setErrorBanner("OTP verification is required before submitting.");
        setStep(1);
        return;
      }
      const created = await publicApiFetch<Grievance>("/grievances/public/submit", {
        method: "POST",
        body: JSON.stringify({
          title,
          description: fullDescription,
          category: selectedCategory.mappedCategory,
          ward_id: ward.id,
          department_id: selectedCategory.deptId,
          location_label: landmark.trim() ? `${ward.label} (${landmark.trim()})` : ward.label,
          latitude: gpsCoords?.lat ?? ward.lat,
          longitude: gpsCoords?.lng ?? ward.lng,
          priority: grievanceType === "Suggestion" ? "Low" : "High",
          sla_window_hours: 24,
          session_id: sessionId,
          mobile: citizenMobile.trim(),
          email: citizenEmail.trim(),
          verification_token: verificationToken,
          notification_channel: otpChannel,
        }),
      });
      setLastSubmitted(created);
      setStep(4);
      setDescription("");
      setLandmark("");
      setAttachmentName(null);
      setOtpVerified(false);
      setVerificationToken(null);
      setOtpVerifiedContactKey("");
      await loadPublicList();
      setSelectedId(created.id);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to submit grievance.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitFeedback = async () => {
    if (!current || confirmed === null) return;
    const confirmedChoice = confirmed;
    setSubmitting(true);
    setMessage(null);
    setErrorBanner(null);
    try {
      await publicApiFetch(`/grievances/${current.id}/citizen-feedback`, {
        method: "POST",
        body: JSON.stringify({ confirmed_resolved: confirmedChoice, comment: comment.trim() || null }),
      });
      setMessage(
        confirmedChoice
          ? tr(
              "Resolution confirmed and saved.",
              "समाधान की पुष्टि सुरक्षित कर ली गई है।",
              "ସମାଧାନର ନିଶ୍ଚିତତା ସଂରକ୍ଷିତ ହୋଇଛି।"
            )
          : tr(
              "Reported as still unresolved — ticket has been reopened and escalated.",
              "असंतुष्ट के रूप में दर्ज — शिकायत पुनः खोल दी गई है।",
              "ଅସମାଧିତ ଭାବରେ ପଞ୍ଜୀକୃତ — ଅଭିଯୋଗ ପୁନଃ ଖୋଲାଯାଇ ଉପରିସ୍ଥ ଅଧିକାରୀଙ୍କୁ ପଠାଯାଇଛି।"
            )
      );
      setSubmittedConfirmedValue(confirmedChoice);
      setFeedbackSubmitted(true);
      setRatingSubmitted(false);
      setWebsiteRating(0);
      setComment("");
      await loadPublicList();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to submit citizen feedback.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitRating = async () => {
    if (!current || websiteRating < 1 || websiteRating > 5) return;
    setRatingSubmitting(true);
    setErrorBanner(null);
    try {
      await publicApiFetch(`/grievances/${current.id}/citizen-feedback`, {
        method: "POST",
        body: JSON.stringify({
          confirmed_resolved: submittedConfirmedValue ?? confirmed ?? true,
          comment: null,
          rating: websiteRating,
        }),
      });
      setRatingSubmitted(true);
      await loadPublicList();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to submit website rating.");
    } finally {
      setRatingSubmitting(false);
    }
  };

  const filteredGrievances = useMemo(() => {
    return grievances.filter((g) => {
      if (tab === "suggestions" && !g.title.startsWith("[Suggestion]")) return false;
      const matchesSearch =
        !searchQuery.trim() ||
        g.complaint_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
        g.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        g.ward_number.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus =
        statusFilter === "All"
          ? true
          : statusFilter === "Open"
            ? g.official_status === "Assigned" || g.official_status === "Pending" || g.official_status === "Escalated"
            : g.official_status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [grievances, searchQuery, statusFilter, tab]);

  const current = filteredGrievances.find((g) => g.id === selectedId) || filteredGrievances[0] || grievances[0];
  const stageStep =
    current?.official_status === "Resolved"
      ? 4
      : current?.official_status === "Escalated" || current?.official_status === "In Progress"
        ? 3
        : 2;

  const stageLabels =
    lang === "hi"
      ? ["दर्ज", "विभाग सौंपा", "कार्य प्रगति", "समाधान"]
      : lang === "or"
        ? ["ଦାଖଲ", "ବିଭାଗ ଆବଣ୍ଟନ", "କାର୍ଯ୍ୟ ଚାଲୁଅଛି", "ସମାଧାନ"]
        : ["Submitted", "Assigned", "In Progress", "Resolved"];

  return (
    <div
      className={`min-h-screen relative transition-colors duration-200 ${
        darkMode
          ? "bg-slate-950 text-slate-100"
          : "bg-gradient-to-br from-orange-50/40 via-slate-50 to-emerald-50/40 text-slate-900"
      }`}
    >
      <FloatingBackground variant={darkMode ? "dark" : "light"} />
      <TirangaBar className="h-1.5" />

      <header
        className={`relative z-10 backdrop-blur-md border-b px-4 sm:px-8 py-3.5 flex items-center justify-between transition-colors ${
          darkMode
            ? "bg-slate-900/95 border-slate-800"
            : "bg-white/95 border-slate-200/80"
        }`}
      >
        <div className="flex items-center gap-3">
          <div
            className={`w-9 h-9 rounded-full border flex items-center justify-center ${
              darkMode
                ? "bg-slate-800 border-slate-700"
                : "bg-gradient-to-br from-[#FF9933]/15 via-white to-[#138808]/15 border-slate-200"
            }`}
          >
            <AshokaChakra className="w-6 h-6" />
          </div>
          <div>
            <p className={`font-heading font-bold text-sm ${darkMode ? "text-slate-100" : "text-slate-900"}`}>
              Bhubaneswar Citizen Services · CivicPredict
            </p>
            <p className={`text-[11px] ${darkMode ? "text-slate-400" : "text-slate-500"}`}>
              {tr(
                "Bhubaneswar Municipal Corporation — Grievance Registration & SLA Tracking",
                "भुवनेश्वर नगर निगम — नागरिक शिकायत पोर्टल",
                "ଭୁବନେଶ୍ୱର ମହାନଗର ନିଗମ — ନାଗରିକ ଅଭିଯୋଗ ପୋର୍ଟାଲ୍"
              )}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleDarkMode}
            aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold cursor-pointer transition-colors ${
              darkMode
                ? "bg-slate-800 hover:bg-slate-700 text-amber-300 border border-slate-700"
                : "bg-slate-100 hover:bg-slate-200 text-slate-700"
            }`}
          >
            {darkMode ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            {darkMode ? "Light" : "Dark"}
          </button>
          <div
            className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-semibold ${
              darkMode
                ? "bg-slate-800 text-slate-200 border border-slate-700"
                : "bg-slate-100 text-slate-700"
            }`}
          >
            <Languages className="w-3.5 h-3.5 text-[#FF9933] ml-1" />
            {(
              [
                { code: "en", label: "EN" },
                { code: "hi", label: "हिंदी" },
                { code: "or", label: "ଓଡ଼ିଆ" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.code}
                type="button"
                onClick={() => setLang(opt.code)}
                className={`px-2 py-0.5 rounded-full cursor-pointer transition-colors ${
                  lang === opt.code
                    ? "bg-amber-400 text-slate-950 font-bold"
                    : darkMode
                      ? "text-slate-300 hover:text-white"
                      : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
          <Link
            href="/"
            className={`text-xs font-semibold inline-flex items-center gap-1 px-2 ${
              darkMode ? "text-indigo-400 hover:text-indigo-300" : "text-indigo-600 hover:text-indigo-700"
            }`}
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            {tr("Home", "मुख्य पृष्ठ", "ମୁଖ୍ୟ ପୃଷ୍ଠା")}
          </Link>
        </div>
      </header>

      <main
        className={`relative z-10 max-w-6xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6 ${
          darkMode
            ? "[&_div[class*='bg-white']]:bg-slate-900/95 [&_.bg-slate-50]:bg-slate-800/90 [&_.bg-slate-100]:bg-slate-800 [&_.text-light-on-surface]:text-slate-100 [&_.text-slate-900]:text-slate-100 [&_.text-slate-800]:text-slate-200 [&_.text-slate-700]:text-slate-200 [&_.text-slate-600]:text-slate-300 [&_.text-slate-500]:text-slate-400 [&_.text-rose-600]:text-rose-400 [&_.border-slate-200]:border-slate-700 [&_.border-slate-300]:border-slate-600 [&_.border-slate-100]:border-slate-800 [&_input]:bg-slate-800 [&_input]:text-slate-100 [&_input]:border-slate-600 [&_input::placeholder]:text-slate-400 [&_select]:bg-slate-800 [&_select]:text-slate-100 [&_select]:border-slate-600 [&_textarea]:bg-slate-800 [&_textarea]:text-slate-100 [&_textarea]:border-slate-600 [&_textarea::placeholder]:text-slate-400"
            : ""
        }`}
      >
        {/* Bhubaneswar.Me Left Navigation Sidebar */}
        <aside className="lg:col-span-3 flex flex-col gap-2">
          <Card className="overflow-hidden">
            <div className="px-4 py-3 bg-slate-100 border-b border-slate-200 font-semibold text-sm text-slate-800">
              Grievance
            </div>
            <div className={`flex flex-col divide-y text-xs font-semibold ${darkMode ? "divide-slate-800" : "divide-slate-100"}`}>
              <button
                type="button"
                onClick={() => setTab("submit")}
                className={`px-4 py-3 text-left flex items-center gap-2 cursor-pointer transition-colors ${
                  tab === "submit"
                    ? "bg-amber-400 text-slate-950"
                    : darkMode
                      ? "bg-slate-900 text-slate-100 hover:bg-slate-800"
                      : "bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <ClipboardPlus className="w-4 h-4" />
                {tr("Register Grievance", "शिकायत दर्ज करें", "ଅଭିଯୋଗ ପଞ୍ଜୀକରଣ")}
              </button>
              <button
                type="button"
                onClick={() => setTab("track")}
                className={`px-4 py-3 text-left flex items-center gap-2 cursor-pointer transition-colors ${
                  tab === "track"
                    ? "bg-amber-400 text-slate-950"
                    : darkMode
                      ? "bg-slate-900 text-slate-100 hover:bg-slate-800"
                      : "bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <Search className="w-4 h-4" />
                {tr("Track Complaint Status", "शिकायत स्थिति देखें", "ଅଭିଯୋଗ ସ୍ଥିତି ଦେଖନ୍ତୁ")}
              </button>
              <button
                type="button"
                onClick={() => setTab("suggestions")}
                className={`px-4 py-3 text-left flex items-center gap-2 cursor-pointer transition-colors ${
                  tab === "suggestions"
                    ? "bg-amber-400 text-slate-950"
                    : darkMode
                      ? "bg-slate-900 text-slate-100 hover:bg-slate-800"
                      : "bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <MessageSquarePlus className="w-4 h-4" />
                {tr("My Suggestions", "मेरे सुझाव", "ମୋର ପରାମର୍ଶ")}
              </button>
            </div>
          </Card>
        </aside>

        {/* Main Content Panel */}
        <section className="lg:col-span-9 flex flex-col gap-4">
          {errorBanner && (
            <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-900 text-xs font-semibold">
              {errorBanner}
            </div>
          )}

          {tab === "submit" ? (
            <div className="flex flex-col gap-3">
              <h1 className="text-xl font-bold text-slate-900">
                {tr("Register Grievance", "शिकायत दर्ज करें", "ଅଭିଯୋଗ ପଞ୍ଜୀକରଣ")}
              </h1>

              {/* Step 1: Grievance Information */}
              <Card>
                <button
                  type="button"
                  onClick={() => step !== 4 && setStep(1)}
                  className="w-full px-4 py-3 bg-slate-100 border-b border-slate-200 flex items-center justify-between text-left cursor-pointer"
                >
                  <span className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-amber-400 text-slate-950 inline-flex items-center justify-center text-xs font-bold">
                      1
                    </span>
                    Grievance Information
                  </span>
                  <span className="text-xs text-slate-500">{step > 1 ? "Completed" : "Active"}</span>
                </button>
                {step === 1 && (
                  <CardContent className="pt-4">
                    <form onSubmit={handleStep1Continue} className="flex flex-col gap-4 text-xs">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Name <span className="text-rose-600">*</span>
                          </label>
                          <input
                            required
                            value={citizenName}
                            onChange={(e) => setCitizenName(e.target.value)}
                            placeholder="Full Name"
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          />
                        </div>
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Mobile <span className="text-rose-600">*</span>
                            {otpVerified && otpVerifiedContactKey === contactKey && (
                              <span className="ml-2 inline-flex items-center gap-1 text-[11px] text-emerald-500 font-semibold">
                                <ShieldCheck className="w-3.5 h-3.5" /> Verified
                              </span>
                            )}
                          </label>
                          <input
                            required
                            value={citizenMobile}
                            onChange={(e) => {
                              setCitizenMobile(e.target.value);
                              if (otpVerified) {
                                setOtpVerified(false);
                                setVerificationToken(null);
                              }
                            }}
                            placeholder="10-digit Indian mobile (6-9...)"
                            maxLength={10}
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Email <span className="text-rose-600">*</span>
                          </label>
                          <input
                            required
                            type="email"
                            value={citizenEmail}
                            onChange={(e) => {
                              setCitizenEmail(e.target.value);
                              if (otpVerified) {
                                setOtpVerified(false);
                                setVerificationToken(null);
                              }
                            }}
                            placeholder="citizen@example.com"
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          />
                        </div>
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            OTP Delivery Channel <span className="text-rose-600">*</span>
                          </label>
                          <select
                            value={otpChannel}
                            onChange={(e) => setOtpChannel(e.target.value as "email" | "sms")}
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          >
                            <option value="email">Email OTP (Gmail SMTP)</option>
                            <option value="sms">SMS OTP (Mobile)</option>
                          </select>
                        </div>
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Select Grievance Type <span className="text-rose-600">*</span>
                          </label>
                          <select
                            value={grievanceType}
                            onChange={(e) => setGrievanceType(e.target.value as "Complaint" | "Suggestion")}
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          >
                            <option value="Complaint">Complaint</option>
                            <option value="Suggestion">Suggestion</option>
                          </select>
                        </div>
                      </div>

                      <div>
                        <label className="block font-semibold text-slate-700 mb-1">
                          Category <span className="text-rose-600">*</span>
                        </label>
                        <select
                          value={catIdx}
                          onChange={(e) => handleCategoryChange(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                        >
                          {BMC_CATEGORIES.map((c, idx) => (
                            <option key={c.bmcLabel} value={idx}>
                              {lang === "hi"
                                ? `${c.bmcLabel} (${c.hiLabel})`
                                : lang === "or"
                                  ? `${c.bmcLabel} (${c.orLabel})`
                                  : c.bmcLabel}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block font-semibold text-slate-700 mb-1">
                          Sub Category <span className="text-rose-600">*</span>
                        </label>
                        <select
                          value={subCategory}
                          onChange={(e) => {
                            setSubCategory(e.target.value);
                            setRagGuidance(null);
                          }}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                        >
                          {selectedCategory.subCategories.map((sub) => (
                            <option key={sub} value={sub}>
                              {sub}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-start">
                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Enter your Complaint / Suggestion <span className="text-rose-600">*</span>
                          </label>
                          <textarea
                            required
                            rows={3}
                            maxLength={500}
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            placeholder="Describe exact issue, pole/house number, and duration..."
                            className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                          />
                          <p className="text-[11px] font-semibold text-rose-600 mt-1">
                            {500 - description.length} characters left
                          </p>
                        </div>

                        <div>
                          <label className="block font-semibold text-slate-700 mb-1">
                            Upload complaint related image/document
                          </label>
                          <label className="flex items-center gap-2 px-3 py-2.5 rounded-lg border border-slate-300 bg-slate-50 hover:bg-slate-100 cursor-pointer text-xs">
                            <FileUp className="w-4 h-4 text-slate-600" />
                            <span className="truncate">{attachmentName || "Choose File"}</span>
                            <input
                              type="file"
                              accept=".jpeg,.jpg,.png,.pdf,.doc,.docx"
                              onChange={handleFileChange}
                              className="hidden"
                            />
                          </label>
                          <p className="text-[11px] text-rose-600 mt-1">
                            (jpeg, jpg, png, pdf, doc, docx file only and max size 5 MB)
                          </p>
                        </div>
                      </div>

                      {/* RAG Policy & SLA Guidance Integration */}
                      <div
                        className={`p-3 rounded-xl border flex flex-col gap-2 ${
                          darkMode
                            ? "border-indigo-500/40 bg-indigo-950/50"
                            : "border-indigo-200 bg-indigo-50/50"
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span
                            className={`font-semibold flex items-center gap-1.5 ${
                              darkMode ? "text-indigo-200" : "text-indigo-950"
                            }`}
                          >
                            <BookOpenCheck className={`w-4 h-4 ${darkMode ? "text-indigo-400" : "text-indigo-600"}`} />
                            CivicPredict RAG Policy &amp; SLA Guidance
                          </span>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => void handleFetchRagGuidance()}
                            disabled={ragLoading}
                            className={darkMode ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700" : ""}
                          >
                            <Sparkles className="w-3.5 h-3.5 mr-1" />
                            {ragLoading ? "Checking Policies..." : "Check SLA & Department"}
                          </Button>
                        </div>
                        {ragGuidance && (
                          <div
                            className={`text-xs rounded-lg p-2.5 border flex flex-col gap-1.5 ${
                              darkMode
                                ? "bg-slate-900/95 border-indigo-800/70 text-slate-200"
                                : "bg-white border-indigo-100 text-slate-700"
                            }`}
                          >
                            <div className={`font-semibold ${darkMode ? "text-indigo-300" : "text-indigo-900"}`}>
                              Auto-Routed Wing: {ragGuidance.suggested_department} ({ragGuidance.suggested_category})
                            </div>
                            <p className="whitespace-pre-wrap leading-relaxed">{ragGuidance.guidance_summary}</p>
                            {ragGuidance.citations.length > 0 && (
                              <div className={`text-[11px] ${darkMode ? "text-slate-400" : "text-slate-500"}`}>
                                Sources:{" "}
                                {ragGuidance.citations
                                  .map((c) => `${c.document_name}${c.page_number ? ` p.${c.page_number}` : ""}`)
                                  .join(", ")}
                              </div>
                            )}
                          </div>
                        )}
                      </div>

                      <div className="flex justify-center pt-1">
                        <Button
                          type="submit"
                          disabled={otpBusy}
                          className="bg-amber-400 hover:bg-amber-500 text-slate-950 font-bold px-6"
                        >
                          {otpBusy ? "Sending OTP..." : "Save & Continue >"}
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                )}
              </Card>

              {/* Step 2: Area Information */}
              <Card>
                <button
                  type="button"
                  onClick={() => step >= 2 && step !== 4 && setStep(2)}
                  className="w-full px-4 py-3 bg-slate-100 border-b border-slate-200 flex items-center justify-between text-left cursor-pointer"
                >
                  <span className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-slate-300 text-slate-800 inline-flex items-center justify-center text-xs font-bold">
                      2
                    </span>
                    Area Information
                  </span>
                  <span className="text-xs text-slate-500">{step > 2 ? "Completed" : step === 2 ? "Active" : "Pending"}</span>
                </button>
                {step === 2 && (
                  <CardContent className="pt-4 flex flex-col gap-4 text-xs">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <label className="block font-semibold text-slate-700 mb-1">
                          Bhubaneswar Ward <span className="text-rose-600">*</span>
                        </label>
                        <select
                          value={wardId}
                          onChange={(e) => setWardId(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                        >
                          {WARDS_LIST.map((w) => (
                            <option key={w.id} value={w.id}>
                              {w.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="block font-semibold text-slate-700 mb-1">Street / Landmark</label>
                        <input
                          value={landmark}
                          onChange={(e) => setLandmark(e.target.value)}
                          placeholder="e.g., Near Saheed Nagar Market"
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
                        />
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={handleUseGps}
                        className={darkMode ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700" : ""}
                      >
                        <MapPin className="w-3.5 h-3.5 mr-1 text-emerald-500" />
                        Use My GPS
                      </Button>
                      {gpsStatus && <span className="text-[11px] text-slate-600">{gpsStatus}</span>}
                    </div>
                    <div className="flex justify-center gap-3 pt-1">
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => setStep(1)}
                        className={darkMode ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700" : ""}
                      >
                        Back
                      </Button>
                      <Button
                        type="button"
                        onClick={() => setStep(3)}
                        className="bg-amber-400 hover:bg-amber-500 text-slate-950 font-bold px-6"
                      >
                        Save &amp; Continue &gt;
                      </Button>
                    </div>
                  </CardContent>
                )}
              </Card>

              {/* Step 3: Final Confirmation */}
              <Card>
                <div className="px-4 py-3 bg-slate-100 border-b border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-slate-300 text-slate-800 inline-flex items-center justify-center text-xs font-bold">
                      3
                    </span>
                    Final Confirmation
                  </span>
                  <span className="text-xs text-slate-500">{step === 4 ? "Completed" : step === 3 ? "Active" : "Pending"}</span>
                </div>
                {step === 3 && (
                  <CardContent className="pt-4 flex flex-col gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 grid grid-cols-1 sm:grid-cols-2 gap-2">
                      <div><strong>Name:</strong> {citizenName}</div>
                      <div><strong>Mobile:</strong> {citizenMobile}</div>
                      <div><strong>Type:</strong> {grievanceType}</div>
                      <div><strong>Category:</strong> {selectedCategory.bmcLabel}</div>
                      <div><strong>Sub Category:</strong> {subCategory}</div>
                      <div><strong>Ward:</strong> {WARDS_LIST.find((w) => w.id === wardId)?.label}</div>
                      <div className="sm:col-span-2"><strong>Description:</strong> {description}</div>
                    </div>
                    <div className="flex justify-center gap-3 pt-1">
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => setStep(2)}
                        className={darkMode ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700" : ""}
                      >
                        Back
                      </Button>
                      <Button
                        type="button"
                        disabled={submitting}
                        onClick={() => void handleFinalSubmit()}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-6"
                      >
                        {submitting ? "Submitting..." : "Confirm & Submit Grievance"}
                      </Button>
                    </div>
                  </CardContent>
                )}
              </Card>

              {/* Step 4: Finish */}
              <Card>
                <div className="px-4 py-3 bg-slate-100 border-b border-slate-200 flex items-center justify-between">
                  <span className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-slate-300 text-slate-800 inline-flex items-center justify-center text-xs font-bold">
                      4
                    </span>
                    Finish
                  </span>
                </div>
                {step === 4 && lastSubmitted && (
                  <CardContent className="pt-4 flex flex-col items-center text-center gap-3">
                    <CheckCircle2 className="w-10 h-10 text-emerald-600" />
                    <div className="text-base font-bold text-slate-900">
                      Grievance Registered Successfully!
                    </div>
                    <p className="text-xs text-slate-600">
                      Tracking Number:{" "}
                      <span className="font-mono font-bold text-indigo-700">{lastSubmitted.complaint_number}</span>
                      {" · "}Assigned Wing: <strong>{lastSubmitted.department_name}</strong>
                    </p>
                    {lastSubmitted.tracking_notification_detail && (
                      <div
                        className={`text-xs px-3 py-2 rounded-lg border ${
                          lastSubmitted.tracking_notification_sent
                            ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                            : "bg-amber-50 border-amber-200 text-amber-800"
                        }`}
                      >
                        {lastSubmitted.tracking_notification_detail}
                      </div>
                    )}
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        onClick={() => setTab("track")}
                        className="bg-amber-400 hover:bg-amber-500 text-slate-950 font-bold"
                      >
                        Track Complaint Status
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => {
                          setStep(1);
                          setLastSubmitted(null);
                        }}
                      >
                        Register Another
                      </Button>
                    </div>
                  </CardContent>
                )}
              </Card>
            </div>
          ) : (
            <>
              <div className="bg-white rounded-2xl border border-slate-200 p-3 flex flex-col gap-3 shadow-xs">
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder={tr(
                      "Search by tracking ID, ward, or issue...",
                      "ट्रैकिंग नंबर, क्षेत्र या विषय से खोजें...",
                      "ଟ୍ରାକିଂ ନମ୍ବର, ୱାର୍ଡ କିମ୍ବା ସମସ୍ୟା ଦ୍ୱାରା ଖୋଜନ୍ତୁ..."
                    )}
                    className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-900"
                  />
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(["All", "Open", "In Progress", "Resolved"] as const).map((st) => (
                    <button
                      key={st}
                      type="button"
                      onClick={() => setStatusFilter(st)}
                      className={`px-3 py-1 rounded-full text-[11px] font-semibold cursor-pointer transition-colors ${
                        statusFilter === st
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      {st}
                    </button>
                  ))}
                </div>

                <div className="flex items-center gap-3">
                  <label htmlFor="ticket-select" className="text-xs font-semibold text-slate-600 whitespace-nowrap pl-1">
                    {tr("Select Complaint:", "शिकायत चुनें:", "ଅଭିଯୋଗ ବାଛନ୍ତୁ:")}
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
                        <span className={`font-mono text-xs font-semibold ${darkMode ? "text-indigo-400" : "text-indigo-600"}`}>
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

                      <div className="grid grid-cols-4 gap-2 pt-2">
                        {stageLabels.map((label, i) => {
                          const active = i + 1 <= stageStep;
                          return (
                            <div key={label} className="flex flex-col gap-1.5">
                              <div
                                className={`h-2 rounded-full ${
                                  active ? "bg-[#138808]" : darkMode ? "bg-slate-700" : "bg-slate-200"
                                }`}
                              />
                              <span
                                className={`text-[11px] font-medium text-center ${
                                  active
                                    ? darkMode
                                      ? "text-slate-100"
                                      : "text-slate-900"
                                    : darkMode
                                      ? "text-slate-400"
                                      : "text-slate-400"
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
                          {tr("Assigned Wing:", "संबद्ध विभाग:", "ଦାୟିତ୍ୱପ୍ରାପ୍ତ ବିଭାଗ:")}{" "}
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
                        {tr(
                          "Was This Fixed on the Ground?",
                          "क्या समस्या का समाधान हो गया?",
                          "ସମସ୍ୟାର ସମାଧାନ ହୋଇଛି କି?"
                        )}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="flex flex-col gap-4">
                      <p className="text-xs text-slate-600">
                        {tr(
                          "Help us keep city services honest. If you mark Still Unresolved, we automatically reopen and escalate it.",
                          "यदि काम पूरा नहीं हुआ है, तो 'अभी भी अधूरा है' चुनें — शिकायत स्वतः उच्च अधिकारी को भेज दी जाएगी।",
                          "ଯଦି କାମ ସମ୍ପୂର୍ଣ୍ଣ ହୋଇନାହିଁ, ତେବେ 'ଏବେ ବି ଅସମାଧିତ' ବାଛନ୍ତୁ — ଅଭିଯୋଗ ସ୍ୱୟଂଚାଳିତ ଭାବରେ ଉପରିସ୍ଥ ଅଧିକାରୀଙ୍କ ନିକଟକୁ ପଠାଯିବ।"
                        )}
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
                              ? darkMode
                                ? "bg-emerald-950/70 border-emerald-500 text-emerald-300"
                                : "bg-emerald-50 border-emerald-500 text-emerald-800"
                              : darkMode
                                ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700"
                                : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <CheckCircle2 className="w-4 h-4" />
                          {tr("Yes, Resolved", "हाँ, समाधान हो गया", "ହଁ, ସମାଧାନ ହୋଇଛି")}
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmed(false)}
                          className={`py-2.5 px-3 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition-all ${
                            confirmed === false
                              ? darkMode
                                ? "bg-rose-950/70 border-rose-500 text-rose-300"
                                : "bg-rose-50 border-rose-500 text-rose-800"
                              : darkMode
                                ? "bg-slate-800 border-slate-600 text-slate-100 hover:bg-slate-700"
                                : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <AlertTriangle className="w-4 h-4" />
                          {tr("Still Unresolved", "अभी भी अधूरा है", "ଏବେ ବି ଅସମାଧିତ")}
                        </button>
                      </div>

                      <textarea
                        rows={2}
                        value={comment}
                        onChange={(e) => setComment(e.target.value)}
                        placeholder={tr("Optional note...", "वैकल्पिक टिप्पणी...", "ବୈକଳ୍ପିକ ମନ୍ତବ୍ୟ...")}
                        className="w-full p-3 rounded-xl border border-slate-200 text-xs"
                      />

                      <Button
                        type="button"
                        disabled={confirmed === null || submitting}
                        onClick={handleSubmitFeedback}
                        className="w-full"
                      >
                        {submitting
                          ? tr("Saving...", "सहेजा जा रहा है...", "ସଂରକ୍ଷଣ ହେଉଛି...")
                          : tr("Submit Confirmation", "पुष्टि दर्ज करें", "ନିଶ୍ଚିତତା ଦାଖଲ କରନ୍ତୁ")}
                      </Button>

                      {feedbackSubmitted && (
                        <div
                          className={`mt-1 p-4 rounded-xl border flex flex-col gap-3 ${
                            darkMode
                              ? "bg-slate-800/80 border-slate-700 text-slate-100"
                              : "bg-slate-50 border-slate-200 text-slate-900"
                          }`}
                        >
                          {!ratingSubmitted ? (
                            <>
                              <div className="flex items-center justify-between gap-2">
                                <span className="text-xs font-semibold">
                                  {tr(
                                    "Rate Your Experience on This Website",
                                    "इस वेबसाइट पर अपने अनुभव को रेट करें",
                                    "ଏହି ୱେବସାଇଟରେ ଆପଣଙ୍କ ଅଭିଜ୍ଞତାକୁ ରେଟିଂ ଦିଅନ୍ତୁ"
                                  )}
                                </span>
                                <span className="text-[11px] text-amber-500 font-semibold">
                                  {(hoverRating || websiteRating) > 0
                                    ? [
                                        "",
                                        tr("Poor", "खराब", "ଖରାପ"),
                                        tr("Fair", "सामान्य", "ସାଧାରଣ"),
                                        tr("Good", "अच्छा", "ଭଲ"),
                                        tr("Very Good", "बहुत अच्छा", "ବହୁତ ଭଲ"),
                                        tr("Excellent", "उत्कृष्ट", "ଅତି ଉତ୍ତମ"),
                                      ][hoverRating || websiteRating]
                                    : tr("Select 1–5 stars", "1–5 स्टार चुनें", "୧–୫ ତାରକା ବାଛନ୍ତୁ")}
                                </span>
                              </div>

                              <div
                                className="flex items-center justify-center gap-2 py-1"
                                onMouseLeave={() => setHoverRating(0)}
                              >
                                {[1, 2, 3, 4, 5].map((star) => {
                                  const active = star <= (hoverRating || websiteRating);
                                  return (
                                    <button
                                      key={star}
                                      type="button"
                                      aria-label={`Rate ${star} out of 5 stars`}
                                      onMouseEnter={() => setHoverRating(star)}
                                      onClick={() => setWebsiteRating(star)}
                                      className="p-1.5 rounded-lg transition-transform hover:scale-110 cursor-pointer focus:outline-none focus:ring-2 focus:ring-amber-400"
                                    >
                                      <Star
                                        className={`w-7 h-7 transition-colors ${
                                          active
                                            ? "fill-amber-400 text-amber-400"
                                            : darkMode
                                              ? "text-slate-500"
                                              : "text-slate-300"
                                        }`}
                                      />
                                    </button>
                                  );
                                })}
                              </div>

                              <Button
                                type="button"
                                disabled={websiteRating === 0 || ratingSubmitting}
                                onClick={() => void handleSubmitRating()}
                                className="w-full bg-amber-400 hover:bg-amber-500 text-slate-950 font-bold"
                              >
                                {ratingSubmitting
                                  ? tr("Submitting Rating...", "रेटिंग सहेजी जा रही है...", "ରେଟିଂ ଦାଖଲ ହେଉଛି...")
                                  : tr("Submit Rating", "रेटिंग सबमिट करें", "ରେଟିଂ ଦାଖଲ କରନ୍ତୁ")}
                              </Button>
                            </>
                          ) : (
                            <div className="flex flex-col items-center text-center gap-1.5 py-2">
                              <div className="flex items-center gap-1">
                                {[1, 2, 3, 4, 5].map((star) => (
                                  <Star
                                    key={star}
                                    className={`w-5 h-5 ${
                                      star <= websiteRating
                                        ? "fill-amber-400 text-amber-400"
                                        : darkMode
                                          ? "text-slate-600"
                                          : "text-slate-300"
                                    }`}
                                  />
                                ))}
                              </div>
                              <p
                                className={`text-sm font-bold ${
                                  darkMode ? "text-emerald-300" : "text-emerald-700"
                                }`}
                              >
                                {tr(
                                  "Thank you for your feedback!",
                                  "आपकी प्रतिक्रिया के लिए धन्यवाद!",
                                  "ଆପଣଙ୍କ ମତାମତ ପାଇଁ ଧନ୍ୟବାଦ!"
                                )}
                              </p>
                              <p className={`text-[11px] ${darkMode ? "text-slate-400" : "text-slate-500"}`}>
                                {tr(
                                  `You rated CivicPredict ${websiteRating}/5 stars.`,
                                  `आपने CivicPredict को ${websiteRating}/5 स्टार दिए।`,
                                  `ଆପଣ CivicPredict କୁ ${websiteRating}/5 ତାରକା ଦେଇଛନ୍ତି।`
                                )}
                              </p>
                            </div>
                          )}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </>
              ) : (
                <Card className="p-6 text-center text-sm text-slate-500">
                  {tr(
                    "No matching complaints found.",
                    "कोई शिकायत उपलब्ध नहीं है।",
                    "କୌଣସି ଅଭିଯୋଗ ମିଳିଲା ନାହିଁ।"
                  )}
                </Card>
              )}
            </>
          )}
        </section>
      </main>

      {/* Bhubaneswar.Me Style OTP Verification Modal */}
      {otpModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-xs px-4">
          <div
            className={`w-full max-w-md rounded-2xl border p-6 shadow-2xl relative ${
              darkMode
                ? "bg-slate-900 border-slate-700 text-slate-100"
                : "bg-white border-slate-200 text-slate-900"
            }`}
          >
            <button
              type="button"
              onClick={() => setOtpModalOpen(false)}
              aria-label="Close OTP dialog"
              className={`absolute right-4 top-4 p-1 rounded-lg cursor-pointer ${
                darkMode ? "text-slate-400 hover:text-slate-200" : "text-slate-400 hover:text-slate-700"
              }`}
            >
              <X className="w-4 h-4" />
            </button>

            <h2 className="text-center text-base font-semibold mb-2">
              {tr(
                "Enter the OTP sent to your email id/mobile",
                "अपने ईमेल / मोबाइल पर भेजा गया OTP दर्ज करें",
                "ଆପଣଙ୍କ ଇମେଲ୍ / ମୋବାଇଲକୁ ପଠାଯାଇଥିବା OTP ଦାଖଲ କରନ୍ତୁ"
              )}
            </h2>

            {otpDestination && (
              <p className={`text-center text-xs mb-4 ${darkMode ? "text-slate-400" : "text-slate-500"}`}>
                Sent via {otpChannel.toUpperCase()} to <strong className="font-mono">{otpDestination}</strong> (expires in 5 min)
              </p>
            )}

            {otpError && (
              <div
                className={`mb-3 rounded-lg border px-3 py-2 text-xs text-center font-semibold ${
                  darkMode
                    ? "bg-rose-950/60 border-rose-700 text-rose-300"
                    : "bg-rose-50 border-rose-200 text-rose-800"
                }`}
              >
                {otpError}
              </div>
            )}

            <form onSubmit={handleVerifyOtp} className="flex flex-col gap-4">
              <input
                type="text"
                inputMode="numeric"
                maxLength={6}
                autoFocus
                value={otpInput}
                onChange={(e) => setOtpInput(e.target.value.replace(/\D/g, ""))}
                placeholder={tr("Enter your OTP", "अपना OTP दर्ज करें", "ଆପଣଙ୍କ OTP ଦାଖଲ କରନ୍ତୁ")}
                className={`w-full px-4 py-2.5 rounded-lg border text-center font-mono text-base tracking-widest ${
                  darkMode
                    ? "bg-slate-800 border-slate-600 text-slate-100 placeholder:text-slate-400"
                    : "bg-white border-slate-300 text-slate-900 placeholder:text-slate-400"
                }`}
              />

              <div className="flex items-center justify-center gap-3">
                <Button
                  type="submit"
                  disabled={otpBusy}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold px-6"
                >
                  {otpBusy
                    ? tr("Verifying...", "सत्यापन...", "ଯାଞ୍ଚ ହେଉଛି...")
                    : tr("Validate", "सत्यापित करें", "ଯାଞ୍ଚ କରନ୍ତୁ")}
                </Button>
                <Button
                  type="button"
                  disabled={otpBusy || resendCooldown > 0}
                  onClick={() => void sendOtp()}
                  className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-semibold px-6"
                >
                  {resendCooldown > 0
                    ? `${tr("Resend", "पुनः भेजें", "ପୁନଃ ପଠାନ୍ତୁ")} (${resendCooldown}s)`
                    : tr("Resend", "पुनः भेजें", "ପୁନଃ ପଠାନ୍ତୁ")}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

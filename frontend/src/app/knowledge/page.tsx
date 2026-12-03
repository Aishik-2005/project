"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpenCheck,
  FileText,
  Info,
  Search,
  Send,
  ShieldCheck,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch, apiUpload } from "@/lib/api";
import {
  KnowledgeDocument,
  KnowledgeHealth,
  KnowledgeIngestResult,
  KnowledgeQueryResponse,
} from "@/types/civicpredict";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  response?: KnowledgeQueryResponse;
}

const SAMPLE_QUESTIONS = [
  "What is the applicable SLA for drainage and waterlogging complaints?",
  "Which department handles streetlight outages and what is the escalation path?",
  "What is the escalation procedure for unresolved high-priority complaints?",
  "Explain the recommended action for water quality contamination grievances.",
];

export default function KnowledgeAssistantPage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [health, setHealth] = useState<KnowledgeHealth | null>(null);
  const [question, setQuestion] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");
  const [docTypeFilter, setDocTypeFilter] = useState("");
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [queryBusy, setQueryBusy] = useState(false);
  const [queryError, setQueryError] = useState<string | null>(null);

  // Upload state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadDept, setUploadDept] = useState("General Municipal");
  const [uploadType, setUploadType] = useState("policy");
  const [uploadVersion, setUploadVersion] = useState("1.0");
  const [uploadVerification, setUploadVerification] = useState("verified");
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const loadKnowledgeState = useCallback(async () => {
    try {
      const [docs, healthData] = await Promise.all([
        apiFetch<KnowledgeDocument[]>("/knowledge/documents"),
        apiFetch<KnowledgeHealth>("/knowledge/health"),
      ]);
      setDocuments(docs);
      setHealth(healthData);
    } catch {
      // Handled gracefully in UI
    }
  }, []);

  useEffect(() => {
    void loadKnowledgeState();
  }, [loadKnowledgeState]);

  const handleQuery = async (promptText?: string) => {
    const activeQuestion = (promptText ?? question).trim();
    if (activeQuestion.length < 3) return;

    setQueryBusy(true);
    setQueryError(null);
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: "user", content: activeQuestion }]);
    if (!promptText) setQuestion("");

    try {
      const res = await apiFetch<KnowledgeQueryResponse>("/knowledge/query", {
        method: "POST",
        body: JSON.stringify({
          question: activeQuestion,
          department: departmentFilter || null,
          document_type: docTypeFilter || null,
          verified_only: verifiedOnly,
          top_k: 5,
          include_similar_grievances: true,
          conversation_history: history.slice(-6),
        }),
      });
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.answer, response: res },
      ]);
    } catch (err) {
      setQueryError(err instanceof Error ? err.message : "Knowledge query failed");
    } finally {
      setQueryBusy(false);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setUploadError("Please select a PDF, DOCX, or TXT file first.");
      return;
    }
    setUploadBusy(true);
    setUploadStatus(null);
    setUploadError(null);

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("department", uploadDept);
    formData.append("document_type", uploadType);
    formData.append("version", uploadVersion);
    formData.append("verification_status", uploadVerification);
    formData.append("source", "BMC Knowledge Upload");

    try {
      const result = await apiUpload<KnowledgeIngestResult>("/knowledge/ingest", formData);
      setUploadStatus(result.message);
      setSelectedFile(null);
      await loadKnowledgeState();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Document ingestion failed");
    } finally {
      setUploadBusy(false);
    }
  };

  const handleDeleteDocument = async (documentId: string) => {
    try {
      await apiFetch(`/knowledge/documents/${documentId}`, { method: "DELETE" });
      await loadKnowledgeState();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Failed to remove document");
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h1 className="text-headline-md font-bold text-light-on-surface flex items-center gap-2">
              <BookOpenCheck className="w-6 h-6 text-primary" />
              Municipal Knowledge Assistant (RAG)
            </h1>
            <p className="text-body-sm text-light-on-surface-variant">
              Evidence-grounded policy retrieval, SLA guideline interpretation, and advisory recommendations.
              ML predictions and deterministic escalations remain strictly independent.
            </p>
          </div>
          {health && (
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline">{health.indexed_documents} Docs</Badge>
              <Badge variant="outline">{health.faiss_vectors} Vectors</Badge>
              <Badge variant={health.gemini_configured ? "success" : "warning"}>
                {health.gemini_configured ? `Gemini: ${health.gemini_model}` : "Extractive Fallback Mode"}
              </Badge>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Left Column: Conversational Knowledge Assistant */}
          <div className="lg:col-span-8 flex flex-col gap-4">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-title-md flex items-center gap-2">
                  <Search className="w-4 h-4 text-primary" />
                  Policy &amp; SOP Retrieval Query
                </CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <select
                    aria-label="Department filter"
                    value={departmentFilter}
                    onChange={(e) => setDepartmentFilter(e.target.value)}
                    className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-3 text-xs"
                  >
                    <option value="">All Departments</option>
                    <option value="Water Supply & Sewerage">Water Supply &amp; Sewerage</option>
                    <option value="Drainage & Stormwater">Drainage &amp; Stormwater</option>
                    <option value="Street Lighting & Electrical">Street Lighting &amp; Electrical</option>
                    <option value="Sanitation & Solid Waste">Sanitation &amp; Solid Waste</option>
                    <option value="Public Works & Roads">Public Works &amp; Roads</option>
                    <option value="General Municipal">General Municipal</option>
                  </select>

                  <select
                    aria-label="Document type filter"
                    value={docTypeFilter}
                    onChange={(e) => setDocTypeFilter(e.target.value)}
                    className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-3 text-xs"
                  >
                    <option value="">All Document Types</option>
                    <option value="policy">Policy</option>
                    <option value="sla_guideline">SLA Guideline</option>
                    <option value="sop">Standard Operating Procedure</option>
                    <option value="escalation_protocol">Escalation Protocol</option>
                    <option value="department_charter">Department Charter</option>
                  </select>

                  <label className="flex items-center gap-2 text-xs text-light-on-surface px-2">
                    <input
                      type="checkbox"
                      checked={verifiedOnly}
                      onChange={(e) => setVerifiedOnly(e.target.checked)}
                    />
                    Verified policies only
                  </label>
                </div>

                {/* Conversation Thread */}
                <div className="min-h-[300px] max-h-[520px] overflow-y-auto rounded-lg border border-light-outline-variant bg-light-surface-container-low p-4 flex flex-col gap-4">
                  {messages.length === 0 ? (
                    <div className="flex flex-col items-center justify-center text-center py-8 gap-3">
                      <Info className="w-7 h-7 text-light-on-surface-variant" />
                      <div className="text-sm font-medium text-light-on-surface">
                        Ask a municipal policy, SLA, or escalation question
                      </div>
                      <p className="text-xs text-light-on-surface-variant max-w-md">
                        Answers are grounded strictly in indexed documents with page citations. Unsupported queries return an insufficient-evidence notice.
                      </p>
                      <div className="flex flex-wrap justify-center gap-2 mt-2">
                        {SAMPLE_QUESTIONS.map((sq) => (
                          <button
                            key={sq}
                            type="button"
                            onClick={() => void handleQuery(sq)}
                            className="text-xs px-3 py-1.5 rounded-full border border-light-outline-variant bg-light-surface hover:bg-light-surface-container text-left transition-colors"
                          >
                            {sq}
                          </button>
                        ))}
                      </div>
                    </div>
                  ) : (
                    messages.map((msg, idx) => (
                      <div
                        key={idx}
                        className={`flex flex-col gap-2 ${
                          msg.role === "user" ? "items-end" : "items-start"
                        }`}
                      >
                        <div
                          className={`max-w-[92%] rounded-lg px-3.5 py-2.5 text-sm ${
                            msg.role === "user"
                              ? "bg-primary text-white"
                              : "bg-light-surface border border-light-outline-variant text-light-on-surface"
                          }`}
                        >
                          <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>

                          {msg.response && (
                            <div className="mt-3 pt-3 border-t border-light-outline-variant flex flex-col gap-2.5 text-xs">
                              <div className="flex flex-wrap items-center gap-2">
                                <Badge variant={msg.response.insufficient_evidence ? "warning" : "success"}>
                                  {msg.response.insufficient_evidence ? "Insufficient Evidence" : "Evidence Grounded"}
                                </Badge>
                                <span className="font-mono text-light-on-surface-variant">
                                  Mode: {msg.response.generation_mode} · Retrieval: {msg.response.retrieval_latency_ms}ms
                                </span>
                              </div>

                              {msg.response.warning && (
                                <div className="flex items-center gap-1.5 text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">
                                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                                  <span>{msg.response.warning}</span>
                                </div>
                              )}

                              {msg.response.citations.length > 0 && (
                                <div className="flex flex-col gap-1.5">
                                  <span className="font-semibold text-light-on-surface-variant">
                                    Retrieved Citations ({msg.response.citations.length})
                                  </span>
                                  {msg.response.citations.map((cit, cIdx) => (
                                    <div
                                      key={`${cit.document_id}-${cIdx}`}
                                      className="p-2 rounded bg-light-surface-container-low border border-light-outline-variant"
                                    >
                                      <div className="flex flex-wrap justify-between gap-1 font-medium">
                                        <span>
                                          {cit.document_name}
                                          {cit.page_number ? ` · p.${cit.page_number}` : ""}
                                          {cit.section_title ? ` · ${cit.section_title}` : ""}
                                        </span>
                                        <span className="font-mono text-light-on-surface-variant">
                                          {cit.verification_status} · {(cit.similarity_score * 100).toFixed(0)}%
                                        </span>
                                      </div>
                                      <p className="text-light-on-surface-variant mt-1">{cit.excerpt}</p>
                                    </div>
                                  ))}
                                </div>
                              )}

                              {msg.response.similar_grievances.length > 0 && (
                                <div className="flex flex-col gap-1.5">
                                  <span className="font-semibold text-light-on-surface-variant">
                                    Similar Authorized Grievances
                                  </span>
                                  {msg.response.similar_grievances.map((sg) => (
                                    <div
                                      key={sg.grievance_id}
                                      className="p-2 rounded bg-light-surface-container-low border border-light-outline-variant"
                                    >
                                      <div className="flex justify-between font-mono font-semibold">
                                        <span>{sg.complaint_number} ({sg.category})</span>
                                        <span>{sg.official_status} · {(sg.similarity_score * 100).toFixed(0)}%</span>
                                      </div>
                                      <p className="mt-0.5">{sg.title}</p>
                                      {sg.resolution_summary && (
                                        <p className="text-light-on-surface-variant mt-0.5">
                                          Resolution: {sg.resolution_summary}
                                        </p>
                                      )}
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {queryError && (
                  <div className="p-2.5 rounded border border-critical/30 bg-critical/5 text-xs text-critical">
                    {queryError}
                  </div>
                )}

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void handleQuery();
                  }}
                  className="flex gap-2"
                >
                  <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="Ask about BMC SLA timelines, escalation protocols, or department SOPs..."
                    className="flex-1 h-10 rounded-md border border-light-outline-variant bg-light-surface px-3 text-sm"
                  />
                  <Button type="submit" disabled={queryBusy || question.trim().length < 3}>
                    <Send className="w-4 h-4 mr-1.5" />
                    {queryBusy ? "Searching..." : "Ask"}
                  </Button>
                </form>
              </CardContent>
            </Card>
          </div>

          {/* Right Column: Document Ingestion & Registry */}
          <div className="lg:col-span-4 flex flex-col gap-4">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-title-md flex items-center gap-2">
                  <UploadCloud className="w-4 h-4 text-primary" />
                  Ingest Policy Document
                </CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleUpload} className="flex flex-col gap-3 text-xs">
                  <input
                    type="file"
                    accept=".pdf,.docx,.txt"
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    className="block w-full text-xs file:mr-3 file:py-1.5 file:px-3 file:rounded file:border-0 file:bg-primary/10 file:text-primary"
                  />

                  <select
                    aria-label="Document department"
                    value={uploadDept}
                    onChange={(e) => setUploadDept(e.target.value)}
                    className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-2.5"
                  >
                    <option value="General Municipal">General Municipal</option>
                    <option value="Water Supply & Sewerage">Water Supply &amp; Sewerage</option>
                    <option value="Drainage & Stormwater">Drainage &amp; Stormwater</option>
                    <option value="Street Lighting & Electrical">Street Lighting &amp; Electrical</option>
                    <option value="Sanitation & Solid Waste">Sanitation &amp; Solid Waste</option>
                    <option value="Public Works & Roads">Public Works &amp; Roads</option>
                  </select>

                  <div className="grid grid-cols-2 gap-2">
                    <select
                      aria-label="Document type"
                      value={uploadType}
                      onChange={(e) => setUploadType(e.target.value)}
                      className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-2"
                    >
                      <option value="policy">Policy</option>
                      <option value="sla_guideline">SLA Guideline</option>
                      <option value="sop">SOP</option>
                      <option value="escalation_protocol">Escalation Protocol</option>
                      <option value="department_charter">Charter</option>
                    </select>

                    <select
                      aria-label="Verification status"
                      value={uploadVerification}
                      onChange={(e) => setUploadVerification(e.target.value)}
                      className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-2"
                    >
                      <option value="verified">Verified</option>
                      <option value="unverified">Unverified</option>
                      <option value="draft">Draft</option>
                    </select>
                  </div>

                  <input
                    type="text"
                    value={uploadVersion}
                    onChange={(e) => setUploadVersion(e.target.value)}
                    placeholder="Version (e.g., 1.0)"
                    className="h-9 rounded-md border border-light-outline-variant bg-light-surface px-2.5"
                  />

                  {uploadStatus && (
                    <div className="p-2 rounded bg-emerald-50 border border-emerald-200 text-emerald-800">
                      {uploadStatus}
                    </div>
                  )}
                  {uploadError && (
                    <div className="p-2 rounded bg-critical/5 border border-critical/30 text-critical">
                      {uploadError}
                    </div>
                  )}

                  <Button type="submit" disabled={uploadBusy}>
                    {uploadBusy ? "Indexing..." : "Upload & Index"}
                  </Button>
                </form>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-title-md flex items-center gap-2">
                  <FileText className="w-4 h-4 text-primary" />
                  Indexed Knowledge Base ({documents.length})
                </CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-2.5 max-h-[380px] overflow-y-auto">
                {documents.length === 0 ? (
                  <p className="text-xs text-light-on-surface-variant">
                    No municipal policy documents indexed yet. Upload a PDF, DOCX, or TXT file above.
                  </p>
                ) : (
                  documents.map((doc) => (
                    <div
                      key={doc.document_id}
                      className="p-2.5 rounded border border-light-outline-variant bg-light-surface-container-low text-xs flex flex-col gap-1"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-semibold text-light-on-surface break-all">
                          {doc.document_name}
                        </span>
                        <button
                          type="button"
                          onClick={() => void handleDeleteDocument(doc.document_id)}
                          title="Remove document"
                          className="text-light-on-surface-variant hover:text-critical shrink-0"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <div className="text-light-on-surface-variant">
                        {doc.department} · {doc.document_type} · v{doc.version}
                      </div>
                      <div className="flex items-center justify-between pt-1">
                        <span className="font-mono text-light-on-surface-variant">
                          {doc.page_count}p · {doc.chunk_count} chunks
                        </span>
                        <Badge variant={doc.verification_status === "verified" ? "success" : "warning"}>
                          <ShieldCheck className="w-3 h-3 mr-1" />
                          {doc.verification_status}
                        </Badge>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

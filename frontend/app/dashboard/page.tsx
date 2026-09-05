"use client";
import { useState, useRef } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import styles from "./page.module.css";

type AnalysisState = "idle" | "uploading" | "done" | "error";

interface QuickScore {
  overall_ats_score: number;
  summary: string;
  top_fixes: string[];
}

const analysisTools = [
  { icon: "analytics", label: "Score Report", href: "/score", desc: "Overall ATS score" },
  { icon: "person", label: "Resume Profile", href: "/profile", desc: "Structured extraction" },
  { icon: "list_alt", label: "Section Audit", href: "/sectionwise", desc: "Per-section grading" },
  { icon: "edit_note", label: "Bullet Critique", href: "/bullets", desc: "Rewrite every bullet" },
  { icon: "military_tech", label: "Role Scorer", href: "/role-score", desc: "Fit against a role" },
  { icon: "gavel", label: "JD Matcher", href: "/job-match", desc: "Match a job description" },
  { icon: "lightbulb", label: "Job Suggester", href: "/suggest", desc: "Discover your best fit" },
  { icon: "description", label: "Templates", href: "/templates", desc: "LaTeX template picks" },
];

export default function DashboardPage() {
  const [state, setState] = useState<AnalysisState>("idle");
  const [fileName, setFileName] = useState<string | null>(null);
  const [quickScore, setQuickScore] = useState<QuickScore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = async (file: File) => {
    if (!file.name.endsWith(".pdf")) {
      setError("Please upload a PDF file.");
      return;
    }
    setFileName(file.name);
    setState("uploading");
    setError(null);

    // Store file in sessionStorage for use on other pages
    const reader = new FileReader();
    reader.onload = () => {
      try {
        sessionStorage.setItem("resume_filename", file.name);
        // Store as base64 for other pages to use
        sessionStorage.setItem("resume_data", reader.result as string);
      } catch {}
    };
    reader.readAsDataURL(file);

    const form = new FormData();
    form.append("resume", file);

    try {
      const res = await fetch("http://localhost:8000/api/score", { method: "POST", body: form });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(detail.detail || `Server error ${res.status}`);
      }
      const data: QuickScore = await res.json();
      setQuickScore(data);
      setState("done");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Analysis failed";
      setError(msg);
      setState("error");
    }
  };

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  };

  const scoreColor = (s: number) =>
    s >= 75 ? "var(--color-success)" : s >= 50 ? "var(--color-warning)" : "var(--color-error)";

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>
          {/* Header */}
          <div className={styles.header}>
            <div>
              <span className="label-caps text-primary">Mission Control</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Dojo Floor</h1>
            </div>
          </div>

          {/* Upload Zone */}
          <div
            className={`upload-zone ${dragging ? "dragging" : ""} ${styles.uploadZone}`}
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf"
              onChange={onFileChange}
              style={{ display: "none" }}
            />
            {state === "idle" && (
              <>
                <img
                  src="/mascot.png"
                  alt="Sensei Red Panda"
                  style={{ width: 84, height: "auto", marginBottom: 12, filter: "drop-shadow(0 4px 6px rgba(0,0,0,0.06))" }}
                />
                <h3 style={{ marginBottom: 8 }}>Drop your resume here</h3>
                <p style={{ color: "var(--color-on-surface-muted)", fontSize: 14 }}>
                  PDF only · Drag & drop or click to browse
                </p>
              </>
            )}
            {state === "uploading" && (
              <>
                <img
                  src="/mascot.png"
                  alt="Sensei Red Panda"
                  style={{ width: 88, height: "auto", marginBottom: 12 }}
                />
                <div className="spinner" style={{ margin: "0 auto 16px" }} />
                <h3>Sensei is analyzing {fileName}…</h3>
                <p style={{ color: "var(--color-on-surface-muted)", fontSize: 14, marginTop: 8 }}>
                  Extracting profile facts and auditing bullet points
                </p>
              </>
            )}
            {state === "done" && (
              <>
                <img
                  src="/mascot-avatar.png"
                  alt="Sensei Red Panda"
                  style={{
                    width: 64,
                    height: 64,
                    borderRadius: "50%",
                    border: "2px solid var(--color-success)",
                    marginBottom: 12,
                    objectFit: "cover",
                  }}
                />
                <h3>{fileName}</h3>
                <p style={{ color: "var(--color-on-surface-muted)", fontSize: 14, marginTop: 8 }}>
                  Analysis complete · Click to upload a different resume
                </p>
              </>
            )}
            {state === "error" && (
              <>
                <span className="material-icons" style={{ fontSize: 48, color: "var(--color-error)", marginBottom: 12 }}>
                  error_outline
                </span>
                <h3>Upload failed</h3>
                <p style={{ color: "var(--color-error)", fontSize: 14, marginTop: 8 }}>{error}</p>
              </>
            )}
          </div>

          {/* Quick Score (after upload) */}
          {quickScore && (
            <div className={styles.scoreSection}>
              <div className={`card card-accent asanoha-bg ${styles.scoreOverview}`}>
                <div className={styles.scoreLeft}>
                  <span className="label-caps text-muted">ATS SCORE</span>
                  <div
                    className={styles.scoreBig}
                    style={{ color: scoreColor(quickScore.overall_ats_score) }}
                  >
                    {quickScore.overall_ats_score}
                    <span className={styles.scoreOutOf}>/100</span>
                  </div>
                  <p style={{ fontSize: 14, color: "var(--color-on-surface-muted)", marginTop: 8 }}>
                    {quickScore.summary}
                  </p>
                </div>
                <div className={styles.scoreRight}>
                  <span className="label-caps text-muted">Top Fixes</span>
                  <ol className={styles.fixList}>
                    {quickScore.top_fixes.slice(0, 5).map((fix, i) => (
                      <li key={i} className={styles.fixItem}>
                        <span className={styles.fixNum}>{i + 1}</span>
                        <span>{fix}</span>
                      </li>
                    ))}
                  </ol>
                </div>
              </div>
            </div>
          )}

          {/* Analysis Tools Grid */}
          <div className={styles.toolsSection}>
            <h2 style={{ fontSize: 22, marginBottom: "20px" }}>
              Analysis Tools
            </h2>
            <div className={styles.toolsGrid}>
              {analysisTools.map((tool) => (
                <Link key={tool.href} href={tool.href} className={`card ${styles.toolCard}`}>
                  <span className={`material-icons ${styles.toolIcon}`}>{tool.icon}</span>
                  <div>
                    <div className={styles.toolLabel}>{tool.label}</div>
                    <div className={styles.toolDesc}>{tool.desc}</div>
                  </div>
                  <span className="material-icons" style={{ fontSize: 16, color: "var(--color-on-surface-muted)", marginLeft: "auto" }}>
                    chevron_right
                  </span>
                </Link>
              ))}
            </div>
          </div>
        </main>
      </div>
    </>
  );
}


"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor } from "../lib/resume";
import styles from "./page.module.css";

interface JobSuggestion {
  role: string;
  fit_score: number;
  why_it_fits: string;
  fit_details?: string[];
  gap_areas?: string[];
}

interface SuggestData {
  strongest_role: string;
  suggestions: JobSuggestion[];
}

export default function SuggestPage() {
  const [data, setData] = useState<SuggestData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasResume, setHasResume] = useState(false);

  useEffect(() => {
    const stored = sessionStorage.getItem("resume_data");
    if (stored) {
      setHasResume(true);
      runAnalysis();
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  async function runAnalysis() {
    setLoading(true);
    setError(null);
    try {
      const file = await getStoredResumeFile();
      if (!file) { setHasResume(false); return; }
      const form = new FormData();
      form.append("resume", file);
      const res = await fetch("http://localhost:8000/api/suggest-jobs", { method: "POST", body: form });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Server error" }));
        throw new Error(detail.detail || `Error ${res.status}`);
      }
      const json: SuggestData = await res.json();
      setData(json);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  }

  const sorted = data
    ? [...data.suggestions].sort((a, b) => b.fit_score - a.fit_score)
    : [];

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>

          <div className={styles.header}>
            <div>
              <span className="label-caps text-primary">Career Intelligence</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Job Suggester</h1>
            </div>
          </div>

          {!hasResume && !loading && (
            <div className={`card ${styles.emptyState}`}>
              <img
                src="/mascot.png"
                alt="Sensei"
                style={{ width: 80, height: "auto", marginBottom: 16 }}
              />
              <h3>No resume on file</h3>
              <p style={{ marginTop: 8, marginBottom: 24 }}>
                Upload your resume on the Dojo Floor to unlock career intelligence.
              </p>
              <Link href="/dashboard" className="btn btn-primary">
                <span className="material-icons" style={{ fontSize: 18 }}>upload_file</span>
                Go to Dashboard
              </Link>
            </div>
          )}

          {loading && (
            <div className={styles.loadingState}>
              <img
                src="/mascot-avatar.png"
                alt="Sensei"
                style={{ width: 64, height: 64, borderRadius: "50%", border: "2px solid var(--color-primary)", marginBottom: 16 }}
              />
              <div className="spinner" style={{ width: 40, height: 40 }} />
              <p style={{ marginTop: 16, color: "var(--color-on-surface-muted)" }}>
                Sensei is mapping your career trajectory…
              </p>
            </div>
          )}

          {error && !loading && (
            <div className={`card ${styles.errorCard}`}>
              <span className="material-icons" style={{ color: "var(--color-error)", marginRight: 10, verticalAlign: "middle" }}>
                error_outline
              </span>
              <span style={{ color: "var(--color-error)" }}>{error}</span>
              <button className="btn btn-secondary btn-sm" onClick={runAnalysis} style={{ marginLeft: 16 }}>
                Retry
              </button>
            </div>
          )}

          {hasResume && !data && !loading && !error && (
            <div className={styles.triggerWrap}>
              <button className="btn btn-primary" onClick={runAnalysis}>
                <span className="material-icons" style={{ fontSize: 18 }}>lightbulb</span>
                Auto-Analyze My Fit
              </button>
            </div>
          )}

          {data && !loading && (
            <div className={styles.results}>
              <div className={styles.strongestRole}>
                <span className="label-caps" style={{ color: "var(--color-primary)", marginBottom: 8, display: "block" }}>
                  Your Strongest Role
                </span>
                <span className={`tag tag-primary ${styles.strongestTag}`}>
                  <span className="material-icons" style={{ fontSize: 16 }}>military_tech</span>
                  {data.strongest_role}
                </span>
              </div>

              <div className={styles.suggestionsGrid}>
                {sorted.map((s, idx) => (
                  <div
                    key={idx}
                    className={`card card-accent ${styles.suggestionCard}`}
                    style={{ animationDelay: `${idx * 60}ms` }}
                  >
                    <div className={styles.cardHeader}>
                      <h3 className={styles.roleName}>{s.role}</h3>
                      <div
                        className={`score-badge ${styles.fitScore}`}
                        style={{
                          color: scoreColor(s.fit_score),
                          borderColor: scoreColor(s.fit_score),
                          background:
                            s.fit_score >= 75 ? "var(--color-success-bg)"
                            : s.fit_score >= 50 ? "var(--color-warning-bg)"
                            : "var(--color-error-bg)",
                        }}
                      >
                        {s.fit_score}
                      </div>
                    </div>

                    <p className={styles.fitDesc}>{s.why_it_fits}</p>

                    {s.fit_details && s.fit_details.length > 0 && (
                      <div className={styles.fitDetailsSection}>
                        <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>Strengths</span>
                        <ul className={styles.fitDetailList}>
                          {s.fit_details.map((detail, i) => (
                            <li key={i} className={styles.fitDetailItem}>
                              <span className="material-icons" style={{ fontSize: 14, color: "var(--color-success)", flexShrink: 0 }}>
                                check_circle
                              </span>
                              {detail}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {s.gap_areas && s.gap_areas.length > 0 && (
                      <div className={styles.gapsSection}>
                        <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>Gaps to Close</span>
                        <ul className={styles.gapList}>
                          {s.gap_areas.map((gap, i) => (
                            <li key={i} className={styles.gapItem}>
                              <span className="material-icons" style={{ fontSize: 14, color: "var(--color-warning)", flexShrink: 0 }}>
                                warning
                              </span>
                              {gap}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <div className={styles.rerunWrap}>
                <button className="btn btn-secondary btn-sm" onClick={runAnalysis}>
                  <span className="material-icons" style={{ fontSize: 16 }}>refresh</span>
                  Re-Analyze
                </button>
              </div>
            </div>
          )}
        </main>
      </div>
    </>
  );
}


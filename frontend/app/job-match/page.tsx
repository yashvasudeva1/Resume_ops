"use client";
import { useState } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor } from "../lib/resume";
import styles from "./page.module.css";

interface JdScoreData {
  target_role?: string;
  overall_match_score: number;
  brutal_verdict: string;
  top_changes_required: string[];
  matched_requirements?: string[];
  missing_requirements?: string[];
}

export default function JobMatchPage() {
  const [jdText, setJdText] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<JdScoreData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hasResume, setHasResume] = useState<boolean | null>(null);

  const checkResume = () => {
    const stored = sessionStorage.getItem("resume_data");
    const has = !!stored;
    setHasResume(has);
    return has;
  };

  const handleAnalyze = async () => {
    if (!jdText.trim()) return;

    // Lazy-check resume existence
    if (hasResume === null) {
      const ok = checkResume();
      if (!ok) return;
    }

    setLoading(true);
    setError(null);
    setData(null);

    try {
      const file = await getStoredResumeFile();
      if (!file) {
        setHasResume(false);
        setLoading(false);
        return;
      }

      const form = new FormData();
      form.append("resume", file);
      form.append("job_description", jdText.trim());

      const res = await fetch("http://localhost:8000/api/jd-score", { method: "POST", body: form });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(detail.detail || `Server error ${res.status}`);
      }
      const json: JdScoreData = await res.json();
      setData(json);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  // No resume guard
  if (hasResume === false) {
    return (
      <>
        <Navbar />
        <div className="app-layout">
          <Sidebar />
          <main className={`app-content ${styles.main}`}>
            <div className={styles.emptyState}>
              <span className="material-icons" style={{ fontSize: 56, color: "var(--color-on-surface-muted)", marginBottom: 16 }}>
                upload_file
              </span>
              <h3 style={{ marginBottom: 8 }}>No resume uploaded</h3>
              <p style={{ color: "var(--color-on-surface-muted)", fontSize: 14, marginBottom: 24 }}>
                Upload your resume on the dashboard before matching against a job description.
              </p>
              <Link href="/dashboard" className="btn btn-primary">
                Go to Dashboard
              </Link>
            </div>
          </main>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>

          {/* ── Page Header ── */}
          <div className={styles.header}>
            <div>
              <span className="label-caps text-primary">Job Intelligence</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>JD Matcher</h1>
            </div>
          </div>

          {/* ── JD Input Card ── */}
          <div className={`card ${styles.jdCard}`}>
            <span className="label-caps text-muted" style={{ display: "block", marginBottom: 12 }}>
              Paste Job Description
            </span>
            <textarea
              className="textarea"
              style={{ minHeight: 220 }}
              placeholder="Paste the full job description here…"
              value={jdText}
              onChange={(e) => setJdText(e.target.value)}
              disabled={loading}
            />
            <button
              className="btn btn-primary"
              style={{ marginTop: 20 }}
              onClick={handleAnalyze}
              disabled={loading || !jdText.trim()}
            >
              {loading ? (
                <>
                  <div className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} />
                  Analyzing…
                </>
              ) : (
                <>
                  <span className="material-icons" style={{ fontSize: 18 }}>gavel</span>
                  Analyze Match
                </>
              )}
            </button>
          </div>

          {/* ── Error State ── */}
          {error && (
            <div className={`card ${styles.errorCard}`}>
              <span className="material-icons" style={{ color: "var(--color-error)", fontSize: 20, marginRight: 8 }}>
                error_outline
              </span>
              <span style={{ color: "var(--color-error)", fontSize: 14 }}>{error}</span>
            </div>
          )}

          {/* ── Loading State ── */}
          {loading && (
            <div className={styles.loadingBlock}>
              <div className="spinner" style={{ width: 36, height: 36, borderWidth: 3 }} />
              <p style={{ color: "var(--color-on-surface-muted)", marginTop: 16 }}>
                AI sensei is dissecting the JD…
              </p>
            </div>
          )}

          {/* ── Results ── */}
          {data && !loading && (
            <div className={`${styles.resultsWrap} animate-fadeInUp`}>

              {/* Match Score Header */}
              <div className={`card card-accent asanoha-bg ${styles.scoreHeader}`}>
                <div>
                  <span className="label-caps text-muted">Target Role</span>
                  <h2 style={{ fontSize: 22, marginTop: 4 }}>
                    {data.target_role || "Job Description Match"}
                  </h2>
                </div>
                <div className={styles.matchScore} style={{ color: scoreColor(data.overall_match_score) }}>
                  {data.overall_match_score}
                  <span className={styles.scoreOutOf}>/100</span>
                </div>
              </div>

              {/* Brutal Verdict */}
              <div className={styles.verdictBlock}>
                <span className="label-caps text-muted" style={{ display: "block", marginBottom: 10 }}>
                  Verdict
                </span>
                <p style={{ fontSize: 15, color: "var(--color-on-surface-variant)", lineHeight: 1.7 }}>
                  {data.brutal_verdict}
                </p>
              </div>

              {/* Top Changes Required */}
              {data.top_changes_required && data.top_changes_required.length > 0 && (
                <div className="card">
                  <span className="label-caps text-muted" style={{ display: "block", marginBottom: 14 }}>
                    Top Changes Required
                  </span>
                  <ol className={styles.changesList}>
                    {data.top_changes_required.map((change, i) => (
                      <li key={i} className={styles.changesItem}>
                        <span className={styles.changeNum}>{i + 1}</span>
                        <span style={{ fontSize: 14, color: "var(--color-on-surface-variant)", lineHeight: 1.5 }}>
                          {change}
                        </span>
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {/* Requirements Grid */}
              {((data.matched_requirements && data.matched_requirements.length > 0) ||
                (data.missing_requirements && data.missing_requirements.length > 0)) && (
                <div className={styles.reqGrid}>

                  {/* Matched Requirements */}
                  {data.matched_requirements && data.matched_requirements.length > 0 && (
                    <div className="card">
                      <span className="label-caps" style={{ display: "block", marginBottom: 14, color: "var(--color-success)" }}>
                        Matched Requirements
                      </span>
                      <ul className={styles.reqList}>
                        {data.matched_requirements.map((req, i) => (
                          <li key={i} className={styles.reqItem}>
                            <span className="material-icons" style={{ fontSize: 17, color: "var(--color-success)", flexShrink: 0 }}>
                              check_circle
                            </span>
                            <span style={{ fontSize: 13, color: "var(--color-on-surface-variant)" }}>{req}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Missing Requirements */}
                  {data.missing_requirements && data.missing_requirements.length > 0 && (
                    <div className="card">
                      <span className="label-caps" style={{ display: "block", marginBottom: 14, color: "var(--color-error)" }}>
                        Missing Requirements
                      </span>
                      <ul className={styles.reqList}>
                        {data.missing_requirements.map((req, i) => (
                          <li key={i} className={styles.reqItem}>
                            <span className="material-icons" style={{ fontSize: 17, color: "var(--color-error)", flexShrink: 0 }}>
                              cancel
                            </span>
                            <span style={{ fontSize: 13, color: "var(--color-on-surface-variant)" }}>{req}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                </div>
              )}

            </div>
          )}

        </main>
      </div>
    </>
  );
}


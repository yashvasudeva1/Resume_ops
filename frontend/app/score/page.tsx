"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor } from "../lib/resume";
import styles from "./page.module.css";

interface ScoreData {
  overall_ats_score: number;
  summary: string;
  top_fixes: string[];
}

export default function ScorePage() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<ScoreData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function run() {
      const file = await getStoredResumeFile();
      if (!file) {
        setError("no-resume");
        setLoading(false);
        return;
      }

      try {
        const form = new FormData();
        form.append("resume", file);
        const res = await fetch("http://localhost:8000/api/score", { method: "POST", body: form });
        if (!res.ok) {
          const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
          throw new Error(detail.detail || `Server error ${res.status}`);
        }
        const json: ScoreData = await res.json();
        setData(json);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Analysis failed";
        setError(msg);
      } finally {
        setLoading(false);
      }
    }
    run();
  }, []);

  // SVG derived values - viewBox 200×200, r=88
  const RADIUS = 88;
  const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
  const score = data?.overall_ats_score ?? 0;
  const dashLength = (score / 100) * CIRCUMFERENCE;

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>

          {/* Page Header */}
          <div className={styles.header}>
            <span className="label-caps text-primary">Performance Report</span>
            <h1 style={{ fontSize: 32, marginTop: 8 }}>Score Report</h1>
          </div>

          {/* Loading State */}
          {loading && (
            <div className={styles.stateBox}>
              <img
                src="/mascot-avatar.png"
                alt="Sensei"
                style={{ width: 64, height: 64, borderRadius: "50%", border: "2px solid var(--color-primary)", marginBottom: 16 }}
              />
              <div className="spinner" />
              <p style={{ marginTop: 16, color: "var(--color-on-surface-muted)" }}>
                Sensei is grading your resume…
              </p>
            </div>
          )}

          {/* No Resume State */}
          {!loading && error === "no-resume" && (
            <div className={`card card-accent ${styles.stateBox}`}>
              <img
                src="/mascot.png"
                alt="Sensei"
                style={{ width: 80, height: "auto", marginBottom: 16 }}
              />
              <h3 style={{ marginBottom: 12 }}>No Resume Uploaded</h3>
              <p style={{ color: "var(--color-on-surface-muted)", marginBottom: 24 }}>
                Head to the Dojo Floor to upload your resume before viewing your score.
              </p>
              <Link href="/dashboard" className="btn btn-primary">
                GO TO DASHBOARD
                <span className="material-icons" style={{ fontSize: 16 }}>
                  arrow_forward
                </span>
              </Link>
            </div>
          )}

          {/* Generic Error State */}
          {!loading && error && error !== "no-resume" && (
            <div className={`card ${styles.stateBox}`}>
              <span
                className="material-icons"
                style={{ fontSize: 48, color: "var(--color-error)", marginBottom: 16 }}
              >
                error_outline
              </span>
              <h3 style={{ marginBottom: 8 }}>Analysis Failed</h3>
              <p style={{ color: "var(--color-error)", fontSize: 14 }}>{error}</p>
            </div>
          )}

          {/* Score Report */}
          {!loading && data && (
            <div className={styles.reportWrap}>

              {/* Score Circle Hero Card */}
              <div className={`card card-accent asanoha-bg ${styles.scoreHeroCard}`}>
                <div className={styles.scoreCircleWrap}>
                  <div className={styles.scoreCircle}>
                    <svg viewBox="0 0 200 200" className={styles.scoreSvg}>
                      {/* Track ring */}
                      <circle
                        cx="100"
                        cy="100"
                        r={RADIUS}
                        fill="none"
                        stroke="var(--color-surface-container)"
                        strokeWidth="12"
                      />
                      {/* Progress arc */}
                      <circle
                        cx="100"
                        cy="100"
                        r={RADIUS}
                        fill="none"
                        stroke={scoreColor(score)}
                        strokeWidth="12"
                        strokeLinecap="round"
                        strokeDasharray={`${dashLength} ${CIRCUMFERENCE}`}
                        transform="rotate(-90 100 100)"
                        style={{ transition: "stroke-dasharray 1s cubic-bezier(0.16,1,0.3,1)" }}
                      />
                    </svg>
                    <div className={styles.scoreOverlay}>
                      <span
                        className={styles.scoreBig}
                        style={{ color: scoreColor(score) }}
                      >
                        {score}
                      </span>
                      <span className={styles.scoreOutOf}>/100</span>
                    </div>
                  </div>
                  <span className="label-caps text-muted" style={{ marginTop: 16 }}>
                    ATS SCORE
                  </span>
                </div>

                {/* Summary text column */}
                <div className={styles.scoreMeta}>
                  <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
                    <img
                      src="/mascot-avatar.png"
                      alt="Sensei Avatar"
                      style={{ width: 28, height: 28, borderRadius: "50%", border: "1.5px solid var(--color-primary)" }}
                    />
                    <span className="label-caps text-muted">Sensei's Verdict</span>
                  </div>
                  <p className={styles.summaryText}>{data.summary}</p>
                </div>
              </div>

              {/* Top Fixes Card */}
              <div className={`card ${styles.fixesCard}`}>
                <div className={styles.fixesHeader}>
                  <span
                    className="material-icons"
                    style={{ color: "var(--color-primary)", fontSize: 22 }}
                  >
                    build
                  </span>
                  <h2 style={{ fontSize: 20 }}>Top Fixes</h2>
                </div>
                <hr className="divider" />
                <ol className={styles.fixList}>
                  {data.top_fixes.map((fix, i) => (
                    <li key={i} className={styles.fixItem}>
                      <span className={styles.fixNum}>{i + 1}</span>
                      <span>{fix}</span>
                    </li>
                  ))}
                </ol>
              </div>

            </div>
          )}
        </main>
      </div>
    </>
  );
}


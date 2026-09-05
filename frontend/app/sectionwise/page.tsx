"use client";
import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor, scoreClass } from "../lib/resume";
import styles from "./page.module.css";

interface SectionFeedback {
  section_name: string;
  quality_score: number;
  weaknesses: string[];
  suggestions?: string[];
}

interface SectionwiseData {
  detected_sections: string[];
  section_feedback: SectionFeedback[];
}

type PageState = "loading" | "done" | "error" | "no-file";

export default function SectionwisePage() {
  const [state, setState] = useState<PageState>("loading");
  const [data, setData] = useState<SectionwiseData | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    async function run() {
      const file = await getStoredResumeFile();
      if (!file) {
        setState("no-file");
        return;
      }

      const form = new FormData();
      form.append("resume", file);

      try {
        const res = await fetch("http://localhost:8000/api/sectionwise", { method: "POST", body: form });
        if (!res.ok) {
          const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
          throw new Error(detail.detail || `Server error ${res.status}`);
        }
        const json: SectionwiseData = await res.json();
        setData(json);
        setState("done");
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Analysis failed";
        setErrorMsg(msg);
        setState("error");
      }
    }

    run();
  }, []);

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>

          {/* Page Header */}
          <div className={styles.header}>
            <div>
              <span className="label-caps text-primary">Section Intelligence</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Section Audit</h1>
            </div>
          </div>

          {/* Loading */}
          {state === "loading" && (
            <div className={styles.stateBox}>
              <div className="spinner" style={{ width: 36, height: 36 }} />
              <p style={{ marginTop: 16, color: "var(--color-on-surface-muted)" }}>
                Analyzing each section of your resume…
              </p>
            </div>
          )}

          {/* No File */}
          {state === "no-file" && (
            <div className={styles.stateBox}>
              <span
                className="material-icons"
                style={{ fontSize: 48, color: "var(--color-on-surface-muted)", marginBottom: 12 }}
              >
                upload_file
              </span>
              <h3>No resume uploaded</h3>
              <p style={{ color: "var(--color-on-surface-muted)", marginTop: 8, fontSize: 14 }}>
                Please upload your PDF on the{" "}
                <a href="/dashboard" style={{ color: "var(--color-primary)" }}>
                  Dojo Floor
                </a>{" "}
                first.
              </p>
            </div>
          )}

          {/* Error */}
          {state === "error" && (
            <div className={styles.stateBox}>
              <span
                className="material-icons"
                style={{ fontSize: 48, color: "var(--color-error)", marginBottom: 12 }}
              >
                error_outline
              </span>
              <h3>Analysis failed</h3>
              <p style={{ color: "var(--color-error)", marginTop: 8, fontSize: 14 }}>{errorMsg}</p>
            </div>
          )}

          {/* Results */}
          {state === "done" && data && (
            <div className={styles.results}>

              {/* Detected Sections Chips */}
              {data.detected_sections.length > 0 && (
                <div className={styles.chipsSection}>
                  <span className="label-caps text-muted" style={{ marginBottom: 10, display: "block" }}>
                    Detected Sections
                  </span>
                  <div className={styles.chipsRow}>
                    {data.detected_sections.map((sec) => (
                      <span key={sec} className="tag tag-primary">
                        {sec}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Section Cards */}
              <div className={styles.cardStack}>
                {data.section_feedback.map((section, idx) => {
                  const color = scoreColor(section.quality_score);
                  const cls = scoreClass(section.quality_score);
                  return (
                    <div
                      key={idx}
                      className={`card ${styles.sectionCard}`}
                      style={{ borderLeftColor: color }}
                    >
                      {/* Score Header */}
                      <div className={styles.scoreHeader}>
                        <h3 className={styles.sectionName}>{section.section_name}</h3>
                        <span className={`score-badge ${cls} ${styles.scoreBadge}`}>
                          {section.quality_score}
                        </span>
                      </div>

                      {/* Progress Bar */}
                      <div className={styles.progressWrapper}>
                        <div className="progress-bar" style={{ marginTop: 10 }}>
                          <div
                            className="progress-bar-fill"
                            style={{
                              width: `${section.quality_score}%`,
                              background: color,
                            }}
                          />
                        </div>
                        <span className={styles.progressLabel} style={{ color }}>
                          {section.quality_score}/100
                        </span>
                      </div>

                      <hr className="divider" style={{ margin: "16px 0" }} />

                      {/* Weaknesses */}
                      {section.weaknesses.length > 0 && (
                        <div className={styles.feedbackBlock}>
                          <span className="label-caps text-muted" style={{ marginBottom: 8, display: "block" }}>
                            Weaknesses
                          </span>
                          <ul className={styles.weaknessList}>
                            {section.weaknesses.map((w, i) => (
                              <li key={i} className={styles.weaknessItem}>
                                <span
                                  className="material-icons"
                                  style={{ fontSize: 18, color: "var(--color-error)", flexShrink: 0 }}
                                >
                                  close
                                </span>
                                <span>{w}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Suggestions */}
                      {section.suggestions && section.suggestions.length > 0 && (
                        <div className={styles.feedbackBlock} style={{ marginTop: 14 }}>
                          <span className="label-caps text-muted" style={{ marginBottom: 8, display: "block" }}>
                            Suggestions
                          </span>
                          <ul className={styles.weaknessList}>
                            {section.suggestions.map((s, i) => (
                              <li key={i} className={styles.weaknessItem}>
                                <span
                                  className="material-icons"
                                  style={{ fontSize: 18, color: "var(--color-warning)", flexShrink: 0 }}
                                >
                                  lightbulb
                                </span>
                                <span>{s}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </main>
      </div>
    </>
  );
}


"use client";
import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor, scoreClass } from "../lib/resume";
import styles from "./page.module.css";

interface Bullet {
  original: string;
  score: number;
  diagnosis: string;
  rewrite: string;
}

interface BulletsData {
  bullets: Bullet[];
}

type PageState = "loading" | "done" | "error" | "no-file";

export default function BulletsPage() {
  const [state, setState] = useState<PageState>("loading");
  const [data, setData] = useState<BulletsData | null>(null);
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
        const res = await fetch("http://localhost:8000/api/bullets", { method: "POST", body: form });
        if (!res.ok) {
          const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
          throw new Error(detail.detail || `Server error ${res.status}`);
        }
        const json: BulletsData = await res.json();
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
              <span className="label-caps text-primary">Precision Analysis</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Bullet Critique</h1>
            </div>
          </div>

          {/* Loading */}
          {state === "loading" && (
            <div className={styles.stateBox}>
              <div className="spinner" style={{ width: 36, height: 36 }} />
              <p style={{ marginTop: 16, color: "var(--color-on-surface-muted)" }}>
                Dissecting every bullet point…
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

              {/* Summary stat */}
              <div className={styles.summaryBar}>
                <span className="material-icons" style={{ fontSize: 20, color: "var(--color-primary)" }}>
                  edit_note
                </span>
                <span className="label-caps" style={{ color: "var(--color-on-surface-variant)" }}>
                  {data.bullets.length} bullet{data.bullets.length !== 1 ? "s" : ""} analyzed
                </span>
              </div>

              {/* Bullet Cards */}
              <div className={styles.cardStack}>
                {data.bullets.map((bullet, idx) => {
                  const color = scoreColor(bullet.score);
                  const cls = scoreClass(bullet.score);
                  return (
                    <div
                      key={idx}
                      className={`card ${styles.bulletCard}`}
                      style={{ borderLeftColor: color }}
                    >
                      {/* Score + preview header */}
                      <div className={styles.scoreHeader}>
                        <span className={`score-badge ${cls} ${styles.scoreBadge}`}>
                          {bullet.score}
                        </span>
                        <p className={styles.bulletPreview}>
                          {bullet.original.length > 120
                            ? bullet.original.slice(0, 120) + "…"
                            : bullet.original}
                        </p>
                      </div>

                      <hr className="divider" style={{ margin: "14px 0" }} />

                      {/* Original */}
                      <div className={styles.section}>
                        <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>
                          Original
                        </span>
                        <div className={styles.originalBox}>{bullet.original}</div>
                      </div>

                      {/* Diagnosis */}
                      <div className={styles.section}>
                        <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>
                          Diagnosis
                        </span>
                        <p className={`${styles.diagnosisText} text-warning`}>{bullet.diagnosis}</p>
                      </div>

                      <hr className="divider" style={{ margin: "14px 0" }} />

                      {/* Rewrite */}
                      <div className={styles.section}>
                        <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>
                          Rewrite
                        </span>
                        <div className={styles.rewriteBox}>{bullet.rewrite}</div>
                      </div>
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


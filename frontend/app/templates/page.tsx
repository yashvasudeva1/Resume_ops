"use client";
import { useState, useEffect } from "react";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile } from "../lib/resume";
import styles from "./page.module.css";

interface Template {
  id: string;
  name: string;
  ats_safe: boolean;
  audience: string;
  description?: string;
}

interface RecommendedTemplate extends Template {
  rank: number;
  reason?: string;
}

export default function TemplatesPage() {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedResume, setSelectedResume] = useState(false);

  const [recommendations, setRecommendations] = useState<RecommendedTemplate[]>([]);
  const [recLoading, setRecLoading] = useState(false);
  const [recError, setRecError] = useState<string | null>(null);

  useEffect(() => {
    setSelectedResume(!!sessionStorage.getItem("resume_data"));

    async function loadTemplates() {
      try {
        const res = await fetch("http://localhost:8000/api/templates");
        if (!res.ok) throw new Error(`Server error ${res.status}`);
        const json: { templates: Template[] } = await res.json();
        setTemplates(json.templates || []);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Failed to load templates");
      } finally {
        setLoading(false);
      }
    }
    loadTemplates();
  }, []);

  async function getRecommendations() {
    setRecLoading(true);
    setRecError(null);
    try {
      const file = await getStoredResumeFile();
      if (!file) {
        setRecError("Resume not found. Please upload from the Dashboard.");
        return;
      }
      const form = new FormData();
      form.append("resume", file);
      const res = await fetch("http://localhost:8000/api/templates/recommend", { method: "POST", body: form });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Server error" }));
        throw new Error(detail.detail || `Error ${res.status}`);
      }
      const json = await res.json();
      setRecommendations(json.recommendations || []);
    } catch (err: unknown) {
      setRecError(err instanceof Error ? err.message : "Recommendation failed");
    } finally {
      setRecLoading(false);
    }
  }

  return (
    <>
      <Navbar />
      <div className="app-layout">
        <Sidebar />
        <main className={`app-content ${styles.main}`}>

          <div className={styles.header}>
            <div>
              <span className="label-caps text-primary">Template Arsenal</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Templates</h1>
              <p style={{ marginTop: 10, maxWidth: 520 }}>
                Choose a LaTeX template engineered for your target role and ATS systems.
              </p>
            </div>
            {selectedResume && (
              <button className="btn btn-primary" onClick={getRecommendations} disabled={recLoading}>
                {recLoading ? (
                  <>
                    <div className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} />
                    Analyzing…
                  </>
                ) : (
                  <>
                    <span className="material-icons" style={{ fontSize: 18 }}>auto_awesome</span>
                    Get Recommendations
                  </>
                )}
              </button>
            )}
          </div>

          {recError && (
            <div className={`card ${styles.errorCard}`}>
              <span className="material-icons" style={{ color: "var(--color-error)", marginRight: 8, verticalAlign: "middle" }}>error_outline</span>
              <span style={{ color: "var(--color-error)" }}>{recError}</span>
            </div>
          )}

          {recommendations.length > 0 && (
            <section className={`card ${styles.recommendSection}`}>
              <div className={styles.recommendHeader}>
                <span className="material-icons" style={{ color: "var(--color-primary)", fontSize: 22 }}>auto_awesome</span>
                <div>
                  <span className="label-caps text-primary">Personalized for You</span>
                  <h2 style={{ fontSize: 20, marginTop: 4 }}>Recommended Templates</h2>
                </div>
              </div>
              <div className={styles.recommendGrid}>
                {recommendations.map((t, idx) => (
                  <div key={t.id} className={`card ${styles.recommendCard}`}>
                    <div className={styles.rankBadge}>#{idx + 1}</div>
                    <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>{t.id}</span>
                    <h3 className={styles.templateName}>{t.name}</h3>
                    {t.ats_safe
                      ? <span className={`tag ${styles.atsTag}`}>ATS SAFE</span>
                      : <span className={`tag ${styles.complexTag}`}>COMPLEX</span>
                    }
                    {t.reason && <p className={styles.recommendReason}>{t.reason}</p>}
                    <button className={`btn btn-ghost btn-sm ${styles.viewBtn}`}>
                      <span className="material-icons" style={{ fontSize: 15 }}>open_in_new</span>
                      VIEW TEMPLATE
                    </button>
                  </div>
                ))}
              </div>
            </section>
          )}

          {loading && (
            <div className={styles.loadingState}>
              <div className="spinner" style={{ width: 36, height: 36 }} />
              <p style={{ marginTop: 14, color: "var(--color-on-surface-muted)" }}>Loading template arsenal…</p>
            </div>
          )}

          {error && !loading && (
            <div className={`card ${styles.errorCard}`}>
              <span className="material-icons" style={{ color: "var(--color-error)", marginRight: 8, verticalAlign: "middle" }}>error_outline</span>
              <span style={{ color: "var(--color-error)" }}>{error}</span>
            </div>
          )}

          {!loading && !error && templates.length > 0 && (
            <>
              {recommendations.length > 0 && (
                <div className={styles.allTemplatesLabel}>
                  <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>All Templates</span>
                  <hr className="divider" style={{ marginTop: 10 }} />
                </div>
              )}
              <div className={styles.templatesGrid}>
                {templates.map((t) => (
                  <div key={t.id} className={`card ${styles.templateCard}`}>
                    <span className="label-caps" style={{ color: "var(--color-on-surface-muted)" }}>{t.id}</span>
                    <h3 className={styles.templateName}>{t.name}</h3>
                    <div className={styles.badgeRow}>
                      {t.ats_safe
                        ? <span className={`tag ${styles.atsTag}`}>ATS SAFE</span>
                        : <span className={`tag ${styles.complexTag}`}>COMPLEX</span>
                      }
                    </div>
                    <p className={styles.templateAudience}>{t.audience}</p>
                    {t.description && <p className={styles.templateDesc}>{t.description}</p>}
                    <button className={`btn btn-secondary btn-sm ${styles.viewBtn}`}>
                      <span className="material-icons" style={{ fontSize: 15 }}>open_in_new</span>
                      VIEW TEMPLATE
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}

          {!loading && !error && templates.length === 0 && (
            <div className={`card ${styles.emptyState}`}>
              <span className="material-icons" style={{ fontSize: 48, color: "var(--color-on-surface-muted)", marginBottom: 12 }}>description</span>
              <h3>No templates available</h3>
              <p style={{ marginTop: 8 }}>Check back soon - new templates are being forged.</p>
            </div>
          )}
        </main>
      </div>
    </>
  );
}


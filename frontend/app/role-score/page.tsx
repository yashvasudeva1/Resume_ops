"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile, scoreColor } from "../lib/resume";
import styles from "./page.module.css";

interface RoleScoreData {
  target_role?: string;
  role?: string;
  role_fit_score: number;
  brutal_verdict: string;
  interview_probability?: string;
  missing_core_skills?: string[];
  strongest_matches?: string[];
  matching_skills?: string[];
  top_changes?: string[];
}

export default function RoleScorePage() {
  const [roles, setRoles] = useState<string[]>([]);
  const [selectedRole, setSelectedRole] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<RoleScoreData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hasResume, setHasResume] = useState<boolean | null>(null);

  useEffect(() => {
    fetch("http://localhost:8000/api/roles")
      .then((r) => r.json())
      .then((json: any) => {
        const list = Array.isArray(json) ? json : json.roles || [];
        setRoles(list);
        if (list.length > 0) setSelectedRole(list[0]);
      })
      .catch(() => setRoles([]));

    // Check if resume is stored
    const stored = sessionStorage.getItem("resume_data");
    setHasResume(!!stored);
  }, []);

  const handleAnalyze = async () => {
    if (!selectedRole) return;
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
      form.append("role", selectedRole);

      const res = await fetch("http://localhost:8000/api/role-score", { method: "POST", body: form });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(detail.detail || `Server error ${res.status}`);
      }
      const json: RoleScoreData = await res.json();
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
                Upload your resume on the dashboard before scoring against a role.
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
              <span className="label-caps text-primary">Role Intelligence</span>
              <h1 style={{ fontSize: 32, marginTop: 8 }}>Role Scorer</h1>
            </div>
          </div>

          {/* ── Control Card ── */}
          <div className={`card ${styles.controlCard}`}>
            <span className="label-caps text-muted" style={{ display: "block", marginBottom: 12 }}>
              Select Target Role
            </span>
            <select
              className="select"
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              disabled={loading || roles.length === 0}
            >
              {roles.length === 0 && (
                <option value="">Loading roles…</option>
              )}
              {roles.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>

            <button
              className="btn btn-primary"
              style={{ marginTop: 20 }}
              onClick={handleAnalyze}
              disabled={loading || !selectedRole}
            >
              {loading ? (
                <>
                  <div className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} />
                  Analyzing…
                </>
              ) : (
                <>
                  <span className="material-icons" style={{ fontSize: 18 }}>military_tech</span>
                  Analyze Role Fit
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

          {/* ── Loading Spinner ── */}
          {loading && (
            <div className={styles.loadingBlock}>
              <div className="spinner" style={{ width: 36, height: 36, borderWidth: 3 }} />
              <p style={{ color: "var(--color-on-surface-muted)", marginTop: 16 }}>
                AI sensei is evaluating your fit…
              </p>
            </div>
          )}

          {/* ── Results ── */}
          {data && !loading && (
            <div className={`${styles.resultsWrap} animate-fadeInUp`}>

              {/* Score Header */}
              <div className={`card card-accent asanoha-bg ${styles.scoreHeader}`}>
                <div>
                  <span className="label-caps text-primary">Target Role</span>
                  <h2 style={{ fontSize: 22, marginTop: 4 }}>{data.target_role || data.role || selectedRole}</h2>
                  {data.interview_probability && (
                    <span className="tag" style={{ marginTop: 8, display: "inline-block" }}>
                      Interview Chance: {data.interview_probability}
                    </span>
                  )}
                </div>
                <div className={styles.scoreBig} style={{ color: scoreColor(data.role_fit_score) }}>
                  {data.role_fit_score}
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

              {/* Skills Grid */}
              <div className={styles.skillsGrid}>
                {/* Missing Core Skills */}
                <div className="card">
                  <span className="label-caps text-muted" style={{ display: "block", marginBottom: 14 }}>
                    Missing Core Skills
                  </span>
                  {(!data.missing_core_skills || data.missing_core_skills.length === 0) ? (
                    <p style={{ fontSize: 14, color: "var(--color-on-surface-muted)" }}>None - great coverage!</p>
                  ) : (
                    <ul className={styles.skillList}>
                      {data.missing_core_skills.map((skill, i) => (
                        <li key={i} className={styles.skillItem}>
                          <span className="material-icons" style={{ fontSize: 18, color: "var(--color-error)", flexShrink: 0 }}>
                            cancel
                          </span>
                          <span style={{ fontSize: 14, color: "var(--color-on-surface-variant)" }}>{skill}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                {/* Matching Skills */}
                {(data.strongest_matches || data.matching_skills) && (
                  <div className="card">
                    <span className="label-caps text-muted" style={{ display: "block", marginBottom: 14 }}>
                      Demonstrated Strengths
                    </span>
                    <ul className={styles.skillList}>
                      {(data.strongest_matches || data.matching_skills || []).map((skill, i) => (
                        <li key={i} className={styles.skillItem}>
                          <span className="material-icons" style={{ fontSize: 18, color: "var(--color-success)", flexShrink: 0 }}>
                            check_circle
                          </span>
                          <span style={{ fontSize: 14, color: "var(--color-on-surface-variant)" }}>{skill}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {/* Top Recommended Changes */}
              {data.top_changes && data.top_changes.length > 0 && (
                <div className="card" style={{ marginTop: 20 }}>
                  <span className="label-caps text-muted" style={{ display: "block", marginBottom: 14 }}>
                    Top Recommended Adjustments
                  </span>
                  <ul className={styles.skillList}>
                    {data.top_changes.map((change, i) => (
                      <li key={i} className={styles.skillItem}>
                        <span className="material-icons" style={{ fontSize: 18, color: "var(--color-primary)", flexShrink: 0 }}>
                          arrow_forward
                        </span>
                        <span style={{ fontSize: 14, color: "var(--color-on-surface-variant)" }}>{change}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

            </div>
          )}

        </main>
      </div>
    </>
  );
}


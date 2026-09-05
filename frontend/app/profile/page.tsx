"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import { getStoredResumeFile } from "../lib/resume";
import styles from "./page.module.css";

interface ContactInfo {
  name?: string;
  email?: string;
  phone?: string;
  location?: string;
  linkedin?: string;
}

interface ExperienceItem {
  company?: string;
  role?: string;
  duration?: string;
  bullets?: string[];
}

interface EducationItem {
  degree?: string;
  institution?: string;
  graduation_year?: string | number;
}

interface ProfileData {
  contact?: ContactInfo;
  skills?: string[];
  experience?: ExperienceItem[];
  education?: EducationItem[];
  certifications?: string[];
}

function SectionCard({
  icon,
  title,
  children,
}: {
  icon: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className={`card card-accent ${styles.profileCard}`}>
      <div className={styles.cardHeader}>
        <span className="material-icons" style={{ color: "var(--color-primary)", fontSize: 20 }}>
          {icon}
        </span>
        <h3 style={{ fontSize: 16 }}>{title}</h3>
      </div>
      <hr className="divider" style={{ margin: "12px 0 16px" }} />
      {children}
    </div>
  );
}

export default function ProfilePage() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<ProfileData | null>(null);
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
        const res = await fetch("http://localhost:8000/api/profile", { method: "POST", body: form });
        if (!res.ok) {
          const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
          throw new Error(detail.detail || `Server error ${res.status}`);
        }
        const json: ProfileData = await res.json();
        setData(json);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Profile extraction failed";
        setError(msg);
      } finally {
        setLoading(false);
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
            <span className="label-caps text-primary">Intelligence Report</span>
            <h1 style={{ fontSize: 32, marginTop: 8 }}>Resume Profile</h1>
          </div>

          {/* Loading State */}
          {loading && (
            <div className={styles.stateBox}>
              <div className="spinner" />
              <p style={{ marginTop: 16, color: "var(--color-on-surface-muted)" }}>
                Extracting your resume profile…
              </p>
            </div>
          )}

          {/* No Resume State */}
          {!loading && error === "no-resume" && (
            <div className={`card card-accent ${styles.stateBox}`}>
              <span
                className="material-icons"
                style={{ fontSize: 48, color: "var(--color-primary)", marginBottom: 16 }}
              >
                description
              </span>
              <h3 style={{ marginBottom: 12 }}>No Resume Uploaded</h3>
              <p style={{ color: "var(--color-on-surface-muted)", marginBottom: 24 }}>
                Head to the Dojo Floor to upload your resume before viewing your profile.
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
              <h3 style={{ marginBottom: 8 }}>Extraction Failed</h3>
              <p style={{ color: "var(--color-error)", fontSize: 14 }}>{error}</p>
            </div>
          )}

          {/* Profile Grid */}
          {!loading && data && (
            <div className={styles.profileGrid}>

              {/* ── Contact Card ── */}
              {data.contact && (
                <SectionCard icon="contact_page" title="Contact Information">
                  <div className={styles.contactRows}>
                    {data.contact.name && (
                      <div className={styles.contactRow}>
                        <span className={styles.contactLabel}>Name</span>
                        <span className={styles.contactValue}>{data.contact.name}</span>
                      </div>
                    )}
                    {data.contact.email && (
                      <div className={styles.contactRow}>
                        <span className={styles.contactLabel}>Email</span>
                        <a href={`mailto:${data.contact.email}`} className={`${styles.contactValue} ${styles.contactLink}`}>
                          {data.contact.email}
                        </a>
                      </div>
                    )}
                    {data.contact.phone && (
                      <div className={styles.contactRow}>
                        <span className={styles.contactLabel}>Phone</span>
                        <span className={styles.contactValue}>{data.contact.phone}</span>
                      </div>
                    )}
                    {data.contact.location && (
                      <div className={styles.contactRow}>
                        <span className={styles.contactLabel}>Location</span>
                        <span className={styles.contactValue}>{data.contact.location}</span>
                      </div>
                    )}
                    {data.contact.linkedin && (
                      <div className={styles.contactRow}>
                        <span className={styles.contactLabel}>LinkedIn</span>
                        <a
                          href={data.contact.linkedin}
                          target="_blank"
                          rel="noopener noreferrer"
                          className={`${styles.contactValue} ${styles.contactLink}`}
                        >
                          {data.contact.linkedin}
                        </a>
                      </div>
                    )}
                  </div>
                </SectionCard>
              )}

              {/* ── Skills Card ── */}
              {data.skills && data.skills.length > 0 && (
                <SectionCard icon="star" title="Skills">
                  <div className={styles.tagsWrap}>
                    {data.skills.map((skill, i) => (
                      <span key={i} className="tag tag-primary">
                        {skill}
                      </span>
                    ))}
                  </div>
                </SectionCard>
              )}

              {/* ── Experience Card (full-width) ── */}
              {data.experience && data.experience.length > 0 && (
                <div className={styles.fullWidth}>
                  <SectionCard icon="work" title="Experience">
                    <div className={styles.timeline}>
                      {data.experience.map((exp, i) => (
                        <div key={i} className={styles.timelineItem}>
                          <div className={styles.timelineHeader}>
                            <div>
                              <div className={styles.timelineRole}>{exp.role}</div>
                              <div className={styles.timelineCompany}>{exp.company}</div>
                            </div>
                            {exp.duration && (
                              <span className={`tag ${styles.durationTag}`}>{exp.duration}</span>
                            )}
                          </div>
                          {exp.bullets && exp.bullets.length > 0 && (
                            <ul className={styles.bulletList}>
                              {exp.bullets.map((b, j) => (
                                <li key={j} className={styles.bulletItem}>
                                  {b}
                                </li>
                              ))}
                            </ul>
                          )}
                        </div>
                      ))}
                    </div>
                  </SectionCard>
                </div>
              )}

              {/* ── Education Card ── */}
              {data.education && data.education.length > 0 && (
                <SectionCard icon="school" title="Education">
                  <div className={styles.educationList}>
                    {data.education.map((edu, i) => (
                      <div key={i} className={styles.educationItem}>
                        <div className={styles.eduDegree}>{edu.degree}</div>
                        <div className={styles.eduInstitution}>{edu.institution}</div>
                        {edu.graduation_year && (
                          <span className="tag" style={{ marginTop: 6, display: "inline-flex" }}>
                            Graduated {edu.graduation_year}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </SectionCard>
              )}

              {/* ── Certifications Card ── */}
              {data.certifications && data.certifications.length > 0 && (
                <SectionCard icon="military_tech" title="Certifications">
                  <ul className={styles.certList}>
                    {data.certifications.map((cert, i) => (
                      <li key={i} className={styles.certItem}>
                        <span
                          className="material-icons"
                          style={{ fontSize: 14, color: "var(--color-primary)", flexShrink: 0 }}
                        >
                          verified
                        </span>
                        {cert}
                      </li>
                    ))}
                  </ul>
                </SectionCard>
              )}

            </div>
          )}
        </main>
      </div>
    </>
  );
}


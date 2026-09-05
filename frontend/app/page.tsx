import Navbar from "./components/Navbar";
import FallingLeaves from "./components/FallingLeaves";
import styles from "./page.module.css";
import Link from "next/link";

const features = [
  {
    icon: "analytics",
    title: "ATS Score",
    desc: "Composite ATS score with top fixes. Know exactly where you rank and what to fix first.",
    href: "/score",
  },
  {
    icon: "list_alt",
    title: "Section Audit",
    desc: "Section-by-section breakdown. Every weakness identified, every gap exposed.",
    href: "/sectionwise",
  },
  {
    icon: "military_tech",
    title: "Role Scorer",
    desc: "Score your resume against 20+ role profiles. Know your fit before you apply.",
    href: "/role-score",
  },
  {
    icon: "gavel",
    title: "JD Matcher",
    desc: "Upload a job description. Our AI gives a brutal verdict - match score + top changes.",
    href: "/job-match",
  },
  {
    icon: "lightbulb",
    title: "Job Suggester",
    desc: "Find your strongest fit roles based on your actual experience. No guesswork.",
    href: "/suggest",
  },
  {
    icon: "edit_note",
    title: "Bullet Critique",
    desc: "Every bullet scored and rewritten. From weak to lethal, one line at a time.",
    href: "/bullets",
  },
];

const steps = [
  {
    num: "01",
    title: "Upload Resume",
    desc: "Drop your PDF. Our parser extracts everything - experience, skills, bullets, education.",
  },
  {
    num: "02",
    title: "AI Sensei Analyzes",
    desc: "Every section is audited. Every bullet is judged. No flattery. No mercy.",
  },
  {
    num: "03",
    title: "Get Your Strike Plan",
    desc: "Receive a precise list of fixes, rewrites, and role recommendations.",
  },
];

export default function LandingPage() {
  return (
    <>
      <Navbar />
      <FallingLeaves />
      <main className={styles.main}>
        {/* Hero Section */}
        <section className={styles.hero}>
          <div className={styles.heroKanji}>履</div>
          <div className={styles.heroContent}>
            <span className={`label-caps ${styles.heroLabel}`}>
              AI-Powered Resume Intelligence
            </span>
            <h1 className={styles.heroTitle}>
              Career Intelligence.
              <br />
              <span className={styles.heroTitleAccent}>No Mercy.</span>
            </h1>
            <p className={styles.heroSubtitle}>
              Upload your resume. Our AI sensei tears it apart - section by
              section, bullet by bullet - and forges a precise strike plan to
              land your dream role.
            </p>
            <div className={styles.heroActions}>
              <Link href="/dashboard" className="btn btn-primary">
                UPLOAD RESUME
                <span className="material-icons" style={{ fontSize: 18 }}>
                  upload_file
                </span>
              </Link>
              <Link href="#features" className="btn btn-secondary">
                VIEW FEATURES
              </Link>
            </div>
          </div>
          <div className={styles.heroVisual}>
            <img
              src="/mascot.png"
              alt="ResumeDojo Mascot"
              className={styles.standaloneMascot}
            />
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className={styles.section}>
          <div className={styles.sectionHeader}>
            <span className="label-caps text-primary">Arsenal</span>
            <h2 className={styles.sectionTitle}>Nine Weapons. One Mission.</h2>
            <p className={styles.sectionSubtitle}>
              Every tool engineered to expose weaknesses and forge a stronger resume.
            </p>
          </div>
          <div className={styles.featuresGrid}>
            {features.map((f) => (
              <Link key={f.title} href={f.href} className={`${styles.featureCard} card card-accent`}>
                <span className={`material-icons ${styles.featureIcon}`}>
                  {f.icon}
                </span>
                <h3 className={styles.featureTitle}>{f.title}</h3>
                <p className={styles.featureDesc}>{f.desc}</p>
                <span className={styles.featureArrow}>
                  <span className="material-icons" style={{ fontSize: 16 }}>arrow_forward</span>
                </span>
              </Link>
            ))}
          </div>
        </section>

        {/* Methodology Section */}
        <section className={`${styles.section} ${styles.methodologySection}`}>
          <div className={styles.sectionHeader}>
            <span className="label-caps text-primary">Methodology</span>
            <h2 className={styles.sectionTitle}>The Strike Plan</h2>
          </div>
          <div className={styles.stepsGrid}>
            {steps.map((step) => (
              <div key={step.num} className={`${styles.stepCard} card asanoha-bg`}>
                <div className={styles.stepNum}>{step.num}</div>
                <h3 className={styles.stepTitle}>{step.title}</h3>
                <p className={styles.stepDesc}>{step.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* CTA Section */}
        <section className={styles.ctaSection}>
          <div className={styles.ctaKanji}>戦</div>
          <div className={styles.ctaContent}>
            <h2 className={styles.ctaTitle}>
              Ready to Face the Verdict?
            </h2>
            <p className={styles.ctaSubtitle}>
              Upload your resume. Get the brutal truth. Build the career you deserve.
            </p>
            <Link href="/dashboard" className="btn btn-primary">
              BEGIN YOUR TRAINING
              <span className="material-icons" style={{ fontSize: 18 }}>
                arrow_forward_ios
              </span>
            </Link>
          </div>
        </section>

        {/* Footer */}
        <footer className={styles.footer}>
          <div className={styles.footerInner}>
            <span className={styles.footerBrand}>RESUMEDOJO</span>
            <span className={styles.footerTagline}>Career Intelligence. No Excuses.</span>
          </div>
        </footer>
      </main>
    </>
  );
}


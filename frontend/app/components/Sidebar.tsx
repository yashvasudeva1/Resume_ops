"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import styles from "./Sidebar.module.css";

const navItems = [
  { icon: "dashboard", label: "Dojo Floor", href: "/dashboard" },
  { icon: "analytics", label: "Score Report", href: "/score" },
  { icon: "person", label: "Resume Profile", href: "/profile" },
  { icon: "list_alt", label: "Section Audit", href: "/sectionwise" },
  { icon: "edit_note", label: "Bullet Critique", href: "/bullets" },
  { icon: "military_tech", label: "Role Scorer", href: "/role-score" },
  { icon: "gavel", label: "JD Matcher", href: "/job-match" },
  { icon: "lightbulb", label: "Job Suggester", href: "/suggest" },
  { icon: "description", label: "Templates", href: "/templates" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className={styles.sidebar}>
      <div className={styles.logo}>
        <Link href="/" className={styles.logoLink}>
          <img src="/mascot-avatar.png" alt="ResumeDojo Sensei" className={styles.logoAvatar} width={36} height={36} />
          <div>
            <div className={styles.logoText}>RESUMEDOJO</div>
            <div className={styles.logoSub}>Career Intelligence</div>
          </div>
        </Link>
      </div>

      <nav className={styles.nav}>
        <div className={styles.navSection}>
          <span className={`label-caps ${styles.sectionLabel}`}>
            Analysis Tools
          </span>
          <ul className={styles.navList}>
            {navItems.map((item) => {
              const isActive = pathname === item.href;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={`${styles.navItem} ${isActive ? styles.active : ""}`}
                  >
                    <span className={`material-icons ${styles.navIcon}`}>
                      {item.icon}
                    </span>
                    <span className={styles.navLabel}>{item.label}</span>
                    {isActive && <span className={styles.activeDot} />}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      </nav>

      <div className={styles.footer}>
        <div className={styles.footerKanji}>忍</div>
        <div className={styles.footerText}>Perseverance</div>
      </div>
    </aside>
  );
}


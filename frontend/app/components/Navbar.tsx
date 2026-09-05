import Link from "next/link";
import styles from "./Navbar.module.css";

export default function Navbar() {
  return (
    <header className={styles.navbar}>
      <div className={styles.inner}>
        <Link href="/" className={styles.brand}>
          <img src="/mascot-avatar.png" alt="ResumeDojo Sensei" className={styles.brandAvatar} width={32} height={32} />
          <span>RESUMEDOJO</span>
        </Link>

        <nav className={styles.nav}>
          <Link href="/dashboard" className={styles.navLink}>
            Dashboard
          </Link>
          <Link href="/#features" className={styles.navLink}>
            Features
          </Link>
        </nav>

        <div className={styles.actions}>
          <Link href="/dashboard" className="btn btn-primary btn-sm">
            UPLOAD RESUME
            <span className="material-icons" style={{ fontSize: 16 }}>
              upload_file
            </span>
          </Link>
        </div>
      </div>
    </header>
  );
}


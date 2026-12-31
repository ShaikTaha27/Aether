"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import styles from "./Sidebar.module.css";

const navigation = [
  { label: "Overview", href: "/", icon: "◈" },
  { label: "Agents", href: "/agents", icon: "◎" },
  { label: "Executions", href: "/executions", icon: "⌁" },
  { label: "Collaboration", href: "/collaboration", icon: "⧉" },
  { label: "Memory", href: "/memory", icon: "◇" },
  { label: "Knowledge", href: "/knowledge", icon: "⌘" },
  { label: "Tools", href: "/tools", icon: "⚒" },
  { label: "Approvals", href: "/approvals", icon: "◷" },
  { label: "Evaluation", href: "/evaluation", icon: "◫" },
  { label: "Infrastructure", href: "/infrastructure", icon: "⬡" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className={styles.sidebar}>
      <div className={styles.brand}>
        <div className={styles.brandMark}>A</div>

        <div>
          <h1>AETHER</h1>
          <span>INTELLIGENCE SYSTEMS</span>
        </div>
      </div>

      <div className={styles.sectionLabel}>WORKSPACE</div>

      <nav className={styles.navigation}>
        {navigation.map((item) => {
          const active =
            item.href === "/"
                ? pathname === "/"
                : pathname === item.href || pathname.startsWith(`${item.href}/`);

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`${styles.navItem} ${
                active ? styles.active : ""
              }`}
            >
              <span className={styles.icon}>{item.icon}</span>
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className={styles.bottom}>
        <div className={styles.systemStatus}>
          <span className={styles.statusIndicator} />
          <div>
            <strong>CORE SYSTEM</strong>
            <span>Operational</span>
          </div>
        </div>

        <div className={styles.version}>AETHER CORE · v1.0</div>
      </div>
    </aside>
  );
}
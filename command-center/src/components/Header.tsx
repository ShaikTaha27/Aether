"use client";

import { usePathname } from "next/navigation";
import styles from "./Header.module.css";

const pageNames: Record<string, string> = {
  "/": "Overview",
  "/agents": "Agent Management",
  "/executions": "Executions",
  "/collaboration": "Collaboration",
  "/memory": "Memory",
  "/knowledge": "Knowledge",
  "/tools": "Tools",
  "/approvals": "Approvals",
  "/evaluation": "Evaluation",
  "/infrastructure": "Infrastructure",
};

export default function Header() {
  const pathname = usePathname();
  const currentPage = pageNames[pathname] ?? "AETHER";

  return (
    <header className={styles.header}>
      <div className={styles.breadcrumb}>
        <span>AETHER</span>
        <span className={styles.divider}>/</span>
        <span className={styles.current}>{currentPage}</span>
      </div>

      <div className={styles.headerRight}>
        <div className={styles.liveIndicator}>
          <span className={styles.liveDot} />
          <span>SYSTEM ONLINE</span>
        </div>

        <div className={styles.separator} />

        <div className={styles.profile}>
          <div className={styles.avatar}>A</div>
          <span>Administrator</span>
        </div>
      </div>
    </header>
  );
}
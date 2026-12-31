import type { ReactNode } from "react";
import Sidebar from "./Sidebar";
import Header from "./Header";
import styles from "./DashboardShell.module.css";

interface DashboardShellProps {
  children: ReactNode;
}

export default function DashboardShell({
  children,
}: DashboardShellProps) {
  return (
    <div className={styles.shell}>
      <Sidebar />

      <div className={styles.main}>
        <Header />

        <main className={styles.content}>
          {children}
        </main>
      </div>
    </div>
  );
}
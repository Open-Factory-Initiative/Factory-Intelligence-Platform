import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { OperatorNavigation } from "./components/operator-navigation";
import { productCopy } from "../lib/product-copy";
import "./globals.css";

export const metadata: Metadata = {
  title: "Operations Workbench",
  description: "External-source Factory Intelligence Platform workbench shell.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="operator-shell">
          <a className="skip-link" href="#main-content">
            Skip to main content
          </a>
          <aside className="operator-sidebar" aria-label="Workbench navigation">
            <div className="sidebar-branding">
              <Link className="brand" href="/">
                <span className="brand-mark" aria-hidden="true">FIP</span>
                <span className="brand-name">Factory Intelligence Platform</span>
              </Link>
            </div>
            <OperatorNavigation />
            <section className="status-strip" aria-label="Workbench status strip">
              <div className="status-strip-heading">
                <span className="status-label">Data freshness</span>
                <strong>{productCopy.dataHealthLabel}</strong>
              </div>
              <div>
                <span className="status-dot" aria-hidden="true" />
                <span>Historian</span>
                <strong>2 min ago</strong>
              </div>
              <div>
                <span className="status-dot" aria-hidden="true" />
                <span>LIMS</span>
                <strong>5 min ago</strong>
              </div>
              <div>
                <span className="status-dot" aria-hidden="true" />
                <span>MES</span>
                <strong>3 min ago</strong>
              </div>
              <Link className="sidebar-config-link" href="/connections">
                Configure Connections
              </Link>
            </section>
          </aside>
          <div className="operator-workspace">
            <header className="operator-topbar" aria-label="Global operations toolbar">
              <div className="topbar-spacer" />
              <div className="topbar-actions">
                <Link className="topbar-config-link" href="/connections">
                  Configure Connections
                </Link>
                <span className="topbar-site-button">
                  Plant 7 - Northview
                </span>
                <button className="topbar-icon-button" aria-label="Notifications" disabled type="button">
                  !
                </button>
                <button className="topbar-icon-button" aria-label="Help" disabled type="button">
                  ?
                </button>
                <span className="topbar-avatar" aria-label="Signed in as AS">
                  AS
                </span>
              </div>
            </header>
            <main className="page-shell" id="main-content" tabIndex={-1}>
              {children}
            </main>
            <footer className="operator-footer">
              <span>Time Zone: America/Chicago (CDT)</span>
              <span>(c) 2026 Factory Intelligence Platform</span>
              <span>v2.8.1</span>
            </footer>
          </div>
        </div>
      </body>
    </html>
  );
}

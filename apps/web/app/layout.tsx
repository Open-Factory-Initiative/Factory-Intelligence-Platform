import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { productCopy } from "../lib/product-copy";
import "./globals.css";

export const metadata: Metadata = {
  title: "Operations Workbench",
  description: "External-source Factory Intelligence Platform workbench shell.",
};

type NavItem =
  | { href: string; label: string }
  | { label: string; status: "Planned" };

type NavGroup = {
  items: NavItem[];
  label: string;
};

const navGroups: NavGroup[] = [
  {
    items: [{ href: "/", label: "Overview" }],
    label: "Platform",
  },
  {
    items: [
      { href: "/process-sentinel", label: "Process Sentinel" },
      { href: "/detections", label: "Detections" },
      { href: "/recommendations", label: "Recommendations" },
      { href: "/rca-capa-draft", label: "RCA/CAPA Draft" },
    ],
    label: "Sentinel workflows",
  },
  {
    items: [
      { href: "/connections", label: "Connections" },
      { href: "/protocol-diagnostics", label: "Protocol Diagnostics" },
      { href: "/tag-source-browser", label: "Tag/Source Browser" },
    ],
    label: "Protocol operations",
  },
];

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
                <span className="brand-name">Factory Intelligence Platform</span>
                <span className="brand-context">Operator Console</span>
              </Link>
            </div>
            <nav aria-label="Primary navigation" className="primary-nav">
              {navGroups.map((group) => (
                <section className="nav-group" key={group.label}>
                  <h2>{group.label}</h2>
                  <div className="nav-group-links">
                    {group.items.map((item) =>
                      "href" in item ? (
                        <Link className="nav-link" href={item.href} key={item.label}>
                          <span>{item.label}</span>
                        </Link>
                      ) : (
                        <span
                          aria-disabled="true"
                          className="nav-link nav-link-disabled"
                          key={item.label}
                          role="link"
                        >
                          <span>{item.label}</span>
                          <span className="nav-link-meta">{item.status}</span>
                        </span>
                      ),
                    )}
                  </div>
                </section>
              ))}
            </nav>
            <section className="status-strip" aria-label="Workbench status strip">
              <div>
                <span className="status-label">Environment</span>
                <strong>{productCopy.environmentLabel}</strong>
              </div>
              <div>
                <span className="status-label">Site</span>
                <strong>{productCopy.siteLocationLabel}</strong>
              </div>
              <div>
                <span className="status-label">Data health</span>
                <strong>{productCopy.dataHealthLabel}</strong>
              </div>
              <div>
                <span className="status-label">Writeback policy</span>
                <strong>{productCopy.writebackPolicyLabel}</strong>
              </div>
            </section>
          </aside>
          <div className="operator-workspace">
            <main className="page-shell" id="main-content" tabIndex={-1}>
              {children}
            </main>
          </div>
        </div>
      </body>
    </html>
  );
}

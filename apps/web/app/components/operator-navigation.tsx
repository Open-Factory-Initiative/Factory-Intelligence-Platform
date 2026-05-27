"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type NavItem = {
  href: string;
  icon: string;
  label: string;
};

type NavGroup = {
  items: NavItem[];
  label: string;
};

const navGroups: NavGroup[] = [
  {
    items: [{ href: "/", icon: "O", label: "Overview" }],
    label: "Platform",
  },
  {
    items: [
      { href: "/process-sentinel", icon: "P", label: "Process Sentinel" },
      { href: "/detections", icon: "D", label: "Detections" },
      { href: "/recommendations", icon: "R", label: "Recommendations" },
      { href: "/rca-capa-draft", icon: "C", label: "RCA/CAPA" },
    ],
    label: "Sentinel workflows",
  },
  {
    items: [
      { href: "/connections", icon: "N", label: "Connections" },
      { href: "/protocol-diagnostics", icon: "H", label: "Protocol Diagnostics" },
      { href: "/tag-source-browser", icon: "T", label: "Tag/Source Browser" },
    ],
    label: "Protocol operations",
  },
];

export function OperatorNavigation() {
  const pathname = usePathname();

  return (
    <nav aria-label="Primary navigation" className="primary-nav">
      {navGroups.map((group) => (
        <section className="nav-group" key={group.label}>
          <h2>{group.label}</h2>
          <div className="nav-group-links">
            {group.items.map((item) => {
              const isActive =
                item.href === "/"
                  ? pathname === item.href
                  : pathname === item.href || pathname.startsWith(`${item.href}/`);

              return (
                <Link
                  aria-current={isActive ? "page" : undefined}
                  className={isActive ? "nav-link nav-link-active" : "nav-link"}
                  href={item.href}
                  key={item.href}
                >
                  <span className="nav-icon" aria-hidden="true">
                    {item.icon}
                  </span>
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </div>
        </section>
      ))}
    </nav>
  );
}

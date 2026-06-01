"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import {
  BarChart3,
  LayoutDashboard,
  Menu,
  Moon,
  Sun,
  Users,
  X,
  Activity,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { NavSearch } from "@/components/layout/nav-search";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/trades", label: "Trades", icon: Activity },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/people", label: "Individuals", icon: Users },
];

export function Navbar() {
  const pathname = usePathname();
  const { setTheme, resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => setMounted(true), []);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);

  const toggleTheme = () => setTheme(resolvedTheme === "dark" ? "light" : "dark");

  return (
    <header className="sticky top-0 z-50 border-b border-terminal-border bg-terminal-panel/90 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-2 px-4 sm:gap-3">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 font-mono text-sm font-semibold tracking-tight group"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-dt bg-terminal-accent/15 text-terminal-accent transition-all duration-300 group-hover:shadow-neon-accent-strong">
            DT
          </span>
          <span className="hidden text-terminal-text sm:inline transition-all duration-300 group-hover:text-terminal-accent">
            DisclosureTrack
          </span>
        </Link>

        <NavSearch className="hidden min-w-0 flex-1 md:flex md:max-w-xs lg:max-w-sm" />

        <nav className="hidden items-center gap-0.5 lg:flex" aria-label="Main">
          {links.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-dt px-3 py-1.5 text-xs font-medium transition-all duration-300",
                isActive(href)
                  ? "bg-terminal-accent-muted text-terminal-accent shadow-neon-accent"
                  : "text-terminal-muted hover:bg-terminal-accent-muted/30 hover:text-terminal-text hover:shadow-neon-accent"
              )}
            >
              <Icon size={14} aria-hidden />
              {label}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            className="rounded-dt border border-terminal-border p-2 text-terminal-muted transition-all duration-300 hover:bg-terminal-accent-muted/30 hover:text-terminal-text hover:shadow-neon-accent"
            aria-label="Toggle color theme"
          >
            {mounted && resolvedTheme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button
            type="button"
            className="rounded-dt border border-terminal-border p-2 text-terminal-muted lg:hidden"
            onClick={() => setMobileOpen((o) => !o)}
            aria-expanded={mobileOpen}
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
          >
            {mobileOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-terminal-border bg-terminal-panel px-4 py-3 lg:hidden">
          <NavSearch className="mb-3 w-full max-w-none" />
          <nav aria-label="Mobile">
            <ul className="flex flex-col gap-1">
              {links.map(({ href, label, icon: Icon }) => (
                <li key={href}>
                  <Link
                    href={href}
                    className={cn(
                      "flex items-center gap-2 rounded-dt px-3 py-2.5 text-sm font-medium",
                      isActive(href)
                        ? "bg-terminal-accent-muted text-terminal-accent"
                        : "text-terminal-muted"
                    )}
                  >
                    <Icon size={16} aria-hidden />
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      )}
    </header>
  );
}

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { BarChart3, LayoutDashboard, Moon, Sun, Users } from "lucide-react";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/trades", label: "Trade Feed", icon: BarChart3 },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/people", label: "Individuals", icon: Users },
];

export function Navbar() {
  const pathname = usePathname();
  const { theme, setTheme } = useTheme();

  return (
    <header className="border-b border-terminal-border bg-terminal-panel/80 backdrop-blur sticky top-0 z-50">
      <div className="mx-auto max-w-7xl px-4 flex h-14 items-center justify-between">
        <Link href="/" className="font-mono text-sm font-semibold tracking-tight text-terminal-accent">
          DisclosureTrack
        </Link>
        <nav className="flex items-center gap-1">
          {links.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                "px-3 py-1.5 text-xs font-medium rounded transition-colors",
                pathname === href || (href !== "/" && pathname.startsWith(href))
                  ? "bg-terminal-accent/20 text-terminal-accent"
                  : "text-terminal-muted hover:text-terminal-text"
              )}
            >
              {label}
            </Link>
          ))}
        </nav>
        <button
          type="button"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="p-2 rounded border border-terminal-border text-terminal-muted hover:text-terminal-text"
          aria-label="Toggle theme"
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>
      </div>
    </header>
  );
}

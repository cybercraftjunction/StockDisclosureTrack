"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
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
import { FileTextIcon } from "@/components/icons";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/trades", label: "Trades", icon: Activity },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/people", label: "Individuals", icon: Users },
  { href: "/methodology", label: "Methodology", icon: FileTextIcon },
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
    <header className="sticky top-0 z-50 border-b border-terminal-border bg-terminal-panel/80 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-2 px-4 sm:gap-3">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 font-mono text-sm font-semibold tracking-tight group"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-dt bg-terminal-accent/15 text-terminal-accent transition-all duration-300 group-hover:shadow-neon-accent-strong group-hover:bg-terminal-accent/20">
            DT
          </span>
          <span className="hidden text-terminal-text sm:inline transition-all duration-300 group-hover:text-terminal-accent group-hover:animate-text-glow">
            DisclosureTrack
          </span>
        </Link>

        <NavSearch className="hidden min-w-0 flex-1 md:flex md:max-w-xs lg:max-w-sm" />

        <nav className="hidden items-center gap-0.5 lg:flex" aria-label="Main">
          {links.map(({ href, label, icon: Icon }) => {
            const active = isActive(href);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-dt px-3 py-1.5 text-xs font-medium transition-all duration-300 relative",
                  active
                    ? "text-terminal-accent"
                    : "text-terminal-muted hover:bg-terminal-accent-muted/30 hover:text-terminal-text hover:shadow-neon-accent"
                )}
              >
                {active && (
                  <motion.span
                    layoutId="nav-active"
                    className="absolute inset-0 rounded-dt bg-terminal-accent-muted shadow-neon-accent"
                    transition={{ type: "spring", stiffness: 380, damping: 30 }}
                  />
                )}
                <span className="relative z-10 flex items-center gap-1.5">
                  <Icon size={14} aria-hidden />
                  {label}
                </span>
              </Link>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          <motion.button
            type="button"
            onClick={toggleTheme}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className="rounded-dt border border-terminal-border p-2 text-terminal-muted transition-all duration-300 hover:bg-terminal-accent-muted/30 hover:text-terminal-text hover:shadow-neon-accent"
            aria-label="Toggle color theme"
          >
            {mounted && resolvedTheme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </motion.button>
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

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="border-t border-terminal-border bg-terminal-panel overflow-hidden lg:hidden"
          >
            <div className="px-4 py-3">
              <NavSearch className="mb-3 w-full max-w-none" />
              <nav aria-label="Mobile">
                <ul className="flex flex-col gap-1">
                  {links.map(({ href, label, icon: Icon }) => (
                    <motion.li key={href} whileTap={{ scale: 0.98 }}>
                      <Link
                        href={href}
                        className={cn(
                          "flex items-center gap-2 rounded-dt px-3 py-2.5 text-sm font-medium transition-all duration-300",
                          isActive(href)
                            ? "bg-terminal-accent-muted text-terminal-accent"
                            : "text-terminal-muted hover:bg-terminal-accent-muted/30"
                        )}
                      >
                        <Icon size={16} aria-hidden />
                        {label}
                      </Link>
                    </motion.li>
                  ))}
                </ul>
              </nav>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}

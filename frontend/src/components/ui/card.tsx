"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export function Card({
  className,
  children,
  title,
  action,
  noPadding,
  variant = "default",
  glowColor = "accent",
  delay = 0,
}: {
  className?: string;
  children: React.ReactNode;
  title?: string;
  action?: React.ReactNode;
  noPadding?: boolean;
  variant?: "default" | "glass" | "elevated";
  glowColor?: "accent" | "cyan" | "magenta" | "violet" | "positive" | "negative";
  delay?: number;
}) {
  const glowMap = {
    accent: "hover:shadow-neon-accent hover:border-terminal-accent/40",
    cyan: "hover:shadow-neon-cyan hover:border-terminal-neon-cyan/40",
    magenta: "hover:shadow-neon-magenta hover:border-terminal-neon-magenta/40",
    violet: "hover:shadow-neon-violet hover:border-terminal-neon-violet/40",
    positive: "hover:shadow-neon-positive hover:border-terminal-green/40",
    negative: "hover:shadow-neon-negative hover:border-terminal-red/40",
  };

  const variantMap = {
    default: "border-terminal-border bg-terminal-panel shadow-panel",
    glass: "border-terminal-border/40 bg-terminal-panel/60 backdrop-blur-xl shadow-panel",
    elevated: "border-terminal-border bg-terminal-panel-elevated shadow-panel",
  };

  return (
    <motion.section
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay, ease: "easeOut" }}
      whileHover={{ y: -2 }}
      className={cn(
        "rounded-dt-xl border transition-all duration-300",
        variantMap[variant],
        glowMap[glowColor],
        !noPadding && "p-4",
        className,
      )}
    >
      {title && (
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="dt-section-title">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </motion.section>
  );
}

"use client";

import { cn } from "@/lib/utils";

const variants = {
  primary:
    "bg-terminal-accent text-white border-terminal-accent hover:bg-terminal-accent/90 hover:shadow-neon-accent-strong",
  secondary:
    "bg-terminal-panel text-terminal-text border-terminal-border hover:bg-terminal-panel-elevated hover:shadow-neon-accent",
  ghost:
    "bg-transparent text-terminal-text border-transparent hover:bg-terminal-accent-muted",
  neon:
    "bg-terminal-accent/10 text-terminal-accent border-terminal-accent/30 backdrop-blur-sm hover:bg-terminal-accent/20 hover:shadow-neon-accent-strong",
  glass:
    "bg-terminal-panel/40 text-terminal-text border-terminal-border/40 backdrop-blur-xl hover:bg-terminal-panel/60 hover:border-terminal-accent/40 hover:shadow-neon-accent",
};

export function Button({
  className,
  children,
  variant = "primary",
  type = "button",
  ...props
}: {
  className?: string;
  children: React.ReactNode;
  variant?: keyof typeof variants;
  type?: "button" | "submit" | "reset";
} & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-dt border px-3 py-1.5 text-xs font-medium transition-all duration-300",
        variants[variant],
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

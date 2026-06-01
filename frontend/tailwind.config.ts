import type { Config } from "tailwindcss";

/** Tailwind opacity modifiers (e.g. bg-terminal-accent/50) require channel-based CSS vars. */
const withAlpha = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        terminal: {
          bg: withAlpha("dt-bg"),
          panel: withAlpha("dt-panel"),
          "panel-elevated": withAlpha("dt-panel-elevated"),
          border: withAlpha("dt-border"),
          "border-subtle": withAlpha("dt-border-subtle"),
          accent: withAlpha("dt-accent"),
          "accent-muted": "var(--dt-accent-muted)",
          green: withAlpha("dt-positive"),
          red: withAlpha("dt-negative"),
          muted: withAlpha("dt-muted"),
          text: withAlpha("dt-text"),
          "text-secondary": withAlpha("dt-text-secondary"),
        },
      },
      fontFamily: {
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
        sans: ["var(--font-sans)", "Inter", "system-ui", "sans-serif"],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
      },
      spacing: {
        18: "4.5rem",
      },
      borderRadius: {
        dt: "0.375rem",
        "dt-lg": "0.5rem",
      },
      boxShadow: {
        panel: "var(--dt-shadow-panel)",
        "panel-hover": "var(--dt-shadow-panel-hover)",
        "neon-accent": "var(--dt-glow-accent)",
        "neon-accent-strong": "var(--dt-glow-accent-strong)",
        "neon-positive": "var(--dt-glow-positive)",
        "neon-negative": "var(--dt-glow-negative)",
      },
      transitionDuration: {
        DEFAULT: "150ms",
      },
      animation: {
        "fade-in": "fade-in 0.5s ease-out both",
        "slide-up": "slide-up 0.6s ease-out both",
        "glow-pulse": "glow-pulse 2.5s ease-in-out infinite",
        "text-glow": "text-glow 3s ease-in-out infinite",
        "neon-border": "neon-border-pulse 3s ease-in-out infinite",
        shimmer: "shimmer 3s ease-in-out infinite",
      },
      keyframes: {
        "fade-in": {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "slide-up": {
          from: { opacity: "0", transform: "translateY(20px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "glow-pulse": {
          "0%, 100%": { boxShadow: "var(--dt-glow-accent)" },
          "50%": { boxShadow: "var(--dt-glow-accent-strong)" },
        },
        "text-glow": {
          "0%, 100%": { textShadow: "0 0 6px rgba(59, 130, 246, 0.2)" },
          "50%": { textShadow: "0 0 16px rgba(59, 130, 246, 0.5)" },
        },
        "neon-border": {
          "0%, 100%": { borderColor: "rgb(var(--dt-accent) / 0.2)" },
          "50%": { borderColor: "rgb(var(--dt-accent) / 0.6)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
    },
  },
  plugins: [],
};
export default config;

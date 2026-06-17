import type { Config } from "tailwindcss";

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
          "neon-cyan": "var(--dt-neon-cyan)",
          "neon-magenta": "var(--dt-neon-magenta)",
          "neon-violet": "var(--dt-neon-violet)",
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
        "dt-xl": "0.75rem",
      },
      boxShadow: {
        panel: "var(--dt-shadow-panel)",
        "panel-hover": "var(--dt-shadow-panel-hover)",
        "neon-accent": "var(--dt-glow-accent)",
        "neon-accent-strong": "var(--dt-glow-accent-strong)",
        "neon-positive": "var(--dt-glow-positive)",
        "neon-negative": "var(--dt-glow-negative)",
        "neon-cyan": "0 0 16px rgba(var(--dt-neon-cyan) / 0.4), 0 0 32px rgba(var(--dt-neon-cyan) / 0.2)",
        "neon-magenta": "0 0 16px rgba(var(--dt-neon-magenta) / 0.4), 0 0 32px rgba(var(--dt-neon-magenta) / 0.2)",
        "neon-violet": "0 0 16px rgba(var(--dt-neon-violet) / 0.4), 0 0 32px rgba(var(--dt-neon-violet) / 0.2)",
      },
      backdropBlur: {
        glass: "24px",
      },
      transitionDuration: {
        DEFAULT: "200ms",
      },
      animation: {
        "fade-in": "fade-in 0.5s ease-out both",
        "slide-up": "slide-up 0.6s ease-out both",
        "slide-down": "slide-down 0.4s ease-out both",
        "glow-pulse": "glow-pulse 2.5s ease-in-out infinite",
        "glow-pulse-fast": "glow-pulse-fast 1.5s ease-in-out infinite",
        "text-glow": "text-glow 3s ease-in-out infinite",
        "text-glow-cyan": "text-glow-cyan 3s ease-in-out infinite",
        "neon-border": "neon-border-pulse 3s ease-in-out infinite",
        "shimmer": "shimmer 3s ease-in-out infinite",
        "shimmer-fast": "shimmer 1.5s ease-in-out infinite",
        "scanline": "scanline 8s linear infinite",
        "data-stream": "data-stream 20s linear infinite",
        "pulse-ring": "pulse-ring 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "float": "float 6s ease-in-out infinite",
        "scale-in": "scale-in 0.3s ease-out both",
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
        "slide-down": {
          from: { opacity: "0", transform: "translateY(-12px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "glow-pulse": {
          "0%, 100%": { boxShadow: "var(--dt-glow-accent)" },
          "50%": { boxShadow: "var(--dt-glow-accent-strong)" },
        },
        "glow-pulse-fast": {
          "0%, 100%": { boxShadow: "var(--dt-glow-accent)" },
          "50%": { boxShadow: "0 0 24px rgb(var(--dt-accent) / 0.6)" },
        },
        "text-glow": {
          "0%, 100%": { textShadow: "0 0 6px rgba(59, 130, 246, 0.2)" },
          "50%": { textShadow: "0 0 16px rgba(59, 130, 246, 0.5)" },
        },
        "text-glow-cyan": {
          "0%, 100%": { textShadow: "0 0 6px rgba(0, 240, 255, 0.15)" },
          "50%": { textShadow: "0 0 20px rgba(0, 240, 255, 0.5)" },
        },
        "neon-border": {
          "0%, 100%": { borderColor: "rgb(var(--dt-accent) / 0.2)" },
          "50%": { borderColor: "rgb(var(--dt-accent) / 0.6)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        scanline: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100vh)" },
        },
        "data-stream": {
          "0%": { transform: "translateY(-100%)", opacity: "0" },
          "10%": { opacity: "1" },
          "90%": { opacity: "1" },
          "100%": { transform: "translateY(100vh)", opacity: "0" },
        },
        "pulse-ring": {
          "0%": { transform: "scale(0.95)", opacity: "1" },
          "100%": { transform: "scale(1.2)", opacity: "0" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-6px)" },
        },
        "scale-in": {
          from: { transform: "scale(0.95)", opacity: "0" },
          to: { transform: "scale(1)", opacity: "1" },
        },
      },
    },
  },
  plugins: [],
};
export default config;

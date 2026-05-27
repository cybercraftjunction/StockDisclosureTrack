import type { Metadata } from "next";
import { ThemeProvider } from "@/components/theme-provider";
import { Navbar } from "@/components/layout/navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "DisclosureTrack — Politician & Insider Trade Intelligence",
  description: "Financial transparency dashboard tracking public disclosure trades",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-terminal-bg text-terminal-text antialiased dark">
        <ThemeProvider>
          <Navbar />
          <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
          <footer className="border-t border-terminal-border py-6 text-center text-[10px] text-terminal-muted font-mono">
            Public disclosure data only · Not investment advice · Transparency platform
          </footer>
        </ThemeProvider>
      </body>
    </html>
  );
}

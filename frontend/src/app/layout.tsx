import type { Metadata } from "next";
import { ThemeProvider } from "@/components/theme-provider";
import { Navbar } from "@/components/layout/navbar";
import { PageTransition } from "@/components/ui/page-transition";
import "./globals.css";

export const metadata: Metadata = {
  title: "DisclosureTrack — Politician & Insider Trade Intelligence",
  description: "Financial transparency dashboard tracking public disclosure trades",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>
          <Navbar />
          <main className="mx-auto max-w-7xl px-4 py-6 sm:py-8">
            <PageTransition>{children}</PageTransition>
          </main>
          <footer className="border-t border-terminal-border py-8 text-center">
            <p className="text-2xs font-mono text-terminal-muted">
              Public disclosure data only · Not investment advice · Transparency platform
            </p>
          </footer>
        </ThemeProvider>
      </body>
    </html>
  );
}

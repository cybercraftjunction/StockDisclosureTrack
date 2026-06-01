const SECTOR_PALETTE: Record<string, string> = {
  Technology: "#3b82f6",
  Healthcare: "#22c55e",
  Financials: "#f59e0b",
  Energy: "#ef4444",
  "Consumer Discretionary": "#8b5cf6",
  "Consumer Staples": "#06b6d4",
  Industrials: "#64748b",
  Materials: "#a855f7",
  Utilities: "#14b8a6",
  "Real Estate": "#f97316",
  "Communication Services": "#ec4899",
  "Information Technology": "#3b82f6",
};

const FALLBACK = [
  "#3b82f6",
  "#22c55e",
  "#f59e0b",
  "#8b5cf6",
  "#06b6d4",
  "#ef4444",
];

function hashSector(name: string): number {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
  return h;
}

export function sectorColor(sector: string | null | undefined): string {
  if (!sector) return "rgb(var(--dt-muted))";
  const known = SECTOR_PALETTE[sector];
  if (known) return known;
  return FALLBACK[hashSector(sector) % FALLBACK.length];
}

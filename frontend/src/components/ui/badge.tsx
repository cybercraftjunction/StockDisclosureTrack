import { cn } from "@/lib/utils";

export function Badge({
  children,
  variant = "default",
}: {
  children: React.ReactNode;
  variant?: "buy" | "sell" | "default" | "politician" | "insider";
}) {
  const styles = {
    buy: "bg-terminal-green/20 text-terminal-green",
    sell: "bg-terminal-red/20 text-terminal-red",
    politician: "bg-blue-500/20 text-blue-400",
    insider: "bg-purple-500/20 text-purple-400",
    default: "bg-terminal-border text-terminal-muted",
  };
  return (
    <span className={cn("inline-flex px-2 py-0.5 rounded text-[10px] font-mono uppercase", styles[variant])}>
      {children}
    </span>
  );
}

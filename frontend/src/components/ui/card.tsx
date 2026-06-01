import { cn } from "@/lib/utils";

export function Card({
  className,
  children,
  title,
  action,
  noPadding,
}: {
  className?: string;
  children: React.ReactNode;
  title?: string;
  action?: React.ReactNode;
  noPadding?: boolean;
}) {
  return (
    <section
      className={cn(
        "rounded-dt-lg border border-terminal-border bg-terminal-panel shadow-panel transition-all duration-300",
        "animate-fade-in hover:shadow-neon-accent hover:border-terminal-accent/30",
        !noPadding && "p-4",
        className
      )}
    >
      {title && (
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="dt-section-title">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

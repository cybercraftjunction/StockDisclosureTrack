export function PageHeader({
  title,
  description,
  meta,
}: {
  title: string;
  description?: string;
  meta?: React.ReactNode;
}) {
  return (
    <header className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between animate-fade-in">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-terminal-text sm:text-2xl">
          {title}
        </h1>
        {description && (
          <p className="mt-1 text-sm text-terminal-text-secondary">{description}</p>
        )}
      </div>
      {meta && <div className="text-xs font-mono text-terminal-muted">{meta}</div>}
    </header>
  );
}

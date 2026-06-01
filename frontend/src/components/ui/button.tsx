import { cn } from "@/lib/utils";

type ButtonVariant = "primary" | "secondary" | "ghost";
type ButtonSize = "sm" | "md";

const variantStyles: Record<ButtonVariant, string> = {
  primary:
    "bg-terminal-accent text-white hover:opacity-90 shadow-sm border border-transparent hover:shadow-neon-accent-strong transition-shadow duration-300",
  secondary:
    "bg-terminal-panel border border-terminal-border text-terminal-text hover:bg-terminal-panel-elevated hover:shadow-neon-accent transition-shadow duration-300",
  ghost:
    "border border-transparent text-terminal-muted hover:text-terminal-text hover:bg-terminal-accent-muted/40",
};

const sizeStyles: Record<ButtonSize, string> = {
  sm: "px-3 py-1.5 text-xs",
  md: "px-4 py-2 text-sm",
};

export function Button({
  children,
  className,
  variant = "primary",
  size = "sm",
  type = "button",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
}) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-dt font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none",
        variantStyles[variant],
        sizeStyles[size],
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

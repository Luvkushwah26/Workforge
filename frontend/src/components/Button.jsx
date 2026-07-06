const VARIANTS = {
  primary: "bg-accent text-bg hover:bg-accent-hover",
  secondary: "border border-border text-ink hover:bg-surface-hover",
  danger: "bg-priority-high text-ink hover:opacity-90",
  ghost: "text-ink-muted hover:bg-surface-hover hover:text-ink",
};

export default function Button({
  children,
  variant = "primary",
  className = "",
  as: Component = "button",
  ...props
}) {
  return (
    <Component
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
      {...props}
    >
      {children}
    </Component>
  );
}

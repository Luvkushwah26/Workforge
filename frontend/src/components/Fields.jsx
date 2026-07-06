export function Field({ label, children }) {
  return (
    <label className="block">
      {label && <span className="mb-1.5 block text-sm font-medium text-ink">{label}</span>}
      {children}
    </label>
  );
}

const baseClasses =
  "w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink placeholder:text-ink-faint focus:border-accent";

export function Input(props) {
  return <input className={baseClasses} {...props} />;
}

export function Textarea(props) {
  return <textarea className={`${baseClasses} min-h-24 resize-y`} {...props} />;
}

export function Select({ children, ...props }) {
  return (
    <select className={baseClasses} {...props}>
      {children}
    </select>
  );
}

import { cloneElement, isValidElement, useId } from "react";

export function Field({ label, children }) {
  const generatedId = useId();
  const id = children?.props?.id || generatedId;
  return (
    <div className="block">
      {label && <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink">{label}</label>}
      {isValidElement(children) ? cloneElement(children, { id }) : children}
    </div>
  );
}

const baseClasses =
  "w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink placeholder:text-ink-faint focus:border-accent";

export function Input({ className = "", ...props }) {
  return <input className={`${baseClasses} ${className}`} {...props} />;
}

export function Textarea({ className = "", ...props }) {
  return <textarea className={`${baseClasses} min-h-24 resize-y ${className}`} {...props} />;
}

export function Select({ children, className = "", ...props }) {
  return (
    <select className={`${baseClasses} ${className}`} {...props}>
      {children}
    </select>
  );
}

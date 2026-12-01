export default function PageHeader({ title, subtitle, action, stackOnMobile = false }) {
  return (
    <div className={`mb-6 flex items-start justify-between gap-4 ${stackOnMobile ? "flex-col sm:flex-row" : ""}`}>
      <div>
        <h1 className="font-display text-xl font-semibold text-ink">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-ink-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

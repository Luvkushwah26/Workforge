import { initials } from "../utils/format";

const PALETTE = ["#E8A33D", "#5B9FE8", "#34C795", "#EF5B5B", "#A78BFA", "#F0B558"];

function colorFor(name = "") {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  return PALETTE[Math.abs(hash) % PALETTE.length];
}

export default function Avatar({ name, size = 28 }) {
  if (!name) {
    return (
      <div
        className="flex shrink-0 items-center justify-center rounded-full border border-dashed border-border text-ink-faint"
        style={{ width: size, height: size, fontSize: size * 0.4 }}
        title="Unassigned"
      >
        —
      </div>
    );
  }

  return (
    <div
      className="flex shrink-0 items-center justify-center rounded-full font-semibold text-bg"
      style={{ width: size, height: size, fontSize: size * 0.4, backgroundColor: colorFor(name) }}
      title={name}
    >
      {initials(name)}
    </div>
  );
}

import { RecordForm } from "./ResourceUI";
import { humanize } from "../utils/resourceFormat";

export default function ReviewDialog({ endpoint, status, subject, onClose, onSaved }) {
  return <RecordForm title={`${humanize(status)}: ${subject}`} fields={[{ key: "note", label: "Review note", type: "textarea", required: true, maxLength: 5000 }]} extra={{ status }} endpoint={endpoint} onClose={onClose} onSaved={onSaved} />;
}

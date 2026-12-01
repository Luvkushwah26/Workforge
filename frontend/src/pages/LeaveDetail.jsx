import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { humanize, localDate } from "../utils/resourceFormat";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { ConfirmAction, EntityActivity, ResourceState } from "../components/ResourceUI";
import ReviewDialog from "../components/ReviewDialog";

export default function LeaveDetail() {
  const { id } = useParams(); const { can, user } = useAuth(); const [action, setAction] = useState(null); const [revision, setRevision] = useState(0);
  const resource = useResource(can("leave.view") ? `/leave-requests/${id}` : null); const me = useResource("/employees/me"); const row = resource.data;
  const leaveType = useResource(row ? `/leave-types/${row.leave_type_id}` : null);
  const saved = () => { setAction(null); setRevision((value) => value + 1); resource.reload(); };
  if (!can("leave.view")) return <p role="alert">You do not have permission to view leave.</p>;
  return <div><Link className="mb-4 inline-block text-sm text-accent" to="/leave">Leave / Request</Link><ResourceState resource={resource}>{row && <><PageHeader stackOnMobile title={`Leave #${row.id}`} subtitle={humanize(row.status)} action={<div className="flex flex-wrap gap-3">{row.status === "pending" && can("leave.manage") && row.requested_by !== user.id && row.employee_id !== me.data?.id && <><Button onClick={() => setAction("approved")}>Approve Leave</Button><Button variant="secondary" onClick={() => setAction("rejected")}>Reject Leave</Button></>}{["pending", "approved"].includes(row.status) && <Button variant="secondary" onClick={() => setAction("cancel")}>Cancel Leave</Button>}</div>} />
    <dl className="mb-6 grid gap-5 rounded-xl border border-border bg-surface p-6 sm:grid-cols-2"><div><dt className="text-xs text-ink-muted">Employee</dt><dd><Link to={`/employees/${row.employee_id}`} className="text-accent">Employee #{row.employee_id}</Link></dd></div><div><dt className="text-xs text-ink-muted">Leave type</dt><dd>{leaveType.data?.name || `Type #${row.leave_type_id}`}</dd></div><div><dt className="text-xs text-ink-muted">Dates (inclusive)</dt><dd>{row.start_date} → {row.end_date}</dd></div><div className="sm:col-span-2"><dt className="text-xs text-ink-muted">Reason</dt><dd className="whitespace-pre-wrap break-words text-sm">{row.reason}</dd></div>{row.reviewed_by && <><div><dt className="text-xs text-ink-muted">Reviewed by</dt><dd>User #{row.reviewed_by} · {localDate(row.reviewed_at)}</dd></div><div><dt className="text-xs text-ink-muted">Review note</dt><dd className="whitespace-pre-wrap break-words text-sm">{row.review_note}</dd></div></>}</dl>
    <h2 className="mb-4 font-semibold">Request activity</h2><EntityActivity key={revision} type="leave_request" id={Number(id)} />
    {["approved", "rejected"].includes(action) && <ReviewDialog status={action} subject={`Leave #${id}`} endpoint={`/leave-requests/${id}/review`} onClose={() => setAction(null)} onSaved={saved} />}
    {action === "cancel" && <ConfirmAction title="Cancel leave" message="Cancel this leave request? The original request, review and activity history will be retained." endpoint={`/leave-requests/${id}/cancel`} onClose={() => setAction(null)} onSaved={saved} />}
  </>}</ResourceState></div>;
}

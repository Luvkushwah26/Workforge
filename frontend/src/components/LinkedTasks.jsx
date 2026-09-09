import { useState } from "react";
import { Link } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import { humanize, localDate } from "../utils/resourceFormat";
import { DataTable, Pagination, ResourceState } from "./ResourceUI";

export default function LinkedTasks({ userId }) {
  const [offset, setOffset] = useState(0); const resource = useResource(userId ? "/tasks/" : null, { assigned_to: userId, offset, limit: 25 });
  return <section><div className="mb-4 flex justify-between gap-3"><h2 className="font-semibold">Assigned tasks</h2><Link className="text-sm text-accent" to={`/tasks?assigned_to=${userId}`}>Manage tasks</Link></div><ResourceState resource={resource} empty="No tasks assigned."><DataTable rows={resource.data?.items || []} columns={[{ key: "title", label: "Task", render: (row) => <Link className="text-accent" to={`/tasks/${row.id}`}>{row.title}</Link> }, { key: "status", label: "Status", render: (row) => humanize(row.status) }, { key: "deadline", label: "Deadline", render: (row) => localDate(row.deadline) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></section>;
}

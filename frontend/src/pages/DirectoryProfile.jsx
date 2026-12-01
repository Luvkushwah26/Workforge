import { Link, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import PageHeader from "../components/PageHeader";
import { ResourceState } from "../components/ResourceUI";
import LinkedTasks from "../components/LinkedTasks";

export default function DirectoryProfile() {
  const { id } = useParams(); const { user, can } = useAuth(); const resource = useResource(`/directory/users/${id}`); const row = resource.data;
  return <ResourceState resource={resource}>{row && <><PageHeader title={row.name} subtitle="WorkForge user directory" /><div className="mb-6 flex gap-4 text-sm">{row.id === user.id && <Link className="text-accent" to="/profile">My account</Link>}{row.employee_id && <Link className="text-accent" to={`/employees/${row.employee_id}`}>Employee profile</Link>}</div>{can("tasks.view") && <LinkedTasks userId={row.id} />}</>}</ResourceState>;
}

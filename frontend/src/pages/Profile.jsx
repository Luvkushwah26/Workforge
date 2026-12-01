import { useAuth } from "../hooks/useAuth";
import PageHeader from "../components/PageHeader";
import Avatar from "../components/Avatar";
import LinkedTasks from "../components/LinkedTasks";
import { EntityActivity } from "../components/ResourceUI";

export default function Profile() {
  const { user, can } = useAuth();
  return <div className="mx-auto max-w-3xl"><PageHeader title="Profile" />
    <div className="mb-6 flex items-center gap-4 rounded-xl border border-border bg-surface p-6">
      <Avatar name={user.name} size={56} /><div className="min-w-0 break-words"><h2 className="font-display text-lg font-semibold">{user.name}</h2><p className="text-sm text-ink-muted">@{user.username} · {user.email}</p><span className="text-xs capitalize text-ink-muted">{user.role}</span></div>
    </div>
    {can("tasks.view") && <LinkedTasks userId={user.id} />}
    <section className="mt-8"><h2 className="mb-4 font-semibold">My recorded activity</h2><EntityActivity actorId={user.id} /></section>
  </div>;
}

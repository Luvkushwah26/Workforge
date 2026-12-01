import { useEffect, useRef, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { ArrowLeft, Paperclip, Send, Trash2, Download } from "lucide-react";
import {
  getTask,
  updateTask,
  deleteTask,
  listComments,
  addComment,
  listAttachments,
  uploadAttachment,
  downloadAttachment,
  deleteAttachment,
} from "../services/tasks";
import { useAuth } from "../hooks/useAuth";
import { SearchSelect, RecordForm } from "../components/ResourceUI";
import { errorMessage } from "../utils/errors";
import Button from "../components/Button";
import { Select, Textarea } from "../components/Fields";
import Avatar from "../components/Avatar";
import TaskExtensions from "../components/TaskExtensions";
import { formatDateTime, formatFileSize, isOverdue } from "../utils/format";

export default function TaskDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, can } = useAuth();

  const [task, setTask] = useState(null);
  const [comments, setComments] = useState([]);
  const [attachments, setAttachments] = useState([]);
  const [newComment, setNewComment] = useState("");
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [commentOffset, setCommentOffset] = useState(0);
  const [attachmentOffset, setAttachmentOffset] = useState(0);
  const fileInputRef = useRef(null);

  const canManage = can("tasks.edit") && (can("tasks.manage") || task?.created_by === user.id || task?.assigned_to === user.id);
  const canDelete = can("tasks.delete") && (can("tasks.manage") || task?.created_by === user.id);

  useEffect(() => {
    let active = true; setError(""); setTask(null); setComments([]); setAttachments([]); setCommentOffset(0); setAttachmentOffset(0);
    Promise.all([getTask(id), listComments(id, { limit: 100 }), listAttachments(id, { limit: 100 })]).then(([task, comments, attachments]) => { if (active) { setTask(task); setComments(comments); setAttachments(attachments); } }).catch((err) => { if (active) setError(errorMessage(err)); });
    return () => { active = false; };
  }, [id]);

  async function handleFieldChange(field, value) {
    setError(""); setBusy(true);
    try { const normalized = field === "deadline" && value ? new Date(`${value}T23:59:00`).toISOString() : ["project_id", "category_id", "assigned_to"].includes(field) && value ? Number(value) : value || null; const updated = await updateTask(id, { [field]: normalized }); setTask(updated); }
    catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  async function changePage(kind, offset) {
    setBusy(true); setError("");
    try { const rows = await (kind === "comments" ? listComments : listAttachments)(id, { offset, limit: 100 }); if (kind === "comments") { setComments(rows); setCommentOffset(offset); } else { setAttachments(rows); setAttachmentOffset(offset); } }
    catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  async function handleAddComment(e) {
    e.preventDefault();
    if (!newComment.trim()) return;
    setBusy(true); setError(""); try { const comment = await addComment(id, newComment.trim()); setComments([...comments, comment]); setNewComment(""); } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const attachment = await uploadAttachment(id, file);
      setAttachments([...attachments, attachment]);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      e.target.value = "";
    }
  }

  async function handleDeleteAttachment(attachmentId) {
    if (!confirm("Remove this attachment?")) return;
    try { await deleteAttachment(attachmentId); setAttachments(attachments.filter((a) => a.id !== attachmentId)); } catch (err) { setError(errorMessage(err)); }
  }

  async function handleDeleteTask() {
    if (!confirm("Delete this task permanently?")) return;
    try { await deleteTask(id); navigate("/tasks"); } catch (err) { setError(errorMessage(err)); }
  }

  if (!task) return <p role={error ? "alert" : "status"} className="text-ink-muted">{error || "Loading task…"}</p>;

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/tasks" className="mb-4 inline-flex items-center gap-1.5 text-sm text-ink-muted hover:text-ink">
        <ArrowLeft size={15} /> Back to tasks
      </Link>

      {error && <p role="alert" className="mb-4 text-priority-high">{error}</p>}
      <div className="rounded-xl border border-border bg-surface p-6">
        <div className="flex items-start justify-between gap-4">
          <h1 className="font-display text-lg font-semibold text-ink">{task.title}</h1>
          {canDelete && (
            <button
              onClick={handleDeleteTask}
              className="rounded-md p-1.5 text-ink-faint transition hover:bg-surface-hover hover:text-priority-high"
              aria-label="Delete task"
            >
              <Trash2 size={16} />
            </button>
          )}
        </div>

        {canManage && <Button variant="secondary" onClick={() => setEditing(true)}>Edit title and description</Button>}
        {task.client_id && can("clients.view") && <Link className="ml-3 text-sm text-accent" to={`/clients/${task.client_id}`}>Open client</Link>}
        {task.description && <p className="mt-2 whitespace-pre-wrap text-sm text-ink-muted">{task.description}</p>}

        <div className="mt-5 grid grid-cols-1 gap-4 border-t border-border pt-5 sm:grid-cols-3">
          <FieldGroup label="Status">
            <Select
              aria-label="Status"
              value={task.status}
              disabled={busy || !canManage}
              onChange={(e) => handleFieldChange("status", e.target.value)}
            >
              <option value="todo">Todo</option>
              <option value="in_progress">In Progress</option>
              <option value="done">Done</option>
            </Select>
          </FieldGroup>

          <FieldGroup label="Priority">
            <Select
              aria-label="Priority"
              value={task.priority}
              disabled={busy || !canManage}
              onChange={(e) => handleFieldChange("priority", e.target.value)}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </Select>
          </FieldGroup>

          <SearchSelect label="Assignee" endpoint="/directory/users" value={task.assigned_to} disabled={busy || !canManage || !can("tasks.assign")} required={false} onChange={(value) => handleFieldChange("assigned_to", value)} />

          <SearchSelect label="Project" endpoint="/projects/" value={task.project_id} disabled={busy || !canManage} required={true} onChange={(value) => handleFieldChange("project_id", value)} />

          <SearchSelect label="Category" endpoint="/categories/" value={task.category_id} disabled={busy || !canManage} required={false} onChange={(value) => handleFieldChange("category_id", value)} />

          <FieldGroup label="Deadline">
            <input
              aria-label="Deadline"
              type="date"
              disabled={busy || !canManage}
              value={task.deadline ? task.deadline.slice(0, 10) : ""}
              onChange={(e) => handleFieldChange("deadline", e.target.value)}
              className={`w-full rounded-lg border bg-bg px-3 py-2 text-sm focus:border-accent ${
                isOverdue(task) ? "border-priority-high text-priority-high" : "border-border text-ink"
              }`}
            />
          </FieldGroup>
        </div>

        <p className="mt-4 text-xs text-ink-faint">
          Created by {task.creator?.name} on {formatDateTime(task.created_at)} · Last updated{" "}
          {formatDateTime(task.updated_at)}
        </p>
      </div>

      {editing && <RecordForm title="Edit task" fields={[{ key: "title", label: "Title", required: true }, { key: "description", label: "Description", type: "textarea" }]} initial={task} endpoint={`/tasks/${id}`} method="put" onClose={() => setEditing(false)} onSaved={(row) => { setTask(row); setEditing(false); }} />}
      <TaskExtensions task={task} />
      <div className="mt-5 rounded-xl border border-border bg-surface p-6">
        <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-ink">
          <Paperclip size={15} /> Attachments
        </h2>
        {attachments.length > 0 && (
          <ul className="mb-3 space-y-1.5">
            {attachments.map((a) => (
              <li
                key={a.id}
                className="flex items-center justify-between rounded-lg border border-border px-3 py-2 text-sm"
              >
                <div className="min-w-0">
                  <p className="truncate text-ink">{a.original_filename}</p>
                  <p className="text-xs text-ink-faint">{formatFileSize(a.file_size)}</p>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    onClick={() => downloadAttachment(a.id, a.original_filename).catch((err) => setError(errorMessage(err)))}
                    className="rounded-md p-1.5 text-ink-muted hover:bg-surface-hover hover:text-ink"
                    aria-label={`Download ${a.original_filename}`}
                  >
                    <Download size={14} />
                  </button>
                  {(a.uploaded_by === user.id || can("tasks.manage")) && <button
                    onClick={() => handleDeleteAttachment(a.id)}
                    className="rounded-md p-1.5 text-ink-faint hover:bg-surface-hover hover:text-priority-high"
                    aria-label={`Delete ${a.original_filename}`}
                  >
                    <Trash2 size={14} />
                  </button>}
                </div>
              </li>
            ))}
          </ul>
        )}
        <input ref={fileInputRef} type="file" onChange={handleUpload} className="hidden" />
        {(attachmentOffset > 0 || attachments.length >= 100) && <div className="mb-3 flex gap-3"><Button variant="secondary" disabled={busy || !attachmentOffset} onClick={() => changePage("attachments", Math.max(0, attachmentOffset - 100))}>Previous attachments</Button><Button variant="secondary" disabled={busy || attachments.length < 100} onClick={() => changePage("attachments", attachmentOffset + 100)}>More attachments</Button></div>}
        <Button variant="secondary" onClick={() => fileInputRef.current?.click()}>
          <Paperclip size={15} /> Attach a file
        </Button>
        <p className="mt-1.5 text-xs text-ink-faint">Images, PDF, ZIP, or documents up to 10 MB.</p>
      </div>

      <div className="mt-5 rounded-xl border border-border bg-surface p-6">
        <h2 className="mb-3 font-display text-sm font-semibold text-ink">
          Comments {comments.length > 0 && `(${comments.length})`}
        </h2>
        <ul className="mb-4 space-y-3">
          {comments.map((comment) => {
            const author = { name: comment.author_name || `User #${comment.user_id}` };
            return (
              <li key={comment.id} className="flex gap-3">
                <Avatar name={author?.name} size={28} />
                <div className="min-w-0 flex-1 rounded-lg bg-bg px-3 py-2">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-sm font-medium text-ink">{author?.name || "Unknown"}</span>
                    <span className="shrink-0 text-xs text-ink-faint">{formatDateTime(comment.created_at)}</span>
                  </div>
                  <p className="mt-0.5 whitespace-pre-wrap text-sm text-ink-muted">{comment.content}</p>
                </div>
              </li>
            );
          })}
        </ul>
        {(commentOffset > 0 || comments.length >= 100) && <div className="mb-3 flex gap-3"><Button variant="secondary" disabled={busy || !commentOffset} onClick={() => changePage("comments", Math.max(0, commentOffset - 100))}>Previous comments</Button><Button variant="secondary" disabled={busy || comments.length < 100} onClick={() => changePage("comments", commentOffset + 100)}>More comments</Button></div>}
        <form onSubmit={handleAddComment} className="flex gap-2">
          <Textarea
            aria-label="Add a comment"
            maxLength={20000}
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            placeholder="Add a comment…"
            className="min-h-0 flex-1"
            rows={1}
          />
          <Button type="submit" disabled={busy} aria-label="Send comment" className="self-end">
            <Send size={15} />
          </Button>
        </form>
      </div>
    </div>
  );
}

function FieldGroup({ label, children }) {
  return (
    <div>
      <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-ink-faint">{label}</p>
      {children}
    </div>
  );
}

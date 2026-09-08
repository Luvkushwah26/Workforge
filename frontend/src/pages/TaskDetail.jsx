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
import { listProjects } from "../services/projects";
import { listCategories } from "../services/categories";
import { listUsers } from "../services/users";
import { useAuth } from "../hooks/useAuth";
import Button from "../components/Button";
import { Select, Textarea } from "../components/Fields";
import Avatar from "../components/Avatar";
import TaskExtensions from "../components/TaskExtensions";
import { formatDateTime, formatFileSize, isOverdue } from "../utils/format";

export default function TaskDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [task, setTask] = useState(null);
  const [projects, setProjects] = useState([]);
  const [categories, setCategories] = useState([]);
  const [users, setUsers] = useState([]);
  const [comments, setComments] = useState([]);
  const [attachments, setAttachments] = useState([]);
  const [newComment, setNewComment] = useState("");
  const fileInputRef = useRef(null);

  const canManage = user.role === "admin" || user.role === "manager" || task?.created_by === user.id;

  function loadTask() {
    return getTask(id).then(setTask);
  }

  useEffect(() => {
    loadTask();
    listComments(id).then(setComments);
    listAttachments(id).then(setAttachments);
    listProjects().then(setProjects);
    listCategories().then(setCategories);
    listUsers().then(setUsers);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function handleFieldChange(field, value) {
    const updated = await updateTask(id, { [field]: value || null });
    setTask(updated);
  }

  async function handleAddComment(e) {
    e.preventDefault();
    if (!newComment.trim()) return;
    const comment = await addComment(id, newComment.trim());
    setComments([...comments, comment]);
    setNewComment("");
  }

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const attachment = await uploadAttachment(id, file);
      setAttachments([...attachments, attachment]);
    } catch (err) {
      alert(err.response?.data?.detail || "Upload failed.");
    } finally {
      e.target.value = "";
    }
  }

  async function handleDeleteAttachment(attachmentId) {
    if (!confirm("Remove this attachment?")) return;
    await deleteAttachment(attachmentId);
    setAttachments(attachments.filter((a) => a.id !== attachmentId));
  }

  async function handleDeleteTask() {
    if (!confirm("Delete this task permanently?")) return;
    await deleteTask(id);
    navigate("/tasks");
  }

  if (!task) return <p className="text-ink-muted">Loading task…</p>;

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/tasks" className="mb-4 inline-flex items-center gap-1.5 text-sm text-ink-muted hover:text-ink">
        <ArrowLeft size={15} /> Back to tasks
      </Link>

      <div className="rounded-xl border border-border bg-surface p-6">
        <div className="flex items-start justify-between gap-4">
          <h1 className="font-display text-lg font-semibold text-ink">{task.title}</h1>
          {canManage && (
            <button
              onClick={handleDeleteTask}
              className="rounded-md p-1.5 text-ink-faint transition hover:bg-surface-hover hover:text-priority-high"
              aria-label="Delete task"
            >
              <Trash2 size={16} />
            </button>
          )}
        </div>

        {task.description && <p className="mt-2 whitespace-pre-wrap text-sm text-ink-muted">{task.description}</p>}

        <div className="mt-5 grid grid-cols-2 gap-4 border-t border-border pt-5 sm:grid-cols-3">
          <FieldGroup label="Status">
            <Select
              value={task.status}
              disabled={!canManage && task.assigned_to !== user.id}
              onChange={(e) => handleFieldChange("status", e.target.value)}
            >
              <option value="todo">Todo</option>
              <option value="in_progress">In Progress</option>
              <option value="done">Done</option>
            </Select>
          </FieldGroup>

          <FieldGroup label="Priority">
            <Select
              value={task.priority}
              disabled={!canManage}
              onChange={(e) => handleFieldChange("priority", e.target.value)}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </Select>
          </FieldGroup>

          <FieldGroup label="Assignee">
            <Select
              value={task.assigned_to || ""}
              disabled={!canManage}
              onChange={(e) => handleFieldChange("assigned_to", e.target.value)}
            >
              <option value="">Unassigned</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>{u.name}</option>
              ))}
            </Select>
          </FieldGroup>

          <FieldGroup label="Project">
            <Select
              value={task.project_id}
              disabled={!canManage}
              onChange={(e) => handleFieldChange("project_id", e.target.value)}
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </Select>
          </FieldGroup>

          <FieldGroup label="Category">
            <Select
              value={task.category_id || ""}
              disabled={!canManage}
              onChange={(e) => handleFieldChange("category_id", e.target.value)}
            >
              <option value="">None</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </Select>
          </FieldGroup>

          <FieldGroup label="Deadline">
            <input
              type="date"
              disabled={!canManage}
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
                    onClick={() => downloadAttachment(a.id, a.original_filename)}
                    className="rounded-md p-1.5 text-ink-muted hover:bg-surface-hover hover:text-ink"
                    aria-label={`Download ${a.original_filename}`}
                  >
                    <Download size={14} />
                  </button>
                  <button
                    onClick={() => handleDeleteAttachment(a.id)}
                    className="rounded-md p-1.5 text-ink-faint hover:bg-surface-hover hover:text-priority-high"
                    aria-label={`Delete ${a.original_filename}`}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
        <input ref={fileInputRef} type="file" onChange={handleUpload} className="hidden" />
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
            const author = users.find((u) => u.id === comment.user_id);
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
        <form onSubmit={handleAddComment} className="flex gap-2">
          <Textarea
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            placeholder="Add a comment…"
            className="min-h-0 flex-1"
            rows={1}
          />
          <Button type="submit" className="self-end">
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

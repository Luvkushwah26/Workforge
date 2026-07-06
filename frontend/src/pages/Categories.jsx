import { useEffect, useState } from "react";
import { Plus, Trash2, Tag } from "lucide-react";
import { listCategories, createCategory, deleteCategory } from "../services/categories";
import { useAuth } from "../hooks/useAuth";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input } from "../components/Fields";

export default function Categories() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newName, setNewName] = useState("");
  const [error, setError] = useState("");

  function refresh() {
    return listCategories().then(setCategories);
  }

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, []);

  async function handleAdd(e) {
    e.preventDefault();
    if (!newName.trim()) return;
    setError("");
    try {
      await createCategory(newName.trim());
      setNewName("");
      refresh();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not create category.");
    }
  }

  async function handleDelete(id) {
    if (!confirm("Delete this category? Tasks using it will keep their history but lose the label.")) return;
    await deleteCategory(id);
    refresh();
  }

  return (
    <div>
      <PageHeader
        title="Categories"
        subtitle="How tasks get grouped across every project."
      />

      {isAdmin && (
        <form onSubmit={handleAdd} className="mb-5 flex gap-2">
          <Input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="New category name"
            className="max-w-xs"
          />
          <Button type="submit">
            <Plus size={16} /> Add
          </Button>
        </form>
      )}
      {error && <p className="mb-4 text-sm text-priority-high">{error}</p>}

      {loading ? (
        <p className="text-ink-muted">Loading categories…</p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-border bg-surface">
          <ul className="divide-y divide-border">
            {categories.map((category) => (
              <li key={category.id} className="flex items-center justify-between px-5 py-3">
                <span className="flex items-center gap-2.5 text-sm text-ink">
                  <Tag size={15} className="text-ink-faint" />
                  {category.name}
                  {category.is_default && (
                    <span className="rounded-full bg-surface-hover px-2 py-0.5 text-xs text-ink-muted">
                      default
                    </span>
                  )}
                </span>
                {isAdmin && !category.is_default && (
                  <button
                    onClick={() => handleDelete(category.id)}
                    className="rounded-md p-1 text-ink-faint transition hover:bg-surface-hover hover:text-priority-high"
                    aria-label={`Delete ${category.name}`}
                  >
                    <Trash2 size={15} />
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

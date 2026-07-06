import api from "./api";

export async function listCategories() {
  const { data } = await api.get("/categories/");
  return data;
}

export async function createCategory(name) {
  const { data } = await api.post("/categories/", { name });
  return data;
}

export async function deleteCategory(id) {
  await api.delete(`/categories/${id}`);
}

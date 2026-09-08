export function errorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (Array.isArray(detail)) return detail.map((item) => `${item.loc?.slice(1).join(" → ")}: ${item.msg}`).join("; ");
  return typeof detail === "string" ? detail : "Something went wrong. Please try again.";
}

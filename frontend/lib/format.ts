export function formatTime(value?: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function formatDate(value?: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString([], {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function prettyKey(key: string): string {
  return key.replaceAll("_", " ");
}

export function displayName(name?: string | null, email?: string | null): string {
  if (name && name.trim()) return name.trim();
  if (email) return email.split("@")[0];
  return "Customer";
}

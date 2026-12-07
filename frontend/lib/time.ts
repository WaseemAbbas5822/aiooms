// The API sends UTC times without a "Z", which browsers would read as local time.
export const parseTime = (iso: string | null) => (iso ? new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z") : null);

export function ago(iso: string | null) {
  const d = parseTime(iso);
  if (!d) return "";
  const m = Math.floor((Date.now() - d.getTime()) / 60000);
  if (m < 1) return "now";
  if (m < 60) return `${m}m`;
  if (m < 1440) return `${Math.floor(m / 60)}h`;
  return m < 2880 ? "Yesterday" : d.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

export const clock = (iso: string | null) =>
  parseTime(iso)?.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }) ?? "";

export function timeAgo(iso) {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 30) return `${days} days ago`;
  const months = Math.floor(days / 30);
  return months === 1 ? "a month ago" : `${months} months ago`;
}

export function experienceLabel(years) {
  if (!years) return "Freshers welcome";
  return years === 1 ? "1+ year experience" : `${years}+ years experience`;
}

export const JOB_TYPES = ["full-time", "internship", "contract", "part-time"];
export const WORK_MODES = ["onsite", "hybrid", "remote"];

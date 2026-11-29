import { reports, reportsById } from "./library";

export const organizationKey = "rsed-report-organization";
const defaultCategories = [...new Set(reports.map(report => report.category))]
  .sort((a, b) => a.localeCompare(b, "vi"));

export function readOrganization() {
  try {
    const stored = JSON.parse(localStorage.getItem(organizationKey));
    const order = Array.isArray(stored?.order)
      ? stored.order.filter(name => typeof name === "string" && name.trim())
      : [];
    const categories = [...new Set([...order, ...defaultCategories])];
    const assignments = Object.fromEntries(
      Object.entries(stored?.assignments ?? {})
        .filter(([id, names]) => reportsById.has(id) && Array.isArray(names))
        .map(([id, names]) => [id, [...new Set(names.filter(name => categories.includes(name)))]]),
    );
    return { order: categories, assignments };
  } catch {
    return { order: defaultCategories, assignments: {} };
  }
}

export function reportCategories(organization, report) {
  const assigned = organization.assignments[report.id] ?? [report.category];
  return organization.order.filter(name => assigned.includes(name));
}

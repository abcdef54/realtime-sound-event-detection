import { reports, reportsById, tags } from "./library";

export const organizationKey = "rsed-report-organization";
const tagNames = Object.keys(tags);
// Tags come first: the library lists a report under its first category, so tagged reports are gathered there.
const defaultCategories = [...new Set([...tagNames, ...[...new Set(reports.map(report => report.category))]
  .sort((a, b) => a.localeCompare(b, "vi"))])];

export function readOrganization() {
  try {
    const stored = JSON.parse(localStorage.getItem(organizationKey));
    const order = Array.isArray(stored?.order)
      ? stored.order.filter(name => typeof name === "string" && name.trim())
      : [];
    // A tag this browser has not seen yet goes first, and onto reports it tags that already have saved categories.
    const newTags = stored ? tagNames.filter(name => !order.includes(name)) : [];
    const categories = [...new Set([...newTags, ...order, ...defaultCategories])];
    const assignments = Object.fromEntries(
      Object.entries(stored?.assignments ?? {})
        .filter(([id, names]) => reportsById.has(id) && Array.isArray(names))
        .map(([id, names]) => [id, [...names, ...newTags.filter(name => tags[name].includes(id))]])
        .map(([id, names]) => [id, [...new Set(names.filter(name => categories.includes(name)))]]),
    );
    return { order: categories, assignments };
  } catch {
    return { order: defaultCategories, assignments: {} };
  }
}

export function reportCategories(organization, report) {
  const assigned = organization.assignments[report.id] ?? report.categories;
  return organization.order.filter(name => assigned.includes(name));
}

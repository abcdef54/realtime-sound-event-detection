import { reportsById, tagGroups, tags } from "./library";

export const organizationKey = "rsed-report-organization";
// The library lists a report under its first category in this order, so Model Version comes before the folders.
const defaultCategories = [...new Set(tagGroups.flatMap(([, names]) => names))];

export function readOrganization() {
  try {
    const stored = JSON.parse(localStorage.getItem(organizationKey));
    const order = Array.isArray(stored?.order)
      ? [...new Set(stored.order.filter(name => typeof name === "string" && name.trim()))]
      : [];
    // A built-in category this browser has not seen yet goes after the nearest earlier one it has, keeping the
    // default order, and onto the reports it tags that already have saved categories.
    const added = [];
    defaultCategories.forEach((name, i) => {
      if (order.includes(name)) return;
      const previous = defaultCategories.slice(0, i).findLast(other => order.includes(other));
      order.splice(previous ? order.indexOf(previous) + 1 : 0, 0, name);
      added.push(name);
    });
    const newTags = stored ? added.filter(name => tags[name]) : [];
    const assignments = Object.fromEntries(
      Object.entries(stored?.assignments ?? {})
        .filter(([id, names]) => reportsById.has(id) && Array.isArray(names))
        .map(([id, names]) => [id, [...names, ...newTags.filter(name => tags[name].includes(id))]])
        .map(([id, names]) => [id, [...new Set(names.filter(name => order.includes(name)))]]),
    );
    return { order, assignments };
  } catch {
    return { order: defaultCategories, assignments: {} };
  }
}

export function reportCategories(organization, report) {
  const assigned = organization.assignments[report.id] ?? report.categories;
  return organization.order.filter(name => assigned.includes(name));
}

// A report passes the tag filter when it has every selected tag ("all") or at least one ("any").
export function matchesTags(assigned, selected, mode) {
  if (!selected.length) return true;
  return mode === "any" ? selected.some(name => assigned.includes(name)) : selected.every(name => assigned.includes(name));
}

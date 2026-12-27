/* UI affordances only. Django remains the authority for every protected operation. */
window.RoleCatalog = Object.freeze({
  roles: ["COMPANY_ADMIN", "CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR", "STOREKEEPER", "WORKER", "INSPECTOR"],
  labels: { COMPANY_ADMIN: "Company administrator", CIVIL_ENGINEER: "Civil engineer", SITE_ENGINEER: "Site engineer", SITE_SUPERVISOR: "Site supervisor", STOREKEEPER: "Storekeeper", WORKER: "Worker", INSPECTOR: "Inspector" },
  pages: ["Dashboard", "Companies", "Sites", "Workers", "Attendance", "Inventory", "Progress", "Issues", "Inspections", "Reports", "Notifications", "Profile"],
  // The current backend exposes memberships to company admins, but not a signed-in user's own memberships.
  // Avoid fabricating a role; the API still checks every read and write.
  allowed(page, admin) { return page !== "Users"; }
});

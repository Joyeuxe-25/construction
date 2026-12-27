/* UI affordances only. Django remains authoritative for every protected operation. */
window.RoleCatalog = Object.freeze({
  roles: ["COMPANY_ADMIN", "CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR", "STOREKEEPER", "WORKER", "INSPECTOR"],
  labels: { COMPANY_ADMIN: "Company administrator", CIVIL_ENGINEER: "Civil engineer", SITE_ENGINEER: "Site engineer", SITE_SUPERVISOR: "Site supervisor", STOREKEEPER: "Storekeeper", WORKER: "Worker", INSPECTOR: "Inspector" },
  pages: ["Dashboard", "Companies", "Sites", "Workers", "Attendance", "Inventory", "Progress", "Issues", "Inspections", "Reports", "Notifications", "Profile"],
  allowed(page, memberships = [], assignments = []) {
    const roles = new Set([
      ...memberships.filter(item => item.status === "ACTIVE").map(item => item.role),
      ...assignments.filter(item => item.status === "ACTIVE").map(item => item.site_role)
    ]);
    if (["Dashboard", "Companies", "Sites", "Profile", "Notifications"].includes(page)) return true;
    if (roles.has("COMPANY_ADMIN")) return true;
    const pageRoles = {
      Workers: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR"],
      Attendance: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR", "WORKER"],
      Inventory: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR", "STOREKEEPER"],
      Progress: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR"],
      Issues: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR"],
      Inspections: ["CIVIL_ENGINEER", "SITE_ENGINEER", "INSPECTOR"],
      Reports: ["CIVIL_ENGINEER", "SITE_ENGINEER", "SITE_SUPERVISOR", "STOREKEEPER", "INSPECTOR"]
    };
    return (pageRoles[page] || []).some(role => roles.has(role));
  }
});

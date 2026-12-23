"""Every permission code lives here. Routes ask for ONE code; the role_permissions table says who has it."""
import uuid
from dataclasses import dataclass

DASHBOARD_VIEW = "dashboard.view"
JOBS_READ_ALL = "jobs.read_all"
JOBS_READ_OWN = "jobs.read_own"
JOBS_WRITE = "jobs.write"
JOBS_ASSIGN = "jobs.assign"
JOBS_STATUS = "jobs.status"
LINES_WRITE = "lines.write"
PAYMENTS_WRITE = "payments.write"
INVENTORY_READ = "inventory.read"
INVENTORY_WRITE = "inventory.write"
USERS_MANAGE = "users.manage"
AUDIT_READ = "audit.read"
KB_MANAGE = "kb.manage"

LABELS = {
    DASHBOARD_VIEW: "View the dashboard", JOBS_READ_ALL: "View all jobs", JOBS_READ_OWN: "View your own jobs",
    JOBS_WRITE: "Create and edit jobs, customers and vehicles", JOBS_ASSIGN: "Assign a mechanic", JOBS_STATUS: "Change job status",
    LINES_WRITE: "Add or remove job lines", PAYMENTS_WRITE: "Take payment and print invoices", INVENTORY_READ: "View inventory",
    INVENTORY_WRITE: "Receive or adjust stock and manage suppliers", USERS_MANAGE: "Manage users", AUDIT_READ: "View the audit log",
    KB_MANAGE: "Manage the knowledge base (manuals and policies)",
}
ALL = list(LABELS)
ROLE_PERMISSIONS = {
    "Owner": [DASHBOARD_VIEW, JOBS_READ_ALL, JOBS_WRITE, JOBS_ASSIGN, JOBS_STATUS, LINES_WRITE, PAYMENTS_WRITE, INVENTORY_READ, INVENTORY_WRITE, USERS_MANAGE, AUDIT_READ, KB_MANAGE],
    "Advisor": [DASHBOARD_VIEW, JOBS_READ_ALL, JOBS_WRITE, JOBS_ASSIGN, JOBS_STATUS, LINES_WRITE, PAYMENTS_WRITE, INVENTORY_READ],
    "Mechanic": [JOBS_READ_OWN, JOBS_STATUS, LINES_WRITE, INVENTORY_READ],
}


@dataclass(frozen=True)
class Principal:
    """The logged-in user as the rest of the app sees them (loaded from the database on every request)."""
    id: uuid.UUID
    name: str
    email: str
    role: str
    permissions: frozenset
    must_change: bool = False

    def can(self, code: str) -> bool:
        return code in self.permissions

"""Pydantic models. Requests validate with friendly messages; responses fix the shape the React app relies on."""
import re
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, field_validator

REG = re.compile(r"^([A-Z]{2})\s?(\d{2})\s?([A-Z]{1,3})\s?(\d{4})$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
Status = Literal["Received", "In progress", "Ready", "Delivered"]
Priority = Literal["Low", "Normal", "Urgent"]
RoleName = Literal["Owner", "Advisor", "Mechanic"]


def _password(v: str) -> str:
    if len(v) < 8 or len(v) > 72:
        raise ValueError("Use 8 to 72 characters.")
    if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
        raise ValueError("Include at least one letter and one number.")
    return v


def _email(v: str) -> str:
    v = v.strip().lower()
    if not EMAIL.match(v):
        raise ValueError("Enter a valid email address.")
    return v


def _required(v: str) -> str:
    if not v.strip():
        raise ValueError("This field is required.")
    return v.strip()


# ---------------------------------------------------------------- requests
class LoginIn(BaseModel):
    email: str
    password: str


class PasswordIn(BaseModel):
    currentPassword: str
    newPassword: str

    @field_validator("newPassword")
    @classmethod
    def _new(cls, v):
        return _password(v)


class UserCreate(BaseModel):
    name: str
    email: str
    role: RoleName
    password: str
    mustChangePassword: bool = True

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        return _required(v)[:80]

    @field_validator("email")
    @classmethod
    def _e(cls, v):
        return _email(v)

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        return _password(v)


class UserPatch(BaseModel):
    name: Optional[str] = None
    role: Optional[RoleName] = None
    isActive: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        return None if v is None else _required(v)[:80]


class ResetPasswordIn(BaseModel):
    password: str
    mustChangePassword: bool = True

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        return _password(v)


class CustomerIn(BaseModel):
    name: str
    phone: str

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        if not v.strip():
            raise ValueError("Enter the customer name.")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        if not re.fullmatch(r"\d{10}", v):
            raise ValueError("Enter a 10-digit mobile number, digits only.")
        return v


class VehicleIn(BaseModel):
    registration: str
    make: str
    model: str
    year: int

    @field_validator("registration")
    @classmethod
    def _reg(cls, v):
        m = REG.match(v.strip().upper())
        if not m:
            raise ValueError("Use the format KA 01 AB 1234.")
        return " ".join(m.groups())

    @field_validator("make", "model")
    @classmethod
    def _text(cls, v):
        return _required(v)

    @field_validator("year")
    @classmethod
    def _year(cls, v):
        if not 1980 <= v <= date.today().year + 1:
            raise ValueError("Enter a year between 1980 and now.")
        return v


class JobCreate(BaseModel):
    customer: CustomerIn
    vehicle: VehicleIn
    complaint: str
    priority: Priority = "Normal"
    promisedDate: date
    issues: dict[str, str] = {}

    @field_validator("complaint")
    @classmethod
    def _complaint(cls, v):
        if len(v.strip()) < 5:
            raise ValueError("Describe the complaint in a few words.")
        return v.strip()

    @field_validator("promisedDate")
    @classmethod
    def _promised(cls, v):
        if v < date.today():
            raise ValueError("The promised date cannot be in the past.")
        return v


class JobPatch(BaseModel):
    status: Optional[Status] = None
    mechanicId: Optional[str] = None
    priority: Optional[Priority] = None
    promisedDate: Optional[date] = None
    bay: Optional[int] = None
    partsWaiting: Optional[bool] = None
    issues: Optional[dict[str, str]] = None


class LineIn(BaseModel):
    """Exactly one of serviceId (a fixed service) or partId (an inventory part; issues stock)."""
    serviceId: Optional[str] = None
    partId: Optional[str] = None
    qty: int = 1

    @field_validator("qty")
    @classmethod
    def _qty(cls, v):
        if not 1 <= v <= 99:
            raise ValueError("Quantity must be between 1 and 99.")
        return v


class PayIn(BaseModel):
    method: Literal["Cash", "UPI", "Card"]


class SupplierIn(BaseModel):
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        return _required(v)


class PartCreate(BaseModel):
    sku: str
    name: str
    category: str
    unit: str = "pcs"
    costPrice: float
    salePrice: float
    reorderLevel: int = 0
    supplierId: Optional[str] = None
    openingStock: int = 0

    @field_validator("sku", "name", "category", "unit")
    @classmethod
    def _t(cls, v):
        return _required(v)

    @field_validator("costPrice", "salePrice")
    @classmethod
    def _price(cls, v):
        if v < 0:
            raise ValueError("Price cannot be negative.")
        return v

    @field_validator("reorderLevel", "openingStock")
    @classmethod
    def _n(cls, v):
        if v < 0:
            raise ValueError("Cannot be negative.")
        return v


class PartPatch(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    costPrice: Optional[float] = None
    salePrice: Optional[float] = None
    reorderLevel: Optional[int] = None
    supplierId: Optional[str] = None
    isActive: Optional[bool] = None

    @field_validator("costPrice", "salePrice", "reorderLevel")
    @classmethod
    def _n(cls, v):
        if v is not None and v < 0:
            raise ValueError("Cannot be negative.")
        return v


class ReceiveIn(BaseModel):
    qty: int
    supplierId: Optional[str] = None
    note: Optional[str] = None

    @field_validator("qty")
    @classmethod
    def _q(cls, v):
        if not 1 <= v <= 100000:
            raise ValueError("Enter a quantity of 1 or more.")
        return v


class AdjustIn(BaseModel):
    qty: int      # signed: +5 adds, -2 removes
    reason: str

    @field_validator("qty")
    @classmethod
    def _q(cls, v):
        if v == 0:
            raise ValueError("Enter a change other than zero.")
        return v

    @field_validator("reason")
    @classmethod
    def _r(cls, v):
        if len(v.strip()) < 3:
            raise ValueError("A reason is required.")
        return v.strip()


# ---------------------------------------------------------------- responses
class MeOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    permissions: list[str]
    mechanicId: Optional[str] = None
    mustChangePassword: bool = False


class TokenOut(BaseModel):
    user: MeOut
    token: str
    tokenType: str = "bearer"
    expiresInMinutes: int


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    isActive: bool
    mustChangePassword: bool
    createdAt: str
    lastLoginAt: Optional[str] = None


class RoleOut(BaseModel):
    id: str
    name: str
    permissions: list[str]


class MechanicOut(BaseModel):
    id: str
    name: str


class CustomerOut(BaseModel):
    id: str
    name: str
    phone: str


class VehicleOut(BaseModel):
    id: str
    customerId: str
    registration: str
    make: str
    model: str
    year: int


class LineOut(BaseModel):
    id: str
    jobId: str
    serviceId: Optional[str] = None
    partId: Optional[str] = None
    description: str
    qty: int
    unitPrice: float
    amount: float


class JobOut(BaseModel):
    id: str
    number: str
    vehicleId: str
    complaint: str
    status: Status
    priority: Priority
    promisedDate: str
    mechanicId: Optional[str] = None
    paymentMethod: Optional[str] = None
    paidAt: Optional[str] = None
    bay: Optional[int] = None
    partsWaiting: bool
    issues: dict[str, str]
    version: int
    vehicle: VehicleOut
    customer: CustomerOut
    mechanic: Optional[MechanicOut] = None
    lines: list[LineOut]
    subtotal: float
    gst: float
    total: float
    paid: bool
    overdue: bool
    daysLate: int
    unpaid: bool


class DueDay(BaseModel):
    label: str
    count: int


class WorkloadItem(BaseModel):
    mechanic: MechanicOut
    open: int


class DashboardOut(BaseModel):
    counts: dict[str, int]
    inGarage: int
    overdue: list[JobOut]
    unpaid: list[JobOut]
    outstanding: float
    collectedToday: float
    collectionRate: int
    onTimeRate: int
    bayUtilisation: int
    waitingParts: int
    dueByDay: list[DueDay]
    workload: list[WorkloadItem]


class ServiceOut(BaseModel):
    id: str
    name: str
    price: float
    kind: Literal["service", "part"]
    stock: Optional[int] = None
    lowStock: bool = False


class CustomerJob(BaseModel):
    id: str
    number: str
    complaint: str
    promisedDate: str
    status: str


class VehicleWithJobs(VehicleOut):
    jobs: list[CustomerJob]


class CustomerFull(CustomerOut):
    vehicles: list[VehicleWithJobs]


class EventOut(BaseModel):
    id: str
    jobId: str
    jobNumber: str
    at: str
    actor: str
    action: str
    detail: str


class RevenueDay(BaseModel):
    date: str
    label: str
    revenue: float
    jobs: int


class SupplierOut(BaseModel):
    id: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None


class PartOut(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    unit: str
    salePrice: float
    costPrice: Optional[float] = None     # only for people who may write inventory
    stockQty: int
    reorderLevel: int
    lowStock: bool
    isActive: bool
    supplier: Optional[SupplierOut] = None


class MovementOut(BaseModel):
    id: str
    partId: str
    type: str
    qty: int
    jobId: Optional[str] = None
    jobNumber: Optional[str] = None
    user: str
    note: Optional[str] = None
    at: str
    balanceAfter: int


class AuditOut(BaseModel):
    id: str
    at: str
    user: Optional[str] = None
    action: str
    entity: str
    entityId: Optional[str] = None
    detail: str


class ReorderGroup(BaseModel):
    supplier: Optional[SupplierOut] = None
    parts: list[PartOut]
    suggestedQty: dict[str, int]


class Health(BaseModel):
    status: str
    uptimeSeconds: int
    jobs: int
    failRate: float
    simulatedDelay: bool


# ---------------------------------------------------------------- purchase orders, appointments, roles, reports
class PoLineIn(BaseModel):
    partId: str
    qty: int

    @field_validator("qty")
    @classmethod
    def _q(cls, v):
        if not 1 <= v <= 100000:
            raise ValueError("Enter a quantity of 1 or more.")
        return v


class PoCreate(BaseModel):
    supplierId: str
    note: Optional[str] = None
    lines: list[PoLineIn]

    @field_validator("lines")
    @classmethod
    def _l(cls, v):
        if not v:
            raise ValueError("Add at least one part.")
        return v


class PoReceiveLine(BaseModel):
    lineId: str
    qty: int

    @field_validator("qty")
    @classmethod
    def _q(cls, v):
        if v < 1:
            raise ValueError("Enter a quantity of 1 or more.")
        return v


class PoReceiveIn(BaseModel):
    lines: list[PoReceiveLine]

    @field_validator("lines")
    @classmethod
    def _l(cls, v):
        if not v:
            raise ValueError("Enter a quantity for at least one line.")
        return v


class PoLineOut(BaseModel):
    id: str
    partId: str
    sku: str
    partName: str
    unit: str
    qtyOrdered: int
    qtyReceived: int
    unitCost: float
    amount: float


class PoOut(BaseModel):
    id: str
    number: str
    status: Literal["Draft", "Ordered", "Received", "Cancelled"]
    note: Optional[str] = None
    supplier: SupplierOut
    createdBy: str
    createdAt: str
    orderedAt: Optional[str] = None
    receivedAt: Optional[str] = None
    total: float
    lines: list[PoLineOut]


class AppointmentIn(BaseModel):
    customerName: str
    phone: str
    registration: str
    make: str
    model: str
    year: int
    complaint: str
    scheduledAt: datetime

    @field_validator("customerName", "make", "model")
    @classmethod
    def _t(cls, v):
        return _required(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return CustomerIn.model_validate({"name": "x", "phone": v}).phone

    @field_validator("registration")
    @classmethod
    def _reg(cls, v):
        m = REG.match(v.strip().upper())
        if not m:
            raise ValueError("Use the format KA 01 AB 1234.")
        return " ".join(m.groups())

    @field_validator("year")
    @classmethod
    def _y(cls, v):
        if not 1980 <= v <= date.today().year + 1:
            raise ValueError("Enter a year between 1980 and now.")
        return v

    @field_validator("complaint")
    @classmethod
    def _c(cls, v):
        if len(v.strip()) < 5:
            raise ValueError("Describe the complaint in a few words.")
        return v.strip()


class AppointmentPatch(BaseModel):
    status: Optional[Literal["Cancelled", "No-show"]] = None
    scheduledAt: Optional[datetime] = None


class AppointmentOut(BaseModel):
    id: str
    customerName: str
    phone: str
    registration: str
    make: str
    model: str
    year: int
    complaint: str
    scheduledAt: str
    status: str
    jobId: Optional[str] = None
    jobNumber: Optional[str] = None


class RolePermsIn(BaseModel):
    permissions: list[str]


class TopItem(BaseModel):
    description: str
    qty: int
    revenue: float


class MechanicStat(BaseModel):
    mechanic: str
    jobsDone: int
    revenue: float


class ReportOut(BaseModel):
    days: int
    revenue: float
    jobsPaid: int
    avgTurnaroundDays: float
    topItems: list[TopItem]
    byMechanic: list[MechanicStat]
    byStatus: dict[str, int]
    lowStockParts: int


# ---------------------------------------------------------------- knowledge base (phase 3A)
class IngestionJobOut(BaseModel):
    id: str
    run: int
    stage: str
    status: str
    error: Optional[str] = None
    details: dict = {}
    startedAt: Optional[str] = None
    finishedAt: Optional[str] = None


class DocumentOut(BaseModel):
    id: str
    title: str
    docType: str
    make: Optional[str] = None
    model: Optional[str] = None
    yearFrom: Optional[int] = None
    yearTo: Optional[int] = None
    allowedRoles: list[str]
    isSynthetic: bool
    filename: str
    sizeBytes: int
    pageCount: Optional[int] = None
    status: str
    chunkCount: int = 0
    strategy: Optional[str] = None
    chunkSize: Optional[int] = None
    overlapPct: Optional[int] = None
    uploadedBy: str
    createdAt: str
    deletedAt: Optional[str] = None
    run: int = 1
    jobs: list[IngestionJobOut] = []


class ChunkOut(BaseModel):
    id: str
    index: int
    text: str
    pageStart: int
    pageEnd: int
    sectionPath: str
    tokenCount: int
    strategy: str
    chunkSize: int
    overlapPct: int


class ReingestIn(BaseModel):
    strategy: Literal["fixed", "recursive", "structure"] = "recursive"
    chunkSize: int = 400
    overlapPct: int = 15
    parser: Literal["pypdf", "pdfplumber"] = "pypdf"

    @field_validator("chunkSize")
    @classmethod
    def _size(cls, v: int) -> int:
        if not 50 <= v <= 2000:
            raise ValueError("Use 50 to 2000 tokens.")
        return v

    @field_validator("overlapPct")
    @classmethod
    def _overlap(cls, v: int) -> int:
        if not 0 <= v <= 50:
            raise ValueError("Use 0 to 50 percent.")
        return v

"""Pydantic models: request validation with friendly messages."""
import re
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, field_validator

REG = re.compile(r"^([A-Z]{2})\s?(\d{2})\s?([A-Z]{1,3})\s?(\d{4})$")
Status = Literal["Received", "In progress", "Ready", "Delivered"]
Priority = Literal["Low", "Normal", "Urgent"]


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
        if not v.strip():
            raise ValueError("This field is required.")
        return v.strip()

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
    serviceId: str
    qty: int = 1

    @field_validator("qty")
    @classmethod
    def _qty(cls, v):
        if not 1 <= v <= 99:
            raise ValueError("Quantity must be between 1 and 99.")
        return v


class PayIn(BaseModel):
    method: Literal["Cash", "UPI", "Card"]


# ---- response models: these make /docs show the real shapes and validate every response ----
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


class Health(BaseModel):
    status: str
    uptimeSeconds: int
    jobs: int
    failRate: float
    simulatedDelay: bool


# ---- accounts
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupIn(BaseModel):
    name: str
    email: str
    password: str
    role: Literal["Advisor", "Mechanic"]   # Owner accounts cannot be self-registered
    inviteCode: str

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        if not v.strip():
            raise ValueError("Enter your name.")
        return v.strip()[:60]

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not EMAIL.match(v):
            raise ValueError("Enter a valid email address.")
        return v

    @field_validator("password")
    @classmethod
    def _password(cls, v):
        if len(v) < 8 or len(v) > 72:
            raise ValueError("Use 8 to 72 characters.")
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("Include at least one letter and one number.")
        return v

    @field_validator("inviteCode")
    @classmethod
    def _invite(cls, v):
        if not v.strip():
            raise ValueError("Enter the invite code.")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    mechanicId: Optional[str] = None


class AuthOut(BaseModel):
    user: UserOut
    token: str

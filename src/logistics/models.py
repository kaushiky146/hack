from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Role(str, Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class KYCStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TxnType(str, Enum):
    CREDIT = "credit"
    DEBIT = "debit"


class TxnStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


@dataclass
class User:
    user_id: str
    name: str
    email: str
    phone: str
    password_hash: str
    role: Role = Role.CUSTOMER
    kyc_status: KYCStatus = KYCStatus.PENDING
    wallet_balance: float = 0.0


@dataclass
class WalletTransaction:
    txn_id: str
    user_id: str
    amount: float
    txn_type: TxnType
    status: TxnStatus
    reference: str
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Shipment:
    shipment_id: str
    user_id: str
    booking_ref: str
    courier: str
    courier_rate: float
    margin: float
    final_price: float
    profit: float
    cod_amount: float
    is_cod: bool
    tracking_id: str
    label_url: str
    status: str = "booked"
    created_at: datetime = field(default_factory=datetime.utcnow)
    delivered_at: Optional[datetime] = None

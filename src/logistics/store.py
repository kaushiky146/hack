from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .models import Shipment, User, WalletTransaction


@dataclass
class InMemoryStore:
    users: Dict[str, User] = field(default_factory=dict)
    users_by_email: Dict[str, str] = field(default_factory=dict)
    wallet_transactions: List[WalletTransaction] = field(default_factory=list)
    shipments: Dict[str, Shipment] = field(default_factory=dict)
    booking_refs: set[str] = field(default_factory=set)

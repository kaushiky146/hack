from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from .models import KYCStatus, Role, Shipment, TxnStatus, TxnType, User, WalletTransaction
from .security import SecurityManager
from .store import InMemoryStore


@dataclass
class MarginConfig:
    mode: str = "flat"  # flat | percent
    value: float = 10.0


class LogisticsService:
    def __init__(self, store: InMemoryStore | None = None, security: SecurityManager | None = None) -> None:
        self.store = store or InMemoryStore()
        self.security = security or SecurityManager()
        self.margin = MarginConfig()
        self.enabled_couriers = {"fastx", "delhivery", "bluedart"}

    def register(self, name: str, email: str, phone: str, password: str) -> User:
        if email in self.store.users_by_email:
            raise ValueError("email already registered")
        user = User(
            user_id=str(uuid4()),
            name=name,
            email=email,
            phone=phone,
            password_hash=self.security.hash_password(password),
            role=Role.CUSTOMER,
            kyc_status=KYCStatus.PENDING,
            wallet_balance=0.0,
        )
        self.store.users[user.user_id] = user
        self.store.users_by_email[email] = user.user_id
        return user

    def login(self, email: str, password: str) -> str:
        user_id = self.store.users_by_email.get(email)
        if not user_id:
            raise ValueError("invalid credentials")
        user = self.store.users[user_id]
        if not self.security.verify_password(password, user.password_hash):
            raise ValueError("invalid credentials")
        return self.security.issue_token(user.user_id, user.role.value)

    def approve_kyc(self, admin_id: str, user_id: str, approved: bool) -> None:
        self._require_admin(admin_id)
        self.store.users[user_id].kyc_status = KYCStatus.APPROVED if approved else KYCStatus.REJECTED

    def configure_margin(self, admin_id: str, mode: str, value: float) -> None:
        self._require_admin(admin_id)
        if mode not in {"flat", "percent"}:
            raise ValueError("invalid margin mode")
        self.margin = MarginConfig(mode=mode, value=value)

    def recharge_wallet(self, user_id: str, amount: float, payment_ok: bool, reference: str) -> WalletTransaction:
        status = TxnStatus.SUCCESS if payment_ok else TxnStatus.FAILED
        txn = WalletTransaction(
            txn_id=str(uuid4()),
            user_id=user_id,
            amount=amount,
            txn_type=TxnType.CREDIT,
            status=status,
            reference=reference,
        )
        self.store.wallet_transactions.append(txn)
        if payment_ok:
            self.store.users[user_id].wallet_balance += amount
        return txn

    def preview_price(self, courier_rate: float) -> float:
        if self.margin.mode == "flat":
            return round(courier_rate + self.margin.value, 2)
        return round(courier_rate * (1 + self.margin.value / 100), 2)

    def book_shipment(
        self,
        user_id: str,
        booking_ref: str,
        courier: str,
        courier_rate: float,
        cod_amount: float = 0.0,
        simulate_api_failure: bool = False,
    ) -> Shipment:
        user = self.store.users[user_id]
        if user.kyc_status != KYCStatus.APPROVED:
            raise ValueError("kyc not approved")
        if courier not in self.enabled_couriers:
            raise ValueError("courier disabled")
        if booking_ref in self.store.booking_refs:
            raise ValueError("duplicate booking reference")

        final_price = self.preview_price(courier_rate)
        if user.wallet_balance < final_price:
            raise ValueError("insufficient wallet balance")

        # External courier API call simulation
        if simulate_api_failure:
            raise RuntimeError("courier api failure")

        tracking_id = f"TRK{random.randint(100000, 999999)}"
        label_url = f"https://labels.example/{tracking_id}.pdf"
        margin_amount = round(final_price - courier_rate, 2)
        shipment = Shipment(
            shipment_id=str(uuid4()),
            user_id=user_id,
            booking_ref=booking_ref,
            courier=courier,
            courier_rate=courier_rate,
            margin=margin_amount,
            final_price=final_price,
            profit=margin_amount,
            cod_amount=cod_amount,
            is_cod=cod_amount > 0,
            tracking_id=tracking_id,
            label_url=label_url,
        )

        # Deduct wallet only after courier API success.
        user.wallet_balance = round(user.wallet_balance - final_price, 2)
        self.store.shipments[shipment.shipment_id] = shipment
        self.store.booking_refs.add(booking_ref)
        self.store.wallet_transactions.append(
            WalletTransaction(
                txn_id=str(uuid4()),
                user_id=user_id,
                amount=final_price,
                txn_type=TxnType.DEBIT,
                status=TxnStatus.SUCCESS,
                reference=f"shipment:{shipment.shipment_id}",
            )
        )
        return shipment

    def mark_delivered(self, shipment_id: str) -> None:
        shipment = self.store.shipments[shipment_id]
        shipment.status = "delivered"
        shipment.delivered_at = datetime.utcnow()

    def reconcile_cod(self, shipment_id: str, courier_cod_charge: float) -> float:
        shipment = self.store.shipments[shipment_id]
        if not shipment.is_cod:
            raise ValueError("not a cod shipment")
        if shipment.status != "delivered":
            raise ValueError("shipment not delivered")

        net_credit = round(shipment.cod_amount - courier_cod_charge - shipment.margin, 2)
        if net_credit < 0:
            net_credit = 0.0

        user = self.store.users[shipment.user_id]
        user.wallet_balance = round(user.wallet_balance + net_credit, 2)
        self.store.wallet_transactions.append(
            WalletTransaction(
                txn_id=str(uuid4()),
                user_id=user.user_id,
                amount=net_credit,
                txn_type=TxnType.CREDIT,
                status=TxnStatus.SUCCESS,
                reference=f"cod:{shipment.shipment_id}",
            )
        )
        return net_credit

    def track(self, shipment_id: str) -> str:
        return self.store.shipments[shipment_id].status

    def total_profit(self) -> float:
        return round(sum(s.profit for s in self.store.shipments.values()), 2)

    def _require_admin(self, user_id: str) -> None:
        user = self.store.users[user_id]
        if user.role != Role.ADMIN:
            raise PermissionError("admin role required")

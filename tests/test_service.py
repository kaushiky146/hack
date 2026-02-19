import unittest

from logistics.models import KYCStatus, Role, User
from logistics.security import SecurityManager
from logistics.service import LogisticsService


class LogisticsServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = LogisticsService()
        admin = User(
            user_id="admin-1",
            name="Admin",
            email="admin@example.com",
            phone="9999999999",
            password_hash=self.service.security.hash_password("secret"),
            role=Role.ADMIN,
            kyc_status=KYCStatus.APPROVED,
        )
        self.service.store.users[admin.user_id] = admin
        self.service.store.users_by_email[admin.email] = admin.user_id

    def test_register_login_and_token_parse(self) -> None:
        user = self.service.register("A", "a@example.com", "111", "pass")
        token = self.service.login("a@example.com", "pass")
        payload = self.service.security.parse_token(token)
        self.assertEqual(payload.user_id, user.user_id)
        self.assertEqual(payload.role, "customer")

    def test_wallet_deducted_only_after_booking_success(self) -> None:
        user = self.service.register("A", "b@example.com", "111", "pass")
        self.service.approve_kyc("admin-1", user.user_id, True)
        self.service.recharge_wallet(user.user_id, 1000, payment_ok=True, reference="pay_1")
        before = user.wallet_balance

        with self.assertRaises(RuntimeError):
            self.service.book_shipment(
                user.user_id,
                booking_ref="REF-FAIL",
                courier="fastx",
                courier_rate=100,
                simulate_api_failure=True,
            )
        self.assertEqual(user.wallet_balance, before)

        shipment = self.service.book_shipment(
            user.user_id,
            booking_ref="REF-OK",
            courier="fastx",
            courier_rate=100,
        )
        self.assertEqual(shipment.final_price, 110.0)
        self.assertEqual(user.wallet_balance, 890.0)

    def test_cod_reconciliation(self) -> None:
        user = self.service.register("A", "c@example.com", "111", "pass")
        self.service.approve_kyc("admin-1", user.user_id, True)
        self.service.recharge_wallet(user.user_id, 500, payment_ok=True, reference="pay_2")
        shipment = self.service.book_shipment(
            user.user_id,
            booking_ref="REF-COD",
            courier="delhivery",
            courier_rate=100,
            cod_amount=1000,
        )
        self.service.mark_delivered(shipment.shipment_id)
        net = self.service.reconcile_cod(shipment.shipment_id, courier_cod_charge=60)
        self.assertEqual(net, 930.0)


if __name__ == "__main__":
    unittest.main()

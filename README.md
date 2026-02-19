# Logistics SaaS Domain Backend (Code Scaffold)

This repository now contains executable backend domain logic that matches production SaaS flow requirements for:

- Auth + role checks
- KYC approval gates
- Wallet recharge and controlled deduction
- Shipment booking with margin/profit storage
- COD reconciliation
- Tracking and admin controls

## Project structure

- `src/logistics/models.py` — domain entities (User, Shipment, WalletTransaction).
- `src/logistics/security.py` — password hash + signed token utilities.
- `src/logistics/service.py` — core business logic service.
- `src/logistics/store.py` — in-memory repository.
- `tests/test_service.py` — behavior tests for main flows.

## Run tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Implemented flow highlights

1. Register users with default `customer`, `kyc=pending`, wallet `0`.
2. Login returns signed token; token payload can be validated.
3. Admin can approve KYC and configure flat/percent margin.
4. Wallet recharge credits balance only on successful payment verification.
5. Booking validates KYC + wallet + duplicate booking reference.
6. Wallet debits only after courier booking API success.
7. COD settlement credits: `cod_amount - courier_cod_charge - margin` after delivery.
8. Profit is stored per shipment and available in aggregate.

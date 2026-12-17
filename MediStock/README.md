# MediStock – Pharmacy Management System

A Flask + SQLite pharmacy operations starter application with demo data, role-based login, medicine catalogue, batch inventory, FEFO point-of-sale billing, purchases, customers, suppliers, expiry view, expenses, reports, CSV export and PDF invoices.

> **Important:** This is a functional educational/demo foundation, not certified pharmacy or accounting software. Before real-world use, obtain a security and regulatory review. Configure GST correctly, implement your local prescription/dispensing obligations, test backups and deploy behind HTTPS. Demo records are fictional. The sample 5% tax is illustrative only.

## Requirements
- Python 3.10+
- macOS, Windows or Linux

## macOS quick start
1. Extract the ZIP.
2. Open Terminal and `cd` into the extracted `MediStock` folder.
3. Run:

```bash
chmod +x run_mac.sh
./run_mac.sh
```

Then open http://127.0.0.1:5000.

Manual setup:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

## Windows quick start
Double-click `run_windows.bat`, or in Command Prompt:

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```

Open http://127.0.0.1:5000.

## Demo logins
| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123` |
| Pharmacist | `pharmacist` | `Pharma@123` |
| Billing staff | `cashier` | `Cashier@123` |

Additional demo accounts: `pharma2` and `cashier2`, with the same respective role passwords. Change demo passwords before sharing or deployment.

## Database
The included `instance/medistock.db` is initialized and preloaded. To create/seed a fresh database, activate the virtual environment and run:

```bash
python scripts/init_db.py
```

Seeding runs only when the users table is empty. Delete/backup the database before reseeding.

## Backups
Admin users can use Settings → Download SQLite backup. Alternatively:

```bash
python scripts/backup_db.py
```

The script creates `medistock_backup.db` in the current folder. Keep backups outside the project folder and test restoring a copy before relying on it.

## Configuration and security
Copy `.env.example` to `.env` and set a long random `SECRET_KEY`. Set `DATABASE_URL` if needed. Never commit `.env`. Disable Flask debug mode and use a production WSGI server for deployment. The default development secret is not suitable for production.

## Included demo data
- 5 demo users
- 10 categories
- 30 medicines
- 45 batches (including expired, near-expiry, low and zero quantity)
- 8 suppliers
- 15 customers
- 15 purchase headers
- 30 sample sales
- 5 prescriptions
- 15 expenses
- opening stock movements

## Main workflows
- Add and edit medicines.
- Record suppliers and customers.
- Receive purchase stock into a dated batch.
- Bill one medicine per transaction; stock is allocated FEFO across valid batches in a database transaction.
- Expired batches and zero stock cannot be sold.
- PDF invoice and sales CSV export.
- View expiry and low-stock dashboards.
- Admin-only user creation and database backup.

## Notes / known scope boundaries
This compact build prioritizes a runnable core. Advanced multi-line cart UX, detailed prescription document upload and pharmacist-record verification, purchase order lifecycle (pending/received/cancelled), full return/refund workflow, disposal actions, editable pharmacy/GST settings, full audit review UI, and full multi-dimensional analytics are not yet implemented. The prescription checkbox is a demo gate and is not a substitute for an actual prescription record. The role model is present; production permission matrices should be tightened before deployment.

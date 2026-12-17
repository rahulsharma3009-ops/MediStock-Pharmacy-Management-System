from pharmacy import create_app
from pharmacy.extensions import db
app=create_app()
with app.app_context(): db.create_all(); print("Database initialized and demo data seeded if empty.")

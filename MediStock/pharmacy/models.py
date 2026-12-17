from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db, login_manager

class User(UserMixin, db.Model):
    id=db.Column(db.Integer, primary_key=True)
    username=db.Column(db.String(80), unique=True, nullable=False)
    full_name=db.Column(db.String(120), nullable=False)
    password_hash=db.Column(db.String(255), nullable=False)
    role=db.Column(db.String(30), nullable=False, default="billing")
    active=db.Column(db.Boolean, default=True)
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)

@login_manager.user_loader
def load_user(user_id): return db.session.get(User,int(user_id))

class Category(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(80), unique=True, nullable=False)
    medicines=db.relationship("Medicine", backref="category", lazy=True)

class Supplier(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(140), nullable=False)
    contact_person=db.Column(db.String(120))
    phone=db.Column(db.String(30))
    email=db.Column(db.String(120))
    address=db.Column(db.Text)
    gstin=db.Column(db.String(30))
    purchases=db.relationship("Purchase", backref="supplier", lazy=True)

class Customer(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(140), nullable=False)
    phone=db.Column(db.String(30))
    email=db.Column(db.String(120))
    address=db.Column(db.Text)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)

class Medicine(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(140), nullable=False, index=True)
    generic_name=db.Column(db.String(140))
    brand=db.Column(db.String(100))
    category_id=db.Column(db.Integer, db.ForeignKey("category.id"))
    manufacturer=db.Column(db.String(140))
    description=db.Column(db.Text)
    dosage_form=db.Column(db.String(60))
    strength=db.Column(db.String(60))
    unit=db.Column(db.String(30), default="strip")
    prescription_required=db.Column(db.Boolean, default=False)
    min_stock=db.Column(db.Integer, default=10)
    batches=db.relationship("Batch", backref="medicine", lazy=True)
    @property
    def stock(self): return sum(b.quantity for b in self.batches if b.expiry_date and b.expiry_date >= date.today() and b.quantity>0 and not b.disposed)

class Batch(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    medicine_id=db.Column(db.Integer, db.ForeignKey("medicine.id"), nullable=False)
    supplier_id=db.Column(db.Integer, db.ForeignKey("supplier.id"))
    batch_no=db.Column(db.String(80), nullable=False)
    mfg_date=db.Column(db.Date)
    expiry_date=db.Column(db.Date, nullable=False)
    purchase_price=db.Column(db.Float, nullable=False)
    selling_price=db.Column(db.Float, nullable=False)
    quantity=db.Column(db.Integer, nullable=False, default=0)
    received_date=db.Column(db.Date, default=date.today)
    disposed=db.Column(db.Boolean, default=False)
    supplier=db.relationship("Supplier")
    __table_args__=(db.CheckConstraint("quantity >= 0"),)

class Purchase(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    invoice_no=db.Column(db.String(40), unique=True, nullable=False)
    supplier_id=db.Column(db.Integer, db.ForeignKey("supplier.id"), nullable=False)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    status=db.Column(db.String(20), default="Pending")
    total=db.Column(db.Float, default=0)
    items=db.relationship("PurchaseItem", backref="purchase", cascade="all, delete-orphan")
class PurchaseItem(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    purchase_id=db.Column(db.Integer, db.ForeignKey("purchase.id"), nullable=False)
    medicine_id=db.Column(db.Integer, db.ForeignKey("medicine.id"), nullable=False)
    batch_no=db.Column(db.String(80), nullable=False)
    expiry_date=db.Column(db.Date, nullable=False)
    quantity=db.Column(db.Integer, nullable=False)
    purchase_price=db.Column(db.Float, nullable=False)
    selling_price=db.Column(db.Float, nullable=False)

class Sale(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    invoice_no=db.Column(db.String(40), unique=True, nullable=False)
    customer_id=db.Column(db.Integer, db.ForeignKey("customer.id"))
    user_id=db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    payment_method=db.Column(db.String(20), default="Cash")
    subtotal=db.Column(db.Float, default=0)
    discount=db.Column(db.Float, default=0)
    tax=db.Column(db.Float, default=0)
    total=db.Column(db.Float, default=0)
    customer=db.relationship("Customer")
    cashier=db.relationship("User")
    items=db.relationship("SaleItem", backref="sale", cascade="all, delete-orphan")
class SaleItem(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    sale_id=db.Column(db.Integer, db.ForeignKey("sale.id"), nullable=False)
    medicine_id=db.Column(db.Integer, db.ForeignKey("medicine.id"), nullable=False)
    batch_id=db.Column(db.Integer, db.ForeignKey("batch.id"), nullable=False)
    quantity=db.Column(db.Integer, nullable=False)
    unit_price=db.Column(db.Float, nullable=False)
    unit_cost=db.Column(db.Float, nullable=False)
    medicine=db.relationship("Medicine")
    batch=db.relationship("Batch")

class Prescription(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    customer_id=db.Column(db.Integer, db.ForeignKey("customer.id"))
    doctor_name=db.Column(db.String(140))
    prescription_date=db.Column(db.Date)
    file_name=db.Column(db.String(255))
    verified=db.Column(db.Boolean, default=False)
    status=db.Column(db.String(30), default="Pending")
    customer=db.relationship("Customer")
class StockMovement(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    batch_id=db.Column(db.Integer, db.ForeignKey("batch.id"), nullable=False)
    movement_type=db.Column(db.String(30), nullable=False)
    quantity=db.Column(db.Integer, nullable=False)
    note=db.Column(db.String(255))
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    batch=db.relationship("Batch")
class Expense(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    category=db.Column(db.String(80), nullable=False)
    description=db.Column(db.String(255))
    amount=db.Column(db.Float, nullable=False)
    expense_date=db.Column(db.Date, default=date.today)
class Notification(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    title=db.Column(db.String(160), nullable=False)
    message=db.Column(db.String(255))
    kind=db.Column(db.String(30))
    read=db.Column(db.Boolean, default=False)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
class Return(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    sale_id=db.Column(db.Integer, db.ForeignKey("sale.id"), nullable=False)
    reason=db.Column(db.String(255))
    amount=db.Column(db.Float, default=0)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
class AuditLog(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("user.id"))
    action=db.Column(db.String(120), nullable=False)
    details=db.Column(db.Text)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)

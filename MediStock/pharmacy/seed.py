from datetime import date, datetime, timedelta
from .extensions import db
from .models import *
from werkzeug.security import generate_password_hash
import random
def seed_if_empty():
    if User.query.first(): return
    users=[("admin","System Administrator","Admin@123","admin"),("pharmacist","Demo Pharmacist","Pharma@123","pharmacist"),("pharma2","Second Pharmacist","Pharma@123","pharmacist"),("cashier","Demo Cashier","Cashier@123","billing"),("cashier2","Second Cashier","Cashier@123","billing")]
    for un,n,p,r in users:
        u=User(username=un,full_name=n,role=r); u.set_password(p); db.session.add(u)
    cats=["Tablets","Capsules","Syrups","Injections","Antibiotics","Pain Relief","Vitamins","First Aid","Skin Care","Medical Equipment"]
    for x in cats: db.session.add(Category(name=x))
    db.session.flush()
    supplier_names=["Aarav Pharma Distributors","NorthStar Medicos","HealthBridge Supplies","CureWell Agencies","Shree Medical Traders","NovaCare Wholesale","LifeLine Pharma","Medisphere Distributors"]
    for i,n in enumerate(supplier_names): db.session.add(Supplier(name=n,contact_person=f"Contact {i+1}",phone=f"98{random.randint(10000000,99999999)}",email=f"supplier{i+1}@example.test",address="Lucknow, Uttar Pradesh"))
    db.session.flush()
    names=["Paracetamol 500 mg","Cetirizine 10 mg","Vitamin C 500 mg","ORS Sachet","Pantoprazole 40 mg","Calcium + D3","Antacid Syrup","Cough Syrup","Antiseptic Cream","Sterile Bandage","Ibuprofen 200 mg","Azithromycin 500 mg","Amoxicillin 500 mg","Multivitamin","Zinc Tablets","Saline Nasal Drops","Thermometer","Gauze Roll","Diclofenac Gel","Loratadine 10 mg","Metformin 500 mg","Amlodipine 5 mg","Vitamin D3","Iron Tablets","Hand Sanitizer","Adhesive Bandage","Eye Drops","Omeprazole 20 mg","Clotrimazole Cream","Disposable Gloves"]
    meds=[]
    for i,n in enumerate(names):
        m=Medicine(name=n,generic_name=n.split()[0],brand=["CarePlus","MediSure","HealthFirst"][i%3],category_id=(i%10)+1,manufacturer="Demo Laboratories",dosage_form="Tablet" if i%3==0 else ("Syrup" if i%3==1 else "Other"),strength="As labelled",unit="unit",min_stock=15 if i%4 else 25,prescription_required=(i in [11,12,20,21]))
        db.session.add(m); meds.append(m)
    db.session.flush()
    today=date.today()
    for i in range(45):
        m=meds[i%len(meds)]; exp=today+timedelta(days=[-20,5,12,25,120,240][i%6])
        qty=[0,5,12,35,60,90][i%6]
        b=Batch(medicine_id=m.id,supplier_id=(i%8)+1,batch_no=f"BT{today.year}{i+1:04d}",mfg_date=today-timedelta(days=180),expiry_date=exp,purchase_price=round(8+(i%7)*4.5,2),selling_price=round(15+(i%7)*6.5,2),quantity=qty)
        db.session.add(b); db.session.flush()
        if qty: db.session.add(StockMovement(batch_id=b.id,movement_type="Opening Stock",quantity=qty,note="Demo seed"))
    db.session.flush()
    for i in range(15):
        db.session.add(Customer(name=f"Demo Customer {i+1}",phone=f"90000{i:05d}",email=f"customer{i+1}@example.test",address="Lucknow"))
    db.session.flush()
    for i in range(15):
        p=Purchase(invoice_no=f"DEMO-PUR-{i+1:03d}",supplier_id=(i%8)+1,status="Received",created_at=datetime.now()-timedelta(days=i*4),total=1000+i*175)
        db.session.add(p)
    db.session.flush()
    for i in range(30):
        m=meds[i%len(meds)]
        # Link sample transactions to an existing batch; demo history does not alter opening quantities.
        b=Batch.query.filter_by(medicine_id=m.id).first()
        s=Sale(invoice_no=f"DEMO-INV-{i+1:04d}",customer_id=(i%15)+1,user_id=1,created_at=datetime.now()-timedelta(days=i),payment_method=["Cash","UPI","Card"][i%3],subtotal=120+i*13,discount=0,tax=6+i*.65,total=126+i*13.65)
        db.session.add(s); db.session.flush()
        db.session.add(SaleItem(sale_id=s.id,medicine_id=m.id,batch_id=b.id,quantity=2,unit_price=b.selling_price,unit_cost=b.purchase_price))
    for i in range(5):
        db.session.add(Prescription(customer_id=i+1,doctor_name=f"Dr. Demo {i+1}",prescription_date=today-timedelta(days=i*3),verified=(i%2==0),status="Verified" if i%2==0 else "Pending"))
    for i in range(15):
        db.session.add(Expense(category=["Rent","Electricity","Employee Salary","Transportation","Maintenance"][i%5],description="Demo monthly expense",amount=500+i*125,expense_date=today-timedelta(days=i*3)))
    db.session.add(Notification(title="Welcome to MediStock",message="Demo database is ready.",kind="info"))
    db.session.commit()

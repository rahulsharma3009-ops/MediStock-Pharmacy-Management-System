from flask import Blueprint, render_template, request, redirect, url_for, flash, make_response, send_file, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import date, datetime, timedelta
from sqlalchemy import func, or_
from .extensions import db
from .models import *
from io import StringIO, BytesIO
import csv, os
from reportlab.pdfgen import canvas
bp=Blueprint("main",__name__)
def admin_required():
    if current_user.role!="admin": abort(403)
def log(action,details=""):
    db.session.add(AuditLog(user_id=current_user.id,action=action,details=details))
@bp.route("/")
@login_required
def dashboard():
    today=date.today()
    sales_today=Sale.query.filter(func.date(Sale.created_at)==today.isoformat()).all()
    month_sales=Sale.query.filter(func.strftime("%Y-%m",Sale.created_at)==today.strftime("%Y-%m")).all()
    meds=Medicine.query.all()
    low=[m for m in meds if m.stock<=m.min_stock]
    expiring=Batch.query.filter(Batch.expiry_date<=today+timedelta(days=30),Batch.expiry_date>=today,Batch.quantity>0,Batch.disposed==False).all()
    expired=Batch.query.filter(Batch.expiry_date<today,Batch.quantity>0,Batch.disposed==False).all()
    recent=Sale.query.order_by(Sale.created_at.desc()).limit(6).all()
    weekly=[]
    for i in range(6,-1,-1):
        d=today-timedelta(days=i)
        weekly.append({"day":d.strftime("%a"),"total":round(sum(s.total for s in Sale.query.filter(func.date(Sale.created_at)==d.isoformat()).all()),2)})
    top=db.session.query(Medicine.name,func.sum(SaleItem.quantity).label("qty")).join(SaleItem).group_by(Medicine.id).order_by(func.sum(SaleItem.quantity).desc()).limit(5).all()
    return render_template("dashboard.html",med_count=len(meds),customers=Customer.query.count(),suppliers=Supplier.query.count(),today_total=sum(s.total for s in sales_today),month_total=sum(s.total for s in month_sales),purchases=Purchase.query.count(),low=low,expiring=expiring,expired=expired,recent=recent,weekly=weekly,top=top)
@bp.route("/medicines",methods=["GET","POST"])
@login_required
def medicines():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if not name: flash("Medicine name is required.","danger")
        else:
            m=Medicine(name=name,generic_name=request.form.get("generic_name"),brand=request.form.get("brand"),category_id=int(request.form["category_id"]) if request.form.get("category_id") else None,manufacturer=request.form.get("manufacturer"),dosage_form=request.form.get("dosage_form"),strength=request.form.get("strength"),unit=request.form.get("unit") or "strip",min_stock=max(0,int(request.form.get("min_stock") or 10)),prescription_required=bool(request.form.get("prescription_required")))
            db.session.add(m); log("Medicine created",name); db.session.commit(); flash("Medicine added.","success")
        return redirect(url_for("main.medicines"))
    q=request.args.get("q","").strip(); cat=request.args.get("category","")
    query=Medicine.query
    if q: query=query.filter(or_(Medicine.name.ilike(f"%{q}%"),Medicine.brand.ilike(f"%{q}%"),Medicine.generic_name.ilike(f"%{q}%")))
    if cat: query=query.filter_by(category_id=int(cat))
    return render_template("medicines.html",medicines=query.order_by(Medicine.name).all(),categories=Category.query.all(),q=q,cat=cat)
@bp.route("/medicines/<int:mid>/edit",methods=["POST"])
@login_required
def edit_medicine(mid):
    m=Medicine.query.get_or_404(mid); m.name=request.form.get("name",m.name); m.min_stock=max(0,int(request.form.get("min_stock") or m.min_stock)); m.brand=request.form.get("brand"); m.generic_name=request.form.get("generic_name")
    log("Medicine updated",m.name); db.session.commit(); flash("Medicine updated.","success"); return redirect(url_for("main.medicines"))
@bp.route("/medicines/<int:mid>/delete",methods=["POST"])
@login_required
def delete_medicine(mid):
    m=Medicine.query.get_or_404(mid)
    if SaleItem.query.filter_by(medicine_id=mid).first() or Batch.query.filter_by(medicine_id=mid).filter(Batch.quantity>0).first(): flash("Cannot delete medicine with stock or sales history.","warning")
    else: db.session.delete(m); log("Medicine deleted",m.name); db.session.commit(); flash("Medicine deleted.","success")
    return redirect(url_for("main.medicines"))
@bp.route("/inventory")
@login_required
def inventory():
    batches=Batch.query.join(Medicine).order_by(Batch.expiry_date).all()
    return render_template("inventory.html",batches=batches,today=date.today())
@bp.route("/suppliers",methods=["GET","POST"])
@login_required
def suppliers():
    if request.method=="POST":
        db.session.add(Supplier(name=request.form["name"],contact_person=request.form.get("contact_person"),phone=request.form.get("phone"),email=request.form.get("email"),address=request.form.get("address")))
        log("Supplier created",request.form["name"]); db.session.commit(); flash("Supplier added.","success")
        return redirect(url_for("main.suppliers"))
    return render_template("suppliers.html",suppliers=Supplier.query.order_by(Supplier.name).all())
@bp.route("/customers",methods=["GET","POST"])
@login_required
def customers():
    if request.method=="POST":
        db.session.add(Customer(name=request.form["name"],phone=request.form.get("phone"),email=request.form.get("email"),address=request.form.get("address"))); db.session.commit(); flash("Customer added.","success"); return redirect(url_for("main.customers"))
    return render_template("customers.html",customers=Customer.query.order_by(Customer.name).all())
@bp.route("/purchases",methods=["GET","POST"])
@login_required
def purchases():
    if request.method=="POST":
        p=Purchase(invoice_no="PUR-"+datetime.now().strftime("%y%m%d%H%M%S"),supplier_id=int(request.form["supplier_id"]),status="Received")
        db.session.add(p); db.session.flush()
        med=Medicine.query.get_or_404(int(request.form["medicine_id"])); qty=int(request.form["quantity"]); price=float(request.form["purchase_price"]); sell=float(request.form["selling_price"]); expiry=date.fromisoformat(request.form["expiry_date"])
        if qty<=0 or expiry<=date.today(): db.session.rollback(); flash("Quantity must be positive and expiry must be in the future.","danger"); return redirect(url_for("main.purchases"))
        p.total=qty*price
        item=PurchaseItem(purchase_id=p.id,medicine_id=med.id,batch_no=request.form["batch_no"],expiry_date=expiry,quantity=qty,purchase_price=price,selling_price=sell)
        db.session.add(item)
        b=Batch(medicine_id=med.id,supplier_id=p.supplier_id,batch_no=item.batch_no,expiry_date=expiry,purchase_price=price,selling_price=sell,quantity=qty); db.session.add(b); db.session.flush()
        db.session.add(StockMovement(batch_id=b.id,movement_type="Stock In",quantity=qty,note=p.invoice_no)); log("Purchase received",p.invoice_no); db.session.commit(); flash("Purchase received and stock updated.","success"); return redirect(url_for("main.purchases"))
    return render_template("purchases.html",purchases=Purchase.query.order_by(Purchase.created_at.desc()).all(),suppliers=Supplier.query.all(),medicines=Medicine.query.all())
@bp.route("/billing",methods=["GET","POST"])
@login_required
def billing():
    if request.method=="POST":
        try:
            customer_id=int(request.form["customer_id"]) if request.form.get("customer_id") else None
            med=Medicine.query.get_or_404(int(request.form["medicine_id"])); qty=int(request.form["quantity"])
            if qty<=0: raise ValueError("Quantity must be positive")
            if med.prescription_required and request.form.get("prescription_verified")!="yes": raise ValueError("A verified prescription is required for this medicine")
            batches=Batch.query.filter_by(medicine_id=med.id,disposed=False).filter(Batch.expiry_date>=date.today(),Batch.quantity>0).order_by(Batch.expiry_date).with_for_update().all()
            if sum(b.quantity for b in batches)<qty: raise ValueError("Insufficient valid stock")
            sale=Sale(invoice_no="INV-"+datetime.now().strftime("%y%m%d%H%M%S%f"),customer_id=customer_id,user_id=current_user.id,payment_method=request.form.get("payment_method","Cash"))
            db.session.add(sale); db.session.flush()
            remaining=qty; subtotal=0
            for b in batches:
                take=min(remaining,b.quantity)
                if take:
                    b.quantity-=take; subtotal+=take*b.selling_price
                    db.session.add(SaleItem(sale_id=sale.id,medicine_id=med.id,batch_id=b.id,quantity=take,unit_price=b.selling_price,unit_cost=b.purchase_price))
                    db.session.add(StockMovement(batch_id=b.id,movement_type="Sale",quantity=-take,note=sale.invoice_no))
                    remaining-=take
                if not remaining: break
            sale.subtotal=subtotal; sale.discount=min(max(float(request.form.get("discount") or 0),0),subtotal); sale.tax=round((subtotal-sale.discount)*0.05,2); sale.total=round(subtotal-sale.discount+sale.tax,2)
            log("Sale completed",sale.invoice_no); db.session.commit(); flash(f"Sale completed: {sale.invoice_no}","success"); return redirect(url_for("main.invoice",sid=sale.id))
        except Exception as e:
            db.session.rollback(); flash(str(e),"danger"); return redirect(url_for("main.billing"))
    return render_template("billing.html",medicines=Medicine.query.order_by(Medicine.name).all(),customers=Customer.query.all())
@bp.route("/invoice/<int:sid>")
@login_required
def invoice(sid):
    s=Sale.query.get_or_404(sid); return render_template("invoice.html",sale=s)
@bp.route("/invoice/<int:sid>.pdf")
@login_required
def invoice_pdf(sid):
    s=Sale.query.get_or_404(sid); buf=BytesIO(); c=canvas.Canvas(buf); y=800
    c.setFont("Helvetica-Bold",18); c.drawString(50,y,"MediStock - Pharmacy Invoice"); y-=35
    c.setFont("Helvetica",10); c.drawString(50,y,f"Invoice: {s.invoice_no}"); y-=18; c.drawString(50,y,f"Date: {s.created_at.strftime('%d-%m-%Y %H:%M')}"); y-=28
    for item in s.items:
        c.drawString(50,y,f"{item.medicine.name} | Batch {item.batch.batch_no} | {item.quantity} x Rs.{item.unit_price:.2f}"); y-=18
    y-=15; c.drawString(50,y,f"Subtotal: Rs.{s.subtotal:.2f}  Discount: Rs.{s.discount:.2f}  GST: Rs.{s.tax:.2f}  Total: Rs.{s.total:.2f}")
    c.save(); buf.seek(0); return send_file(buf,as_attachment=True,download_name=f"{s.invoice_no}.pdf",mimetype="application/pdf")
@bp.route("/sales")
@login_required
def sales():
    return render_template("sales.html",sales=Sale.query.order_by(Sale.created_at.desc()).all())
@bp.route("/expiry")
@login_required
def expiry():
    today=date.today(); batches=Batch.query.filter(Batch.quantity>0).order_by(Batch.expiry_date).all()
    return render_template("expiry.html",batches=batches,today=today)
@bp.route("/reports")
@login_required
def reports():
    sales=Sale.query.order_by(Sale.created_at).all()
    labels=[s.created_at.strftime("%d %b") for s in sales[-14:]]
    values=[s.total for s in sales[-14:]]
    profit_by_sale={s.id: round(s.subtotal-sum(i.quantity*i.unit_cost for i in s.items),2) for s in sales}
    return render_template("reports.html",labels=labels,values=values,sales=sales,profit_by_sale=profit_by_sale)
@bp.route("/reports/sales.csv")
@login_required
def sales_csv():
    out=StringIO(); w=csv.writer(out); w.writerow(["Invoice","Date","Customer","Payment","Revenue","Gross profit"])
    for s in Sale.query.order_by(Sale.created_at.desc()).all():
        cost=sum(i.quantity*i.unit_cost for i in s.items); w.writerow([s.invoice_no,s.created_at.isoformat(),s.customer.name if s.customer else "Walk-in",s.payment_method,s.total,round(s.subtotal-cost,2)])
    r=make_response(out.getvalue()); r.headers["Content-Disposition"]="attachment; filename=sales_report.csv"; r.headers["Content-Type"]="text/csv"; return r
@bp.route("/expenses",methods=["GET","POST"])
@login_required
def expenses():
    if request.method=="POST":
        db.session.add(Expense(category=request.form["category"],description=request.form.get("description"),amount=float(request.form["amount"]),expense_date=date.fromisoformat(request.form["expense_date"]))); db.session.commit(); flash("Expense saved.","success"); return redirect(url_for("main.expenses"))
    return render_template("expenses.html",expenses=Expense.query.order_by(Expense.expense_date.desc()).all(),today=date.today().isoformat())
@bp.route("/notifications")
@login_required
def notifications():
    ns=Notification.query.order_by(Notification.created_at.desc()).all()
    for n in ns: n.read=True
    db.session.commit(); return render_template("notifications.html",notifications=ns)
@bp.route("/users",methods=["GET","POST"])
@login_required
def users():
    if current_user.role!="admin": abort(403)
    if request.method=="POST":
        u=User(username=request.form["username"],full_name=request.form["full_name"],role=request.form["role"]); u.set_password(request.form["password"]); db.session.add(u); db.session.commit(); flash("User created.","success")
    return render_template("users.html",users=User.query.all())
@bp.route("/settings",methods=["GET","POST"])
@login_required
def settings():
    if request.method=="POST":
        current_user.full_name=request.form.get("full_name",current_user.full_name)
        if request.form.get("new_password"): current_user.set_password(request.form["new_password"])
        db.session.commit(); flash("Profile updated.","success")
    return render_template("settings.html")
@bp.route("/backup")
@login_required
def backup():
    if current_user.role!="admin": abort(403)
    path=os.path.join(os.path.dirname(os.path.dirname(__file__)),"instance","medistock.db")
    return send_file(path,as_attachment=True,download_name="medistock_backup.db")

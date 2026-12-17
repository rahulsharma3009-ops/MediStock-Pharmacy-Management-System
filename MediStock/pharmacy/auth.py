from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from .models import User, AuditLog
from .extensions import db
bp=Blueprint("auth",__name__)
@bp.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=User.query.filter_by(username=request.form.get("username","").strip()).first()
        if u and u.active and u.check_password(request.form.get("password","")):
            login_user(u)
            db.session.add(AuditLog(user_id=u.id,action="Login",details="Successful login")); db.session.commit()
            return redirect(url_for("main.dashboard"))
        flash("Invalid username or password.","danger")
    return render_template("login.html")
@bp.route("/logout")
@login_required
def logout():
    logout_user(); return redirect(url_for("auth.login"))

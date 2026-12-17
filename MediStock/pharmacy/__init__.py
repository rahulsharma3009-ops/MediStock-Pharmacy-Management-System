from flask import Flask
from config import Config
from .extensions import db, login_manager, csrf
from datetime import date, timedelta
def create_app():
    app=Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    import os
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app); login_manager.init_app(app); csrf.init_app(app)
    from . import models
    from .auth import bp as auth_bp
    from .views import bp as main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    from datetime import timedelta
    @app.context_processor
    def inject_helpers(): return {'timedelta': timedelta}
    with app.app_context():
        db.create_all()
        from .seed import seed_if_empty
        seed_if_empty()
    return app

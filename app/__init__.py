from dotenv import load_dotenv

load_dotenv()
from flask import Flask, g
from flask_cors import CORS
from flask_smorest import Api

from .config import Config
from .extensions import db, migrate
from .utils.errors import register_error_handlers
from .utils.logging import configure_logging
from .services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)


def create_app(test_config: dict | None = None):

    app = Flask(__name__)
    configure_logging()
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    migrate.init_app(app, db)

    CORS(
        app,
        resources={
            r"/api/*": {"origins": app.config.get("CORS_ORIGINS")}
        },
        expose_headers=["X-Total-Count", "X-Page", "X-Page-Size"],
    )

    @app.after_request
    def add_pagination_headers(response):
        headers = getattr(g, "_pagination_headers", None)
        if headers:
            for k, v in headers.items():
                response.headers[k] = v
        return response

    api = Api(app)

    from app.resources.broker.building_routes import blp as broker_building_blp
    from app.resources.broker.client_routes import blp as broker_clients_blp
    from app.resources.broker.geography_routes import (
        blp as broker_geography_blp,
    )
    from app.resources.broker.policy_routes import blp as broker_policy_blp
    from app.resources.admin.broker_routes import blp as admin_broker_blp
    from app.resources.admin.currency_routes import blp as admin_currency_blp
    from app.resources.admin.fee_configuration_routes import (
        blp as admin_fee_cfg_blp,
    )
    from app.resources.admin.risk_factor_configuration_routes import (
        blp as admin_risk_factor_cfg,
    )
    from app.resources.admin.report_routes import blp as admin_report_blp

    api.register_blueprint(broker_geography_blp)
    api.register_blueprint(broker_clients_blp)
    api.register_blueprint(broker_building_blp)
    api.register_blueprint(broker_policy_blp)
    api.register_blueprint(admin_broker_blp)
    api.register_blueprint(admin_currency_blp)
    api.register_blueprint(admin_fee_cfg_blp)
    api.register_blueprint(admin_risk_factor_cfg)
    api.register_blueprint(admin_report_blp)

    register_error_handlers(app)

    with app.app_context():
        try:
            PolicyExpirationSyncService(db.session).ensure_daily_expiration()
        except Exception:
            app.logger.exception(
                "Policy expiration sync failed during app startup."
            )

    return app

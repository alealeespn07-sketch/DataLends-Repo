from flask import Blueprint, jsonify
from app.services.dashboard_service import get_dashboard, DashboardError
from app.services.kpi_service import run_kpi_analysis, KPIError

kpis_bp = Blueprint("kpis", __name__)


@kpis_bp.get("/dashboards/<int:dashboard_id>/kpis")
def dashboard_kpis(dashboard_id):
    try:
        dashboard = get_dashboard(dashboard_id)

        results = run_kpi_analysis(
            dashboard["dataset_id"],
            dashboard["config"].get("kpis", [])
        )

        return jsonify(results)

    except DashboardError as error:
        return jsonify({
            "error": str(error)
        }), error.status_code

    except KPIError as error:
        return jsonify({
            "error": str(error)
        }), error.status_code
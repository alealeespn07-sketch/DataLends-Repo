import base64
import binascii
import re

from flask import Blueprint, request, jsonify, send_file

from app.repositories import dataset_repository
from app.services.dashboard_service import get_dashboard, DashboardError
from app.services.analysis_service import (
    run_analysis,
    run_pivot_analysis,
    AnalysisError
)
from app.services.kpi_service import run_kpi_analysis, KPIError
from app.services.pdf_service import generate_dashboard_pdf, PDFError


reports_bp = Blueprint("reports", __name__)

IMAGE_PATTERN = re.compile(
    r"^data:image/(png|jpeg);base64,(.+)$",
    re.DOTALL
)


def decode_chart_images(raw_images, valid_chart_ids):
    if not isinstance(raw_images, dict):
        return {}

    decoded = {}

    for chart_id, data_uri in raw_images.items():
        if chart_id not in valid_chart_ids or not isinstance(data_uri, str):
            continue

        if len(data_uri) > 11 * 1024 * 1024:
            continue

        match = IMAGE_PATTERN.match(data_uri)

        if not match:
            continue

        try:
            image_data = base64.b64decode(
                match.group(2),
                validate=True
            )
        except (binascii.Error, ValueError):
            continue

        if len(image_data) <= 8 * 1024 * 1024:
            decoded[chart_id] = image_data

    return decoded


@reports_bp.post("/dashboards/<int:dashboard_id>/pdf")
def export_dashboard_pdf(dashboard_id):
    try:
        dashboard = get_dashboard(dashboard_id)

        dataset = dataset_repository.get_dataset(
            dashboard["dataset_id"]
        )

        if not dataset:
            return jsonify({
                "error": "Dataset no encontrado."
            }), 404

        config = dashboard["config"]

        # Calcular indicadores
        kpis = run_kpi_analysis(
            dashboard["dataset_id"],
            config.get("kpis", [])
        )

        chart_configs = config.get("charts", [])
        charts = []

        # Procesar todas las visualizaciones
        for item in chart_configs:
            try:
                if item.get("chart_type") == "pivot":
                    result = run_pivot_analysis(
                        dashboard["dataset_id"],
                        item.get("rows"),
                        item.get("columns"),
                        item.get("values")
                    )

                    description = (
                        "Tabla dinámica · Filas: "
                        + ", ".join(item.get("rows", []))
                        + " · Columnas: "
                        + (
                            ", ".join(item.get("columns", []))
                            or "Sin columnas"
                        )
                    )

                else:
                    result = run_analysis(
                        dashboard["dataset_id"],
                        item.get("x"),
                        item.get("y"),
                        item.get("aggregation", "sum"),
                        item.get("chart_type", "bar")
                    )

                    operation = {
                        "sum": "Suma",
                        "average": "Promedio",
                        "count": "Conteo"
                    }.get(
                        item.get("aggregation"),
                        item.get("aggregation")
                    )

                    description = (
                        f"{operation} por {item.get('x')} "
                        f"· {item.get('y') or 'Registros'}"
                    )

                charts.append({
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "chart_type": item.get("chart_type"),
                    "description": description,
                    "result": result
                })

            except AnalysisError as error:
                charts.append({
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "chart_type": item.get("chart_type"),
                    "description": "",
                    "error": str(error)
                })

        # Recibir imágenes de Chart.js
        valid_chart_ids = {
            item.get("id")
            for item in chart_configs
            if item.get("chart_type") != "pivot"
        }

        body = request.get_json(silent=True) or {}

        chart_images = decode_chart_images(
            body.get("chart_images", {}),
            valid_chart_ids
        )

        # Construir documento
        pdf = generate_dashboard_pdf(
            dashboard,
            dataset,
            kpis,
            charts,
            chart_images
        )

        filename = f"DataLends-dashboard-{dashboard_id}.pdf"

        return send_file(
            pdf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )

    except DashboardError as error:
        return jsonify({
            "error": str(error)
        }), error.status_code

    except (KPIError, AnalysisError, PDFError) as error:
        code = getattr(error, "status_code", 400)

        return jsonify({
            "error": str(error)
        }), code

    except Exception as error:
        return jsonify({
            "error": f"No se pudo generar el informe: {error}"
        }), 500
import base64
import binascii
import re

from flask import Blueprint,jsonify,request,send_file

from app.repositories import dataset_repository
from app.services.analysis_service import (
    AnalysisError,
    run_analysis,
    run_pivot_analysis
)
from app.services.ai_report_service import (
    AIReportError,
    generate_ai_report
)
from app.services.dashboard_service import (
    DashboardError,
    get_dashboard
)
from app.services.kpi_service import (
    KPIError,
    run_kpi_analysis
)
from app.services.pdf_service import (
    PDFError,
    generate_dashboard_pdf
)


ai_reports_bp=Blueprint("ai_reports",__name__)

IMAGE_PATTERN=re.compile(
    r"^data:image/(png|jpeg);base64,(.+)$",
    re.DOTALL
)


def decode_image(
    data_uri,
    max_encoded_size=11*1024*1024,
    max_decoded_size=8*1024*1024
):
    if not isinstance(data_uri,str):
        return None

    if len(data_uri)>max_encoded_size:
        return None

    match=IMAGE_PATTERN.match(data_uri)

    if not match:
        return None

    try:
        image_data=base64.b64decode(
            match.group(2),
            validate=True
        )
    except (binascii.Error,ValueError):
        return None

    return image_data if len(image_data)<=max_decoded_size else None


def decode_chart_images(raw_images,valid_chart_ids):
    if not isinstance(raw_images,dict):
        return {}

    decoded={}

    for chart_id,data_uri in raw_images.items():
        if chart_id not in valid_chart_ids:
            continue

        image_data=decode_image(data_uri)

        if image_data:
            decoded[chart_id]=image_data

    return decoded


def collect_dashboard_charts(dataset_id,chart_configs):
    charts=[]

    for item in chart_configs:
        try:
            if item.get("chart_type")=="pivot":
                result=run_pivot_analysis(
                    dataset_id,
                    item.get("rows"),
                    item.get("columns"),
                    item.get("values")
                )

                description=(
                    "Tabla dinámica · Filas: "+
                    ", ".join(item.get("rows",[]))+
                    " · Columnas: "+
                    (", ".join(item.get("columns",[])) or "Sin columnas")
                )

            else:
                result=run_analysis(
                    dataset_id,
                    item.get("x"),
                    item.get("y"),
                    item.get("aggregation","sum"),
                    item.get("chart_type","bar")
                )

                operation={
                    "sum":"Suma",
                    "average":"Promedio",
                    "count":"Conteo"
                }.get(
                    item.get("aggregation"),
                    item.get("aggregation")
                )

                description=(
                    f"{operation} por {item.get('x')} · "+
                    f"{item.get('y') or 'Registros'}"
                )

            charts.append({
                "id":item.get("id"),
                "title":item.get("title"),
                "chart_type":item.get("chart_type"),
                "description":description,
                "result":result
            })

        except AnalysisError as error:
            charts.append({
                "id":item.get("id"),
                "title":item.get("title"),
                "chart_type":item.get("chart_type"),
                "description":"",
                "error":str(error)
            })

    return charts


@ai_reports_bp.post("/dashboards/<int:dashboard_id>/ai-pdf")
def export_dashboard_ai_pdf(dashboard_id):
    try:
        dashboard=get_dashboard(dashboard_id)

        dataset=dataset_repository.get_dataset(
            dashboard["dataset_id"]
        )

        if not dataset:
            return jsonify({
                "error":"Dataset no encontrado."
            }),404

        config=dashboard["config"]

        # Calcular KPI
        kpis=run_kpi_analysis(
            dashboard["dataset_id"],
            config.get("kpis",[])
        )

        # Obtener resultados de gráficos y tablas
        charts=collect_dashboard_charts(
            dashboard["dataset_id"],
            config.get("charts",[])
        )

        # La IA recibe únicamente los resultados agregados.
        ai_report=generate_ai_report(
            dataset,
            kpis,
            charts
        )

        body=request.get_json(silent=True) or {}

        valid_chart_ids={
            str(item.get("id"))
            for item in config.get("charts",[])
            if item.get("chart_type")!="pivot"
            and item.get("id") is not None
        }

        chart_images=decode_chart_images(
            body.get("chart_images",{}),
            valid_chart_ids
        )

        kpi_image=decode_image(
            body.get("kpi_image")
        )

        # Generar el documento con el análisis de IA.
        pdf=generate_dashboard_pdf(
            dashboard,
            dataset,
            kpis,
            charts,
            chart_images,
            ai_report=ai_report,
            kpi_image=kpi_image
        )

        return send_file(
            pdf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=(
                f"DataLends-dashboard-{dashboard_id}-con-IA.pdf"
            )
        )

    except DashboardError as error:
        return jsonify({
            "error":str(error)
        }),error.status_code

    except (
        KPIError,
        AnalysisError,
        PDFError,
        AIReportError
    ) as error:
        return jsonify({
            "error":str(error)
        }),getattr(error,"status_code",400)

    except Exception as error:
        return jsonify({
            "error":f"No se pudo generar el informe con IA: {error}"
        }),500
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.styles import ParagraphStyle,getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle
)


class PDFError(Exception):
    pass


def text(value):
    return escape(str(value if value is not None else "—"))


def paragraph_text(value):
    return text(value).replace("\n","<br/>")


def number(value):
    if value is None:
        return "—"

    try:
        return f"{float(value):,.2f}".rstrip("0").rstrip(".")
    except (TypeError,ValueError):
        return str(value)


def make_table(columns,rows,width,styles,max_rows=None):
    if not columns:
        return Paragraph(
            "No hay columnas para mostrar.",
            styles["Body"]
        )

    data=[[
        Paragraph(
            f"<b>{text(column)}</b>",
            styles["TableHeader"]
        )
        for column in columns
    ]]

    source_rows=rows or []

    if max_rows is not None:
        source_rows=source_rows[:max_rows]

    for row in source_rows:
        if isinstance(row,dict):
            values=[row.get(column) for column in columns]
        else:
            values=list(row)

        data.append([
            Paragraph(
                text(value),
                styles["TableCell"]
            )
            for value in values[:len(columns)]
        ])

    col_width=width/len(columns)

    table=Table(
        data,
        colWidths=[col_width]*len(columns),
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17243A")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#DCE3EC")),
        ("BACKGROUND",(0,1),(-1,-1),colors.white),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[
            colors.white,
            colors.HexColor("#F5F7FA")
        ]),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),5),
        ("RIGHTPADDING",(0,0),(-1,-1),5),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5)
    ]))

    return table


def valid_image(image_data):
    if not image_data:
        return None

    try:
        ImageReader(BytesIO(image_data))
        return Image(BytesIO(image_data))
    except Exception:
        return None


def generate_dashboard_pdf(
    dashboard,
    dataset,
    kpis,
    charts,
    chart_images,
    ai_report=None,
    kpi_image=None
):
    output=BytesIO()
    page_size=landscape(A4)

    doc=SimpleDocTemplate(
        output,
        pagesize=page_size,
        rightMargin=15*mm,
        leftMargin=15*mm,
        topMargin=17*mm,
        bottomMargin=17*mm,
        title=f"Informe - {dashboard['name']}",
        author="DataLends"
    )

    base=getSampleStyleSheet()

    styles={
        "Title":ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=27,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#17243A"),
            spaceAfter=5
        ),
        "Subtitle":ParagraphStyle(
            "ReportSubtitle",
            parent=base["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#637188"),
            leading=13,
            spaceAfter=4
        ),
        "Section":ParagraphStyle(
            "ReportSection",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#17243A"),
            spaceBefore=8,
            spaceAfter=8
        ),
        "ChartTitle":ParagraphStyle(
            "ReportChartTitle",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#17243A"),
            spaceBefore=4,
            spaceAfter=4
        ),
        "Body":ParagraphStyle(
            "ReportBody",
            parent=base["BodyText"],
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#526176"),
            spaceAfter=5
        ),
        "AIText":ParagraphStyle(
            "ReportAIText",
            parent=base["BodyText"],
            fontSize=9,
            leading=14,
            textColor=colors.HexColor("#34445B"),
            leftIndent=8,
            rightIndent=8,
            spaceBefore=3,
            spaceAfter=8
        ),
        "MetricLabel":ParagraphStyle(
            "MetricLabel",
            parent=base["Normal"],
            fontSize=8,
            textColor=colors.HexColor("#637188"),
            leading=11
        ),
        "TableHeader":ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=9,
            textColor=colors.white
        ),
        "TableCell":ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontSize=6.5,
            leading=8.5,
            textColor=colors.HexColor("#263449")
        ),
        "Small":ParagraphStyle(
            "ReportSmall",
            parent=base["Normal"],
            fontSize=7,
            leading=10,
            textColor=colors.HexColor("#7B8798")
        )
    }

    is_ai_report=isinstance(ai_report,dict)

    chart_analyses=(
        ai_report.get("chart_analyses",{})
        if is_ai_report else {}
    )

    story=[
        Paragraph("Informe de análisis",styles["Title"]),
        Paragraph(text(dashboard["name"]),styles["Subtitle"]),
        Paragraph(
            f"Dataset: <b>{text(dataset['name'])}</b> &nbsp; | &nbsp; "
            f"Registros: <b>{int(dataset['row_count']):,}</b> &nbsp; | &nbsp; "
            f"Columnas: <b>{int(dataset['column_count'])}</b>",
            styles["Subtitle"]
        ),
        Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            styles["Small"]
        ),
        Spacer(1,5*mm),
        Paragraph("Indicadores KPI",styles["Section"])
    ]

    # Captura real de las tarjetas KPI para el informe inteligente.
    captured_kpi_image=(
        valid_image(kpi_image)
        if is_ai_report else None
    )

    if captured_kpi_image:
        captured_kpi_image._restrictSize(
            doc.width,
            55*mm
        )
        captured_kpi_image.hAlign="LEFT"

        story.extend([
            captured_kpi_image,
            Spacer(1,3*mm)
        ])

    elif kpis:
        cards=[]

        for item in kpis:
            operation={
                "sum":"Suma",
                "average":"Promedio",
                "count":"Conteo"
            }.get(
                item["aggregation"],
                item["aggregation"]
            )

            cards.append(Paragraph(
                f"{text(item['title'])}<br/>"
                f"<font size='17' color='#17243A'>"
                f"<b>{text(number(item['value']))}</b>"
                f"</font><br/>"
                f"<font size='7' color='#7B8798'>"
                f"{text(operation)} · {text(item['field'])}"
                f"</font>",
                styles["MetricLabel"]
            ))

        per_row=4

        for start in range(0,len(cards),per_row):
            row=cards[start:start+per_row]

            while len(row)<per_row:
                row.append(Paragraph("",styles["MetricLabel"]))

            card_table=Table(
                [row],
                colWidths=[doc.width/per_row]*per_row
            )

            card_table.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#F3F6FA")),
                ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#DFE5ED")),
                ("INNERGRID",(0,0),(-1,-1),0.5,colors.HexColor("#DFE5ED")),
                ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                ("LEFTPADDING",(0,0),(-1,-1),9),
                ("RIGHTPADDING",(0,0),(-1,-1),9),
                ("TOPPADDING",(0,0),(-1,-1),10),
                ("BOTTOMPADDING",(0,0),(-1,-1),10)
            ]))

            story.extend([
                card_table,
                Spacer(1,3*mm)
            ])

    else:
        story.append(Paragraph(
            "Este dashboard no tiene indicadores KPI configurados.",
            styles["Body"]
        ))

    # Interpretación de los KPI en el PDF con IA.
    if is_ai_report and ai_report.get("kpi_analysis"):
        story.extend([
            Paragraph(
                "Interpretación de los indicadores",
                styles["ChartTitle"]
            ),
            Paragraph(
                paragraph_text(ai_report["kpi_analysis"]),
                styles["AIText"]
            )
        ])

    story.extend([
        Spacer(1,2*mm),
        Paragraph("Visualizaciones",styles["Section"])
    ])

    if not charts:
        story.append(Paragraph(
            "Este dashboard no tiene visualizaciones guardadas.",
            styles["Body"]
        ))

    # Procesamiento de todos los gráficos y tablas.
    for index,item in enumerate(charts):
        if index>0:
            story.append(PageBreak())

        chart_id=str(item.get("id") or "")

        story.append(Paragraph(
            text(item.get("title") or f"Visualización {index+1}"),
            styles["ChartTitle"]
        ))

        if item.get("description"):
            story.append(Paragraph(
                text(item["description"]),
                styles["Small"]
            ))

        # Explicación antes de cada imagen.
        ai_text=(
            chart_analyses.get(chart_id)
            if is_ai_report else None
        )

        if ai_text:
            story.append(Paragraph(
                paragraph_text(ai_text),
                styles["AIText"]
            ))

        if item.get("error"):
            story.append(Paragraph(
                f"No se pudo generar esta visualización: {text(item['error'])}",
                styles["Body"]
            ))
            continue

        # Tablas dinámicas.
        if item.get("chart_type")=="pivot":
            result=item.get("result") or {}

            story.append(make_table(
                result.get("columns",[]),
                result.get("rows",[]),
                doc.width,
                styles,
                max_rows=500
            ))

            if result.get("total_rows",0)>500:
                story.append(Paragraph(
                    "Se muestran los primeros 500 registros de la tabla dinámica.",
                    styles["Small"]
                ))

            continue

        # Gráficos normales.
        chart_image=valid_image(
            chart_images.get(chart_id)
        )

        if chart_image:
            chart_image._restrictSize(
                doc.width,
                125*mm
            )

            chart_image.hAlign="CENTER"
            story.append(chart_image)

        else:
            # Alternativa cuando no llega la imagen.
            result=item.get("result") or {}

            labels=result.get("labels",[])
            values=result.get("values",[])

            rows=[
                {
                    "Categoría":label,
                    "Valor":number(value)
                }
                for label,value in zip(labels,values)
            ]

            story.append(make_table(
                ["Categoría","Valor"],
                rows,
                doc.width,
                styles,
                max_rows=30
            ))

            story.append(Paragraph(
                "No se recibió la imagen del gráfico; "
                "se incluyen sus resultados en una tabla.",
                styles["Small"]
            ))

    # Resumen general al final del informe inteligente.
    if is_ai_report and ai_report.get("summary"):
        story.extend([
            PageBreak(),
            Paragraph(
                "Resumen general del dashboard",
                styles["Section"]
            ),
            Paragraph(
                paragraph_text(ai_report["summary"]),
                styles["AIText"]
            )
        ])

    def draw_footer(canvas,document):
        canvas.saveState()

        canvas.setStrokeColor(
            colors.HexColor("#E0E5EC")
        )
        canvas.setLineWidth(0.5)

        canvas.line(
            15*mm,
            12*mm,
            page_size[0]-15*mm,
            12*mm
        )

        canvas.setFont("Helvetica",7)
        canvas.setFillColor(
            colors.HexColor("#7B8798")
        )

        canvas.drawString(
            15*mm,
            8*mm,
            "DataLends · Informe generado automáticamente"
        )

        canvas.drawRightString(
            page_size[0]-15*mm,
            8*mm,
            f"Página {document.page}"
        )

        canvas.restoreState()

    try:
        doc.build(
            story,
            onFirstPage=draw_footer,
            onLaterPages=draw_footer
        )
    except Exception as error:
        raise PDFError(
            f"No se pudo construir el PDF: {error}"
        ) from error

    output.seek(0)
    return output
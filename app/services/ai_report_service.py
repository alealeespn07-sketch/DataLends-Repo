
import json
import math
import socket
from datetime import date,datetime
from urllib.error import HTTPError,URLError
from urllib.parse import quote
from urllib.request import Request,urlopen

from flask import current_app


class AIReportError(Exception):
    def __init__(self,message,status_code=502):
        super().__init__(message)
        self.status_code=status_code


SYSTEM_PROMPT="""
Eres un analista de datos especializado en pequeños negocios.

Redactas en español claro, profesional y fácil de entender para una
persona sin conocimientos técnicos.

Analiza exclusivamente los indicadores y resultados agregados que recibes.
No tienes acceso a los registros originales.

REGLAS IMPORTANTES:
- No inventes cifras ni resultados.
- No inventes causas, fechas o comparaciones.
- No afirmes que un negocio está creciendo o empeorando si los datos no permiten comprobarlo.
- Cuando falte contexto, indícalo.
- No repitas todos los números sin explicar qué significan.
- No generes recomendaciones genéricas.
- No supongas que todos los datasets representan ventas.

PARA CADA VISUALIZACIÓN:
Explica brevemente qué representa el gráfico y cuál es su hallazgo
más relevante según los datos disponibles.

Para tablas dinámicas, explica qué dimensiones y métricas resumen.
Si una visualización tiene un error, indícalo sin intentar interpretarla.

PARA LOS KPI:
Escribe una interpretación breve de los indicadores disponibles.

RESUMEN FINAL:
Escribe entre 3 y 5 frases que describan el comportamiento general
de los datos y los resultados más importantes.

DEVUELVE EXCLUSIVAMENTE UN OBJETO JSON VÁLIDO CON ESTA ESTRUCTURA:

{
  "kpi_analysis": "Interpretación breve de los KPI",
  "chart_analyses": [
    {
      "id": "identificador exacto",
      "analysis": "Interpretación del gráfico"
    }
  ],
  "summary": "Resumen general de 3 a 5 frases"
}

Incluye una entrada por cada visualización recibida y conserva exactamente
su identificador. No incluyas Markdown ni texto fuera del JSON.
""".strip()


def clean_text(value,limit=1200):
    return str(value if value is not None else "").strip()[:limit]


def json_safe(value):
    if value is None or isinstance(value,(str,bool,int)):
        return value

    if isinstance(value,float):
        return value if math.isfinite(value) else None

    if isinstance(value,(datetime,date)):
        return value.isoformat()

    if isinstance(value,dict):
        return {
            str(key):json_safe(item)
            for key,item in value.items()
        }

    if isinstance(value,(list,tuple)):
        return [json_safe(item) for item in value]

    item_method=getattr(value,"item",None)

    if callable(item_method):
        try:
            return json_safe(item_method())
        except (ValueError,TypeError):
            pass

    iso_method=getattr(value,"isoformat",None)

    if callable(iso_method):
        try:
            return iso_method()
        except (ValueError,TypeError):
            pass

    return clean_text(value,300)


def prepare_visualizations(charts):
    prepared=[]

    for chart in charts or []:
        item={
            "id":str(chart.get("id") or ""),
            "title":clean_text(chart.get("title"),120),
            "type":chart.get("chart_type"),
            "description":clean_text(
                chart.get("description"),300
            )
        }

        if chart.get("error"):
            item["error"]=clean_text(
                chart.get("error"),250
            )
        else:
            result=chart.get("result") or {}

            if chart.get("chart_type")=="pivot":
                rows=result.get("rows",[]) or []
                columns=result.get("columns",[]) or []

                item["data"]={
                    "columns":json_safe(columns[:30]),
                    "rows":json_safe(rows[:50]),
                    "total_rows":json_safe(
                        result.get("total_rows",len(rows))
                    ),
                    "rows_sent":min(len(rows),50)
                }
            else:
                item["data"]={
                    "x_label":json_safe(result.get("x_label")),
                    "y_label":json_safe(result.get("y_label")),
                    "aggregation":json_safe(
                        result.get("aggregation")
                    ),
                    "labels":json_safe(
                        (result.get("labels",[]) or [])[:30]
                    ),
                    "values":json_safe(
                        (result.get("values",[]) or [])[:30]
                    )
                }

        prepared.append(item)

    return prepared


def extract_openai(data):
    choices=data.get("choices") or []

    if not choices:
        raise AIReportError(
            "El proveedor no devolvió una respuesta."
        )

    message=choices[0].get("message") or {}
    content=message.get("content")

    if isinstance(content,str) and content.strip():
        return content.strip()

    if isinstance(content,list):
        parts=[
            part.get("text","")
            for part in content
            if isinstance(part,dict) and part.get("text")
        ]

        result="\n".join(parts).strip()

        if result:
            return result

    raise AIReportError("El proveedor devolvió una respuesta vacía.")


def extract_anthropic(data):
    blocks=data.get("content") or []

    parts=[
        block.get("text","")
        for block in blocks
        if isinstance(block,dict)
        and block.get("type")=="text"
        and block.get("text")
    ]

    result="\n".join(parts).strip()

    if not result:
        raise AIReportError("Anthropic devolvió una respuesta vacía.")

    return result


def extract_gemini(data):
    candidates=data.get("candidates") or []

    if not candidates:
        feedback=data.get("promptFeedback") or {}
        reason=feedback.get("blockReason")
        detail=f" Motivo: {reason}." if reason else ""

        raise AIReportError(
            "Gemini no devolvió una respuesta."+detail
        )

    content=candidates[0].get("content") or {}
    parts=content.get("parts") or []

    result="\n".join(
        part.get("text","")
        for part in parts
        if isinstance(part,dict) and part.get("text")
    ).strip()

    if not result:
        raise AIReportError("Gemini devolvió una respuesta vacía.")

    return result


def parse_json_text(raw_text):
    content=str(raw_text or "").strip()

    if content.startswith("```"):
        lines=content.splitlines()

        if lines and lines[0].startswith("```"):
            lines=lines[1:]

        if lines and lines[-1].strip()=="```":
            lines=lines[:-1]

        content="\n".join(lines).strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start=content.find("{")
        end=content.rfind("}")

        if start>=0 and end>start:
            try:
                return json.loads(content[start:end+1])
            except json.JSONDecodeError:
                pass

        raise AIReportError(
            "La IA no devolvió un JSON válido. "
            "Prueba otro modelo o proveedor."
        )


def provider_error_message(raw_body,status_code):
    body_text=raw_body.decode(
        "utf-8",errors="replace"
    )

    lower=body_text.lower()

    if (
        "error code: 1010" in lower
        or "browser_signature_banned" in lower
    ):
        return (
            "Cloudflare bloqueó la identificación del cliente HTTP "
            "antes de llegar a Groq. Comprueba que estás utilizando "
            "la versión actualizada de ai_report_service.py."
        )

    detail=""

    try:
        data=json.loads(body_text)
        error=data.get("error",{})

        if isinstance(error,dict):
            detail=error.get("message") or error.get("detail") or ""
        elif isinstance(error,str):
            detail=error

        if not detail:
            detail=data.get("message","")

    except Exception:
        detail=body_text[:350]

    if status_code==401:
        message="La clave API no es válida. Revisa AI_API_KEY."
    elif status_code==403:
        message="El proveedor rechazó el acceso. Revisa los permisos de la API."
    elif status_code==404:
        message="No se encontró el endpoint o modelo. Revisa AI_API_URL y AI_MODEL."
    elif status_code==429:
        message="El proveedor alcanzó un límite de uso o no dispone de crédito."
    else:
        message=f"El proveedor respondió con el código HTTP {status_code}."

    if detail:
        message+=f" Detalle: {clean_text(detail,350)}"

    return message


def send_request(url,payload,headers,timeout):
    request_headers={
        "User-Agent":"DataLends/1.0 (AI Report Generator)",
        "Accept":"application/json",
        **headers
    }

    request=Request(
        url,
        data=json.dumps(
            payload,ensure_ascii=False
        ).encode("utf-8"),
        headers=request_headers,
        method="POST"
    )

    try:
        with urlopen(request,timeout=timeout) as response:
            body=response.read()

        return json.loads(body.decode("utf-8"))

    except HTTPError as error:
        body=error.read()

        raise AIReportError(
            provider_error_message(body,error.code),502
        ) from error

    except (TimeoutError,socket.timeout) as error:
        raise AIReportError(
            "La generación del análisis tardó demasiado.",
            504
        ) from error

    except URLError as error:
        raise AIReportError(
            "No se pudo conectar con el proveedor de IA. "
            "Comprueba tu conexión y AI_API_URL."
        ) from error

    except (json.JSONDecodeError,UnicodeDecodeError) as error:
        raise AIReportError(
            "El proveedor devolvió una respuesta que no se pudo leer."
        ) from error

# PROVEEDOR 1: OPENAI Y APIS COMPATIBLES

def call_openai_compatible(
    api_url,api_key,model,user_prompt,max_tokens
):
    token_parameter=current_app.config.get(
        "AI_TOKEN_PARAMETER","max_completion_tokens"
    )

    if token_parameter not in {
        "max_completion_tokens","max_tokens"
    }:
        raise AIReportError(
            "AI_TOKEN_PARAMETER debe ser max_completion_tokens o max_tokens.",
            500
        )

    payload={
        "model":model,
        "messages":[
            {"role":"system","content":SYSTEM_PROMPT},
            {"role":"user","content":user_prompt}
        ],
        token_parameter:max_tokens
    }

    if current_app.config.get("AI_JSON_MODE",True):
        payload["response_format"]={"type":"json_object"}

    data=send_request(
        api_url,
        payload,
        {
            "Authorization":f"Bearer {api_key}",
            "Content-Type":"application/json"
        },
        current_app.config.get("AI_TIMEOUT_SECONDS",75)
    )

    return extract_openai(data)


# PROVEEDOR 2: ANTHROPIC CLAUDE

def call_anthropic(
    api_url,api_key,model,user_prompt,max_tokens
):
    payload={
        "model":model,
        "max_tokens":max_tokens,
        "system":SYSTEM_PROMPT,
        "messages":[
            {"role":"user","content":user_prompt}
        ]
    }

    data=send_request(
        api_url,
        payload,
        {
            "x-api-key":api_key,
            "anthropic-version":current_app.config.get(
                "AI_ANTHROPIC_VERSION","2023-06-01"
            ),
            "Content-Type":"application/json"
        },
        current_app.config.get("AI_TIMEOUT_SECONDS",75)
    )

    return extract_anthropic(data)


# PROVEEDOR 3: GOOGLE GEMINI

def call_gemini(
    api_url,api_key,model,user_prompt,max_tokens
):
    url=api_url.replace(
        "{model}",quote(model,safe="")
    )

    payload={
        "systemInstruction":{
            "parts":[{"text":SYSTEM_PROMPT}]
        },
        "contents":[
            {
                "role":"user",
                "parts":[{"text":user_prompt}]
            }
        ],
        "generationConfig":{
            "responseMimeType":"application/json",
            "maxOutputTokens":max_tokens
        }
    }

    data=send_request(
        url,
        payload,
        {
            "x-goog-api-key":api_key,
            "Content-Type":"application/json"
        },
        current_app.config.get("AI_TIMEOUT_SECONDS",75)
    )

    return extract_gemini(data)


def generate_ai_report(dataset,kpis,charts):
    api_key=str(
        current_app.config.get("AI_API_KEY") or ""
    ).strip()

    model=str(
        current_app.config.get("AI_MODEL") or ""
    ).strip()

    api_url=str(
        current_app.config.get("AI_API_URL") or ""
    ).strip()

    provider=str(
        current_app.config.get(
            "AI_PROVIDER","openai_compatible"
        )
    ).strip().lower().replace("-","_")

    max_tokens=int(
        current_app.config.get(
            "AI_MAX_OUTPUT_TOKENS",1800
        )
    )

    if not api_key:
        raise AIReportError(
            "Falta configurar AI_API_KEY en el archivo .env.",
            503
        )

    if not model:
        raise AIReportError(
            "Falta configurar AI_MODEL en el archivo .env.",
            503
        )

    if not api_url:
        raise AIReportError(
            "Falta configurar AI_API_URL en el archivo .env.",
            503
        )

    if max_tokens<100 or max_tokens>32000:
        raise AIReportError(
            "AI_MAX_OUTPUT_TOKENS debe estar entre 100 y 32000.",
            500
        )

    safe_kpis=[]

    for kpi in kpis or []:
        safe_kpis.append({
            "title":clean_text(kpi.get("title"),100),
            "field":clean_text(kpi.get("field"),100),
            "operation":kpi.get("aggregation"),
            "value":json_safe(kpi.get("value"))
        })

    input_data={
        "dataset":{
            "name":clean_text(dataset.get("name"),120),
            "rows":json_safe(dataset.get("row_count",0)),
            "columns":json_safe(dataset.get("column_count",0))
        },
        "kpis":safe_kpis,
        "visualizations":prepare_visualizations(charts)
    }

    user_prompt=(
        "Interpreta este dashboard utilizando solamente los resultados "
        "proporcionados. Devuelve exclusivamente JSON válido.\n\n"+
        json.dumps(
            input_data,
            ensure_ascii=False,
            allow_nan=False
        )
    )

    if provider=="anthropic":
        raw_text=call_anthropic(
            api_url,api_key,model,user_prompt,max_tokens
        )

    elif provider in {
        "gemini","google","google_gemini"
    }:
        raw_text=call_gemini(
            api_url,api_key,model,user_prompt,max_tokens
        )

    else:
        # Los demás proveedores utilizan el protocolo
        # OpenAI Chat Completions.
        raw_text=call_openai_compatible(
            api_url,api_key,model,user_prompt,max_tokens
        )

    report=parse_json_text(raw_text)

    if not isinstance(report,dict):
        raise AIReportError(
            "El análisis tiene un formato no válido."
        )

    expected_ids={
        str(chart.get("id"))
        for chart in charts or []
        if chart.get("id") is not None
    }

    analyses={}

    for item in report.get("chart_analyses",[]):
        if not isinstance(item,dict):
            continue

        chart_id=str(item.get("id") or "")

        if chart_id in expected_ids:
            analyses[chart_id]=clean_text(
                item.get("analysis"),1000
            )

    for chart in charts or []:
        chart_id=str(chart.get("id") or "")

        if chart_id and chart_id not in analyses:
            if chart.get("error"):
                analyses[chart_id]=(
                    "No se generó una interpretación porque esta "
                    "visualización presentó un error al procesarse."
                )
            else:
                analyses[chart_id]=(
                    "La IA no devolvió una interpretación específica "
                    "para esta visualización. Revisa los datos mostrados."
                )

    return {
        "kpi_analysis":clean_text(
            report.get("kpi_analysis"),1200
        ),
        "chart_analyses":analyses,
        "summary":clean_text(
            report.get("summary"),2200
        )
    }

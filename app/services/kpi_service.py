from pathlib import Path
import pandas as pd
import numpy as np
from app.repositories import dataset_repository as repo
from app.services.dataset_service import read_dataframe, normalize_dataframe


class KPIError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def run_kpi_analysis(dataset_id, kpis):
    dataset = repo.get_dataset(dataset_id)

    if not dataset:
        raise KPIError("Dataset no encontrado.", 404)

    path = Path(dataset["file_path"])

    if not path.exists():
        raise KPIError(
            "No se encontró el archivo del dataset.",
            404
        )

    try:
        df = normalize_dataframe(read_dataframe(path))
    except Exception as error:
        raise KPIError(
            f"No se pudo leer el dataset: {error}"
        ) from error

    results = []

    for item in kpis or []:
        field = item.get("field")
        aggregation = item.get("aggregation")

        if field not in df.columns:
            raise KPIError(
                f"La columna {field} no existe en el dataset."
            )

        if aggregation not in {"sum", "average", "count"}:
            raise KPIError("Operación KPI no válida.")

        series = df[field]

        if aggregation == "count":
            value = int(series.notna().sum())

        else:
            numbers = pd.to_numeric(
                series,
                errors="coerce"
            )

            numbers = numbers.where(np.isfinite(numbers))

            if not numbers.notna().any():
                raise KPIError(
                    f"La columna {field} no contiene números válidos."
                )

            if aggregation == "sum":
                value = numbers.sum(min_count=1)
            else:
                value = numbers.mean()

            value = float(value)

            if not np.isfinite(value):
                raise KPIError(
                    f"No se pudo calcular un resultado válido para {field}."
                )

        results.append({
            "id": item["id"],
            "title": item["title"],
            "field": field,
            "aggregation": aggregation,
            "value": value
        })

    return results
# DataLends-Repo
DataLends es una aplicación de análisis de datos diseñada para pequeños negocios y emprendimientos. Permite importar archivos, explorar su información, crear dashboards con gráficos e indicadores KPI y generar informes en PDF. También incorpora inteligencia artificial para interpretar los resultados y presentar un resumen comprensible de la información analizada.

La aplicación busca facilitar el análisis de datos a usuarios que no necesariamente cuentan con conocimientos avanzados de estadística o herramientas de inteligencia empresarial.
Funcionalidades principales.

Gestión y procesamiento de datos
- Importación de archivos en formato CSV y Excel (XLSX).
- Detección de columnas y clasificación de datos numéricos, fechas y textos.
- Vista previa de los registros cargados.
- Consulta de la cantidad de registros y columnas.
- Administración de los conjuntos de datos: consultar, renombrar y eliminar.
  
Dashboards y visualizaciones
- Creación de varios dashboards asociados a conjuntos de datos.
- Guardado y administración de dashboards.
- Incorporación de varias visualizaciones en un mismo dashboard.
- Gráficos de barras para comparar categorías.
- Gráficos de líneas para observar variaciones y comportamientos.
- Gráficos circulares para representar proporciones.
- Operaciones de suma, promedio y conteo para analizar los datos.
- Edición y eliminación de visualizaciones.
  
Tablas dinámicas
- Creación de tablas dinámicas a partir de los datos cargados.
- Selección de múltiples campos para las filas, columnas y valores.
- Uso opcional de columnas en la configuración de la tabla.
- Aplicación de operaciones de suma, promedio y conteo a los valores seleccionados.
  
Indicadores KPI
- Creación de tarjetas KPI personalizadas dentro de los dashboards.
- Selección de la columna que se desea analizar.
- Cálculo de suma, promedio y conteo.
- Incorporación de varios indicadores en un mismo dashboard.
- Edición y eliminación de indicadores.
  
Informes PDF

PDF tradicional
-Genera un documento con la información del dashboard, incluyendo sus indicadores KPI, gráficos y tablas dinámicas. Esta opción no requiere conexión con un proveedor de inteligencia artificial.

PDF con inteligencia artificial
-Genera un informe que incorpora interpretaciones automáticas de los indicadores y las visualizaciones, además de un resumen general del dashboard. El documento conserva las imágenes de los gráficos y presenta explicaciones para ayudar a comprender los resultados.

La inteligencia artificial interpreta los resultados estadísticos calculados por la aplicación. Los cálculos se realizan en el backend y no se delegan al modelo de IA.
Integración de inteligencia artificial.
La conexión con el proveedor de IA se configura mediante variables de entorno. 

La integración contempla:
- Proveedores compatibles con el protocolo de Chat Completions de OpenAI.
- API de Anthropic.
- API de Google Gemini.
- Uso de modelos Qwen mediante GroqCloud, utilizando su API compatible con OpenAI.
  
La disponibilidad de cada modelo depende del proveedor, de la clave API, del endpoint y de los modelos habilitados en la cuenta correspondiente.

Tecnologías utilizadas

-Python	Lenguaje principal del backend.
-Flask	Servidor y rutas de la aplicación.
-Pandas	Lectura, procesamiento y análisis de datos.
-SQLite	Almacenamiento de información y configuraciones.
-HTML y CSS	Estructura y estilos de la interfaz.
-JavaScript	Interactividad y comunicación con el backend.
-Chart.js	Generación de gráficos.
-ReportLab	Creación de documentos PDF.
-APIs de IA	Interpretación de resultados y generación de resúmenes.

Requisitos
- Python instalado.
- Navegador web moderno.
- Conexión a Internet para utilizar la generación de informes con IA y los recursos externos que utilice la interfaz.
- Una clave API válida de un proveedor de IA para generar informes inteligentes.

Imagenes de la solución

<img width="246" height="910" alt="image" src="https://github.com/user-attachments/assets/7c63a326-f140-415c-b8ff-c856872b058b" />
<img width="1637" height="505" alt="image" src="https://github.com/user-attachments/assets/20174baa-5f3f-4e9b-9f57-dd09cdab7ced" />
<img width="1508" height="470" alt="image" src="https://github.com/user-attachments/assets/a28a1563-194f-489c-a6a7-332447467e3a" />
<img width="1518" height="761" alt="image" src="https://github.com/user-attachments/assets/ccff8167-cd11-4fa8-83f8-1a4d5a2f70bb" />
<img width="1505" height="855" alt="image" src="https://github.com/user-attachments/assets/8fa95828-4dc1-4cd3-9239-b5a0781e0736" />
<img width="1466" height="321" alt="image" src="https://github.com/user-attachments/assets/63a6109a-c61e-4a5e-bab1-34db71a3a336" />






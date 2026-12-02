# Sistema de revisión ortográfica de piezas gráficas

## Evaluación Parcial 3 | ITY1102

Arquitectura de Sistemas de Inteligencia Artificial · Equipo: [N°] · Integrantes: [apellidos y nombres] · Docente: [nombre] · Diciembre de 2026.

## Resumen ejecutivo

La Dirección de Comunicaciones necesita disminuir el esfuerzo de revisión de afiches y banners antes de publicarlos. La solución recibe una imagen, extrae texto mediante OCR y propone aprobar, corregir o derivar a revisión manual. Se implementaron los componentes de API, dashboard y gateway sobre el modelo entregado, con pruebas automatizadas y herramientas para evaluar el rendimiento.

## Alcance y criterios

Se sigue el enunciado específico del 25 de noviembre de 2026: despliegue local en Docker, siete hitos y comparación económica de SageMaker. AWS se considera solo para comparar costos. No se implementa mensajería ni despliegue cloud: la guía específica utiliza Docker local y HTTP síncrono. Se utiliza el modelo real preentrenado, sin reentrenarlo.

## Estado de evidencia

Código y configuración preparados. API: 19 pruebas locales y 22 comprobaciones de contrato aprobadas con modelo simulado. El OCR real, contenedores, dashboard, carga y medición empresarial deben validarse en el computador del equipo. Las métricas del profesor se identifican como originales, no propias.

## Objetivo

Apoyar la decisión editorial con resultados explicables, reducir errores de publicación y medir el tiempo de revisión, manteniendo una persona responsable de la decisión final.

# 1. Modelo, datos y entrenamiento

## Pipeline de IA

Tesseract 5, con red LSTM preentrenada en español, extrae palabras, coordenadas y confianza. El corrector estadístico utiliza frecuencias del vocabulario wordfreq y pyspellchecker; ordena sugerencias según distancia Damerau-Levenshtein, tipo y frecuencia. No se entrenó una CNN propia: se reutiliza el OCR y se ajustan hiperparámetros del corrector.

## Datos y artefactos

160 imágenes sintéticas etiquetadas, 100 de entrenamiento y 60 de test. Incluyen piezas limpias, tildes omitidas, confusiones de letras y distintos niveles de dificultad. El docente realizó una búsqueda de 240 combinaciones. Se mantienen modelo.json, vocabulario.json.gz, etiquetas.csv y scripts de entrenamiento.

## Hiperparámetros originales

| Parámetro | Valor | Función |
| --- | --- | --- |
| umbral_zipf | 1,5 | Frecuencia mínima de vocabulario |
| razon_tilde | 2 | Relación de frecuencia para sugerir tilde |
| conf_ocr_min | 0 | Umbral de confianza OCR |
| largo_minimo / distancia_max | 3 / 1 | Longitud y distancia de edición |
| psm / idioma | 3 / spa | Segmentación automática, español |

## Contrato de inferencia

GET /ping comprueba disponibilidad. POST /invocations recibe bytes PNG/JPEG y devuelve decisión, texto, faltas, dudosas, coordenadas y motivo. El mismo contrato es compatible con el contenedor de SageMaker.

## Evidencia pendiente

Capturar docker compose ps y ejecutar scripts/modelo_real.py para guardar respuestas reales de /invocations.

# 2. Arquitectura e integración

## Servicios

El diseño separa interfaz, seguridad, API y modelo. Docker Compose configura redes y dependencias; los servicios API y modelo no publican puertos directamente. El dashboard consume REST por red interna. El gateway recibe clientes externos por HTTPS y distribuye solicitudes a las réplicas API.

## Diagrama de secuencia

| Paso | Emisor → receptor | Mensaje |
| --- | --- | --- |
| 1 | Usuario → Dashboard | Sube imagen |
| 2 | Dashboard → API | POST multipart + X-API-Key |
| 3 | API → API | Autenticación, límite, validación |
| 4 | API → Modelo | POST /invocations con bytes |
| 5 | Modelo → API | JSON con decisión y explicación |
| 6 | API → Dashboard | JSON + id + latencia; registra historial |
| 7 | Dashboard → Usuario | Semáforo, cajas, sugerencias |
| Alternativo | Postman → Gateway → API | HTTPS, mismo contrato REST |

## Justificación

REST síncrono es suficiente para una revisión interactiva; la API desacopla los clientes del modelo. No se usa una cola porque no hay procesamiento diferido en los siete hitos. Un bus sería útil si se amplía el sistema a lotes o tareas asíncronas.

## Evidencia pendiente

Registrar servicios operativos, prueba real de interoperabilidad y captura de logs. La prueba de contrato local usó un backend simulado por HTTP, no el OCR real.

# 3. API REST y seguridad

## Contrato empresarial

| Ruta | Autenticación | Respuesta |
| --- | --- | --- |
| GET /salud | No | 200 |
| GET /docs, /openapi.json | No | 200 |
| POST /v1/revisiones | X-API-Key | 200 + JSON |
| GET /v1/revisiones | X-API-Key | 200 historial |
| GET /v1/metricas | X-API-Key | 200 métricas |

## Controles

La clave se genera aleatoriamente y se almacena en .env, excluido de Git. secrets.compare_digest compara la clave. El rate limit usa una ventana deslizante de 60 segundos y un bloqueo para evitar carreras. Se valida MIME, formato real, tamaño máximo de 5 MiB, dimensiones y decodificación. El gateway limita el cuerpo y termina TLS 1.2/1.3. HTTP redirige sin exponer datos.

## Errores

401 clave inválida; 415 tipo no soportado; 400 imagen inválida; 422 sin archivo; 413 tamaño excesivo; 429 límite superado; 502 fallo del modelo. El historial retiene 100 resúmenes sin imagen ni texto; las latencias corresponden a las últimas 1000 revisiones exitosas por réplica.

## Límites

Certificado autofirmado: cifra el tráfico pero no ofrece confianza pública sin instalación de la CA. En producción usar certificado de CA, autenticación individual y controles compartidos. La red interna es HTTP; no equivale a TLS de extremo a extremo.

## Evidencia

22/22 comprobaciones del verificador original sobre API HTTP con backend simulado. Pendientes: Swagger, HTTPS real y verificador Docker.

# 4. Dashboard e interpretabilidad

## Flujo editorial

Streamlit permite seleccionar PNG/JPEG y solicitar la revisión mediante la API. Se muestran el texto detectado, motivo, decisión, número de palabras revisadas, faltas, dudosas y latencia. La imagen se anota con rectángulos usando caja.x, caja.y, ancho y alto; se aplica la misma orientación EXIF que el OCR.

## Decisiones

| Resultado | Interpretación | Acción |
| --- | --- | --- |
| APROBAR | Sin faltas ni dudas detectadas | Verificación editorial final |
| CORREGIR | Una o más faltas identificadas | Corregir y volver a revisar |
| REVISION_MANUAL | No hay texto revisable o hay dudas | Revisión humana |

## Seguimiento

La pestaña de historial y métricas consulta las rutas de la API; muestra conteos, latencias y distribución de decisiones. Con múltiples réplicas sus datos no son globales. El dashboard no llama directamente al modelo.

## Casos de demostración

img_006.png: etiqueta limpia. img_013.png: contiene mñaana y Atenkión. img_143.png: Atencion sin tilde. Imagen en blanco o muy borrosa: espera revisión manual. Son resultados esperados por etiquetas, no comprobaciones reales.

## Evidencia pendiente

Insertar capturas del dashboard con imagen limpia, con faltas y revisión manual. Mostrar recuadros, sugerencias y motivo. La guía docs/guia_evidencias.md indica cómo obtenerlas.

# 5. Escalabilidad y rendimiento

## Diseño del experimento

Locust envía imágenes variadas al gateway HTTPS, con 6 usuarios, tasa de inicio de 2 usuarios/s y duración de 60 segundos por escenario. Se compara una, dos y tres réplicas de modelo y API, manteniendo iguales las condiciones. Se eleva temporalmente el rate limit para evitar que el 429 distorsione la medición de capacidad. El script restaura la configuración normal.

## Resultados por completar

| Réplicas API/modelo | p50 ms | p95 ms | p99 ms | req/s | Error % |
| --- | --- | --- | --- | --- | --- |
| 1 / 1 | Pend. | Pend. | Pend. | Pend. | Pend. |
| 2 / 2 | Pend. | Pend. | Pend. | Pend. | Pend. |
| 3 / 3 | Pend. | Pend. | Pend. | Pend. | Pend. |

## Cómo interpretar

p50: mediana; p95: el 95% de las solicitudes tiene latencia igual o inferior al valor; p99: cola extrema. Throughput es solicitudes por segundo. Error % = fallas / solicitudes × 100. Locust mide el sistema completo; docker stats registra CPU/RAM. Guardar CSV y logs de cada escenario.

## Hipótesis

El OCR utiliza CPU y puede ser el cuello de botella, pero debe comprobarse con los datos. Más réplicas pueden aumentar concurrencia hasta saturar CPU o RAM. El contador y el historial por réplica no son globales; un almacén compartido resolvería esa limitación.

## Criterio de elección

Seleccionar la menor configuración que satisfaga latencia, throughput y tasa de errores del equipo. No se afirma escalabilidad demostrada hasta ejecutar scripts/carga.py.

# 6. Testing y garantía de calidad

## Proceso de testeo en diez pasos

1. Definir alcance. 2. Identificar riesgos. 3. Definir criterios de aceptación. 4. Preparar entorno. 5. Seleccionar datos etiquetados. 6. Diseñar casos positivos y negativos. 7. Ejecutar pruebas unitarias e integración. 8. Medir carga y calidad del modelo. 9. Analizar fallas y aplicar mejoras. 10. Repetir pruebas y registrar evidencias. Secuencia propuesta para organizar los hitos.

## Casos y resultados

| Grupo | Resultado comprobado / pendiente |
| --- | --- |
| Salud, Swagger, PNG, JPEG | 4 pruebas API locales OK |
| Sin clave, clave mala, historial/métricas sin clave | 4 pruebas API locales OK |
| Tipo, imagen inválida, sin archivo, exceso, formato falso | 5 pruebas API locales OK |
| Historial, métricas, límite, caída, respuesta inválida, percentil | 6 pruebas API locales OK |
| Verificador oficial HTTP | 22/22 OK con servidor de modelo simulado |
| Originales del modelo (10) + integración real (12) | Pendientes de ejecución con Docker |

## Regresión y aceptación

No liberar si falla seguridad, contrato o prueba crítica. Confirmar lectura real de limpia, falta, tilde y borrosa. En caso de error guardar log, reproducir, corregir y repetir. Se preservaron las pruebas originales del docente.

## Evidencias

resultados/pytest_api_local.txt y contrato_local_simulado.txt son evidencia local real de pruebas con simulación. scripts/calidad.py ejecuta las pruebas y reevaluación reales.

# 7. Métricas y optimización

## Evaluación original del docente (test de 60 imágenes)

| Nivel | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| Imagen | 98,33% | 97,06% | 100% | 98,51% |
| Palabra | No aplica | 97,96% | 94,12% | 96,00% |

## Interpretación

La matriz de imagen tiene 33 VP, 26 VN, 1 FP, 0 FN. Positivo significa detener la pieza (corregir o revisión manual). A nivel de palabra hubo 48 VP, 1 FP y 3 FN. La dificultad alta tiene accuracy de 90%. Recall evita aprobar piezas con faltas; precision evita correcciones innecesarias. Dataset sintético: resultados optimistas.

## Mejora medida: lectura de archivos grandes

| Variante | Pico asignación Python | Mediana de lectura |
| --- | --- | --- |
| Referencia: leer 7 MiB completos | 7.00 MiB | 0.348 ms |
| API: leer hasta límite + 1 byte | 5.00 MiB | 0.209 ms |

## Alcance de la mejora

Siete repeticiones sobre archivo de 7 MiB. Reducción de memoria de lectura: 28.57%. Ambas variantes rechazan el archivo. Es una comparación aislada frente a una referencia ingenua, no una medición del sistema completo ni un cambio del OCR.

## Experimento OCR pendiente

Comparar confianza 0 vs 60 con las mismas imágenes. Registrar F1 de palabra, falsas aprobaciones, revisiones manuales y dos o tres errores concretos. No adoptar el umbral nuevo sin validar. Un cambio explorado en test requiere validación adicional independiente.

# 8. Costos y mejora del proceso

## Supuestos de costo

Ejemplo mensual, USD, sin capa gratuita ni impuestos: 10.000 solicitudes, 1 segundo de inferencia supuesto, 5 GB procesados en total, 730 horas de disponibilidad. Tarifas referenciales de AWS: ml.c5.xlarge 0,204 USD/h, Serverless 2 GB 0,00004 USD/s, procesamiento 0,016 USD/GB. Validar región, memoria, duración, almacenamiento y cotización en AWS Pricing Calculator.

## Comparación estimada

| Modalidad | Cálculo | Estimación mensual |
| --- | --- | --- |
| Tiempo real | 730 × 0,204 + 5 × 0,016 | USD 149,00 |
| Serverless 2 GB | 10.000 × 1 × 0,00004 + 5 × 0,016 | USD 0,48 |
| Docker local | 0,1 kW × 80 h × 200 CLP/kWh | CLP 1.600 (supuesto) |

## Decisión

Docker local es adecuado para laboratorio y control de costos. Serverless puede ser atractivo para demanda intermitente, si caben modelo y dependencias y se tolera el arranque en frío. Tiempo real facilita disponibilidad continua y latencia estable. Excluye API/dashboard cloud, ECR, S3, red, monitorización, mantenimiento y hardware; no es una cotización cerrada.

## Mejora empresarial por comprobar

Medir 10 piezas con revisión manual y asistida; comparar mediana de segundos y porcentaje de decisiones correctas. Meta propuesta: reducción del 20% de tiempo sin aumentar falsas aprobaciones. Ahorro = (manual - asistida) / manual × 100. Registrar en docs/medicion_empresarial.csv; no hay medición real de proceso todavía.

## Garantía de calidad

Mantener revisión humana, monitorizar errores, evaluar nuevas imágenes reales anonimizadas y repetir pruebas cuando cambie el sistema.

# 9. Conclusiones, referencias y entrega

## Conclusión

La propuesta separa los servicios y ofrece un contrato seguro con resultados interpretables. Las comprobaciones locales validan la lógica de la API, pero la aceptación final requiere pruebas reales del modelo, Docker, TLS, dashboard y carga. Los resultados de calidad originales no garantizan generalización a piezas reales.

## Trazabilidad

IE1: modelo y endpoint; IE2: dashboard; IE4/IE5: Compose, escala y costos; IE7: API y seguridad; IE10: pruebas y métricas. IE3/IE6/IE8/IE9/IE11/IE12/IE13: arquitectura, justificación, demo, mejora y defensa. Completar evidencias de cada indicador y la retroalimentación EP1/EP2 [pendiente de equipo].

## Referencias (APA)

Amazon Web Services. (s. f.). Amazon SageMaker AI pricing. https://aws.amazon.com/sagemaker/ai/pricing/
Amazon Web Services. (s. f.). Deploy models with Amazon SageMaker Serverless Inference. https://docs.aws.amazon.com/sagemaker/latest/dg/serverless-endpoints.html
FastAPI. (s. f.). FastAPI documentation. https://fastapi.tiangolo.com/
Tesseract OCR. (s. f.). Tesseract documentation. https://tesseract-ocr.github.io/
Speer, R. (2022). wordfreq [Software, datos CC BY-SA 4.0]. https://github.com/rspeer/wordfreq
Duoc UC. (2026, 25 de noviembre). Enunciado EP3 para estudiantes: paso a paso [Material de asignatura ITY1102].

## Declaración de IA

Se utilizó ChatGPT para apoyar la implementación, pruebas, documentación y organización. El equipo debe revisar, ejecutar, comprender y adaptar el código, validar evidencias y declarar el uso efectivo.

## Entrega

Completar integrantes, capturas, resultados reales, cotización AWS Calculator y retroalimentación. Renombrar EP3_Equipo[N]_Apellidos.pdf y EP3_Presentacion_Equipo[N].pdf. Publicar repositorio sin .env y entregar por AVA.


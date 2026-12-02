# Revisor ortográfico de piezas gráficas | EP3 ITY1102

Proyecto sobre el modelo y dataset del docente. Sigue el enunciado específico del 25-11-2026: Docker local, API REST, dashboard, TLS, réplicas, pruebas y comparación con SageMaker. No se reemplazó el modelo original. El alcance de esta versión es exclusivamente el enunciado actualizado: AWS solo se analiza en costos; no se requiere cuenta cloud ni se incorpora RabbitMQ/Kafka. El sistema operativo utiliza siempre el modelo real preentrenado del profesor, sin respuestas simuladas ni reentrenamiento.

## Inicio en tres pasos (Windows / PowerShell)

Requisitos: Docker Desktop iniciado (modo Linux), Python 3.11+ para los scripts de control y acceso a internet para descargar imágenes y dependencias.

1. Descomprime, abre PowerShell en la carpeta del proyecto y ejecuta `python preparar.py` (genera `.env` con clave aleatoria).
2. Ejecuta `docker compose up -d --build --wait` y luego `docker compose ps`.
3. Abre **http://localhost:8501** (dashboard) y **https://localhost:8443/docs** (Swagger; acepta el certificado autofirmado solo para este laboratorio).

No se requiere instalar Python ni Tesseract adicionales fuera de Docker para ejecutar los servicios; Python en el host solo se utiliza en scripts de control. Para detener: `docker compose down`. Para ver logs: `docker compose logs -f modelo api gateway dashboard`.

## Verificación por hitos

### 1. Modelo real preentrenado

Ejecuta `python scripts/modelo_real.py` para comprobar `/ping` y enviar imágenes reales al modelo dentro de la red Docker; guarda los JSON de respuesta como evidencia. No entrena ni simula el modelo.

```powershell
docker compose exec modelo python -c "import urllib.request as u; print(u.urlopen('http://localhost:8080/ping').read().decode())"
docker compose run --rm pruebas python -c "import requests; print(requests.post('http://modelo:8080/invocations',data=open('datos/imagenes/img_013.png','rb').read(),headers={'Content-Type':'image/png'},timeout=75).json())"
```

El puerto 8080 del modelo es interno (no expuesto); el 8080 del host corresponde al redireccionamiento del gateway. El contrato original del modelo es `/ping` y `/invocations`.

### 2–3. API y TLS

```powershell
curl.exe -k https://localhost:8443/salud
curl.exe -I http://localhost:8080/salud
python scripts/verificar.py
```

Debe responder 200 y el HTTP sin TLS debe redirigir a HTTPS. El verificador del docente prueba 401, 400, 413, 415, 422, 429 y campos de respuesta. El verificador consume el límite de solicitudes: espera que transcurra la ventana de un minuto o reinicia la API antes de seguir (`docker compose restart api`). Ejecuta el verificador con una sola réplica y sin tráfico concurrente. Para Postman, carga la clave desde `.env` como variable local y usa `X-API-Key`, POST multipart `archivo`.

| Ruta | Uso |
|---|---|
| GET /salud | Salud de la API, no del modelo |
| GET /docs | Swagger; Authorize con la clave |
| GET /openapi.json | Contrato OpenAPI |
| POST /v1/revisiones | PNG/JPEG, campo archivo, máximo 5 MiB |
| GET /v1/revisiones | Últimas 100 revisiones de la réplica |
| GET /v1/metricas | Percentiles, decisiones, éxito y fallas del backend |

Las tres rutas v1 requieren clave. Rate limit por ventana deslizante de 60 s, por réplica. El gateway termina TLS y resuelve nombres Docker periódicamente para repartir tráfico. API y modelo sin puertos publicados; el dashboard llama a la API por red Docker interna. No se guarda imagen ni texto en el historial. `.env` se excluye de Git.

### 4. Dashboard

Sube `datos/imagenes/img_006.png` (etiqueta limpia), `img_013.png` (faltas) y `img_143.png` (tilde omitida). Captura los resultados reales. La etiqueta es la verdad esperada, no garantía de predicción. Prueba una imagen sin texto o muy borrosa para revisión manual. El dashboard muestra resultado, explicación, cajas, sugerencias, latencia, historial y métricas.

### 5. Carga y escalabilidad

```powershell
python scripts/carga.py
```

Automatiza Locust contra el gateway HTTPS (6 usuarios, 2/s de aparición, 60 s por configuración), 1/2/3 réplicas de cada servicio. Guarda CSV, logs, recursos y `resumen_carga.json`. Restaura 1 réplica y límite normal al finalizar. Usa el límite alto temporal para no confundir rate limiting con saturación. Repite bajo condiciones iguales y compara p50/p95/p99, req/s, errores y recursos; no afirmes mejora de escala si los datos no la demuestran. Las métricas internas de cada réplica no están agregadas; Locust mide el servicio completo.

### 6. Pruebas y optimización

```powershell
# Reinicia la API después de ejecutar el verificador, para limpiar la ventana de solicitudes.
docker compose restart api
python scripts/calidad.py
docker compose run --rm pruebas python pruebas/medir_validacion.py
```

Pruebas originales del modelo, 19 pruebas de API con backend simulado y 12 de integración contra el sistema real. `calidad.py` repite la evaluación original con el test de 60 imágenes y compara confianza OCR 0 vs 60 sin modificar el modelo. Si la mejora de seguridad no resulta favorable en las métricas, conserva el umbral original y explica el compromiso. La optimización de lectura acotada ya fue medida de forma aislada; no equivale a optimizar el OCR ni a medir el sistema entero. `resultados/evaluacion.json` y `busqueda_hiperparametros.csv` son originales del profesor.

### 7. Informe y defensa

En `docs/` se incluyen el borrador de informe de 10 páginas, presentación PDF de seis láminas y guía de evidencias. Genera datos reales y reemplaza los campos pendientes antes de AVA. No publiques `.env`. El informe distingue evidencia local con modelo simulado, resultados originales del profesor y mediciones pendientes de Docker. Completa equipo, apellidos, retroalimentación anterior y capturas. AWS se incluye únicamente como comparación económica.

## Limitaciones y producción

La clave es compartida, el historial y rate limit son locales por proceso y se pierden al reiniciar; un sistema multiusuario real debería usar autenticación individual, almacenamiento compartido y TLS de CA. El certificado de laboratorio es autofirmado; la confianza se omite solo en los scripts de prueba contra ese laboratorio. El modelo detecta no-palabras, no errores semánticos como casa/caza. No usar datos personales reales. Para SageMaker se conserva el contrato de inferencia del docente; no se han creado recursos AWS. Confirmar disponibilidad de paquetes/instancias y costos en el entorno real.

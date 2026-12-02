# Revisor ortográfico de afiches y banners - EP3

ITY1102 - Arquitectura de Sistemas de Inteligencia Artificial

Equipo 7: Sebastian Salgado y Eduardo Uribe. Docente: Gonzalo Eduardo Perez Correa.

El sistema revisa afiches antes de su publicación. Utiliza el modelo entregado por el profesor para extraer texto y detectar faltas. La API recibe la imagen y el dashboard muestra el resultado. La decisión final de publicación queda a cargo de una persona.

## Instalación

Requisitos: Docker Desktop en ejecución y Python 3 en el equipo.

1. Generar el archivo `.env` (solo la primera vez): `python preparar.py`.
2. Levantar los servicios: `docker compose up -d --build --wait`.
3. Abrir el dashboard en http://localhost:8501 o Swagger en https://localhost:8443/docs.

El puerto HTTP externo es 8081 y redirige a HTTPS. El puerto 8080 del modelo es interno. El certificado es autofirmado porque se trabaja en local.

```powershell
docker compose ps
curl.exe -k https://localhost:8443/salud
curl.exe -I http://localhost:8081/salud
```

Para detener los contenedores: `docker compose down`.

## Servicios

| Servicio | Función | Puerto |
|---|---|---|
| modelo | OCR y revisión ortográfica | 8080 interno |
| api | FastAPI, validaciones, historial y métricas | 8000 interno |
| gateway | Nginx, HTTPS y balanceo | 8081 / 8443 |
| dashboard | Streamlit, consume la API | 8501 |

## API

| Método | Ruta | Función |
|---|---|---|
| GET | /salud | Estado de la API |
| GET | /docs | Swagger |
| GET | /openapi.json | OpenAPI |
| POST | /v1/revisiones | Analizar imagen |
| GET | /v1/revisiones | Historial |
| GET | /v1/metricas | Métricas |

Las rutas `/v1` requieren `X-API-Key`. El archivo se envía como multipart con el campo `archivo`. Se aceptan PNG y JPEG de hasta 5 MiB. La API limita las solicitudes a 60 por minuto por réplica. La clave se guarda en `.env`, que no debe subirse a GitHub.

## Pruebas

Ejecutar desde la raíz del proyecto con Docker activo y una réplica de API y modelo.

```powershell
python scripts/modelo_real.py
python scripts/verificar.py
python scripts/calidad.py
python scripts/carga.py
```

`verificar.py` y `calidad.py` reinician la API antes de las pruebas para limpiar el contador de solicitudes. El reinicio también elimina el historial en memoria. `carga.py` mide 1, 2 y 3 réplicas con Locust y devuelve el sistema a una réplica con el límite normal. Durante la carga aumenta temporalmente ese límite para medir capacidad.

Para probar el dashboard: `img_006.png` (APROBAR), `img_013.png` (CORREGIR) y una imagen sin texto (REVISION_MANUAL).

### Análisis y optimización

```powershell
docker compose run --rm pruebas python scripts/analizar_errores.py
docker compose run --rm pruebas python pruebas/medir_validacion.py
```

`calidad.py` también repite la evaluación de las 60 imágenes de test y compara los umbrales de confianza del OCR. No se modifica el modelo original.

La prueba de revisión humana está pendiente de terminar. Se puede continuar con `python scripts/medir_revision.py A`, `python scripts/medir_revision.py B` y después `python scripts/medir_revision.py resumen`.

## Resultados

- `resultados/evaluacion.json` y `busqueda_hiperparametros.csv`: archivos originales del profesor.
- `resultados/sesion_A/` y `resultados/sesion_B/`: registros históricos de las pruebas ejecutadas en Docker, sin editar.
- `resultados/capturas/`: evidencias del dashboard, Swagger, Docker y HTTPS.
- `resultados/analisis_errores.*`: errores encontrados en el test.
- `resultados/revision_A.csv`: medición humana parcial.
- `resultados/mejora_validacion.json`: microbenchmark previo de lectura de archivos, no una medición de Docker.
- Los scripts generan nuevas salidas directamente en `resultados/` sin cambiar las sesiones archivadas.

La sesión A registra 41 pruebas aprobadas y 22 comprobaciones del contrato. La sesión B registra 9 fallos de integración por el límite de solicitudes (429). Por eso se separan las ejecuciones con un reinicio de la API. Las pruebas unitarias aíslan el modelo; las pruebas de integración lo consultan realmente.

## Limitaciones

El historial, las métricas y el rate limit se mantienen en memoria de cada réplica. No hay almacenamiento compartido. El corrector puede omitir palabras incorrectas si el OCR las lee como válidas, y no detecta todos los errores de contexto. El despliegue es local; SageMaker se considera solo para la comparación de costos del enunciado actualizado.

El modelo, los datos, el código de entrenamiento y el verificador original fueron entregados por el profesor. Se utilizó IA como apoyo al desarrollo, revisión de código y documentación; las pruebas de Docker y las capturas corresponden a las ejecuciones del equipo.

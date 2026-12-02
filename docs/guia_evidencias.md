# Evidencias que faltan para entregar

No entregar como resultados reales capturas o cifras que aún no existen. Ejecutar en Windows con Docker Desktop activo. Una réplica para las pruebas funcionales.

| Hito | Evidencia real | Archivo o acción |
|---|---|---|
| 1 | Contenedor saludable y JSON de una imagen | `docker compose ps` y `python scripts/modelo_real.py` |
| 2 | Contrato y Swagger | `python scripts/verificar.py`, captura `/docs` |
| 3 | HTTPS y rechazo sin clave | curl / Postman; capturas sin mostrar clave |
| 4 | Afiches limpio, falta, tilde y revisión manual | dashboard; capturas de decisiones y recuadros |
| 5 | 1, 2 y 3 réplicas | `python scripts/carga.py`; `resultados/resumen_carga.json`, CSV y recursos |
| 6 | Pruebas y métricas reales | `python scripts/calidad.py`; `pytest_docker.txt`, `evaluacion_repetida.json`, `comparacion_ocr.json` |
| 7 | Cotización AWS y evidencia de proceso | AWS Pricing Calculator (guardar/exportar estimación); prueba de revisión manual vs asistida |

## Medición empresarial
Seleccionar 10 piezas etiquetadas de test, alternar orden de revisión manual y asistida para reducir aprendizaje, usar el mismo revisor o revisores equivalentes, medir desde apertura hasta decisión final. Registrar segundos, decisión y errores reales (incluyendo falsas aprobaciones). No contar la latencia de API como tiempo total del proceso. Calcular mediana por modalidad, ahorro % = 100*(mediana manual-mediana asistida)/mediana manual; comparar tasa de decisiones correctas y falsas aprobaciones. Registrar también proporción enviada a revisión manual. Si el ahorro es negativo, reportarlo.

## Defensa 15 min
1. Caso y arquitectura (2 min). 2. Plataforma/costos (2 min). 3. Demo con dashboard, API y 401 (5 min). 4. Integración y seguridad (2 min). 5. Carga y pruebas (2 min). 6. Límites y cierre (2 min). Preparar preguntas sobre OCR, rate limit, TLS, p95, falsos negativos, costo y replicas. Completar equipo y retroalimentación EP1/EP2; no inventar comentarios del docente.

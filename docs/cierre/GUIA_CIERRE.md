# Cierre EP3 – Revisor ortográfico

Esta guía complementa el proyecto que ya funciona. No sustituye el informe de diez páginas ni las seis láminas. Se sigue el enunciado del 25-11-2026 y se omite el despliegue AWS. Los costos AWS quedan fuera de este cierre por instrucción del estudiante; el enunciado actualizado aún solicita una comparación económica, si el docente la mantiene.

## 1. Instalación de los archivos complementarios

Copia las carpetas `scripts` y `docs` dentro de la raíz de tu proyecto, fusionándolas con las existentes. No borres los archivos anteriores. No hay cambios en la API, el modelo ni Docker Compose.

## 2. Capturas de evidencia

Con Docker activo y una réplica, abre `http://localhost:8501`. En Revisar imagen sube cada archivo desde `datos/imagenes`, pulsa Analizar imagen y guarda una captura de toda la pantalla útil (decisión, imagen, tabla y latencia):

| Nombre de captura | Acción |
|---|---|
| 01_aprobar.png | img_006.png: APROBAR, sin faltas. |
| 02_corregir.png | img_013.png: CORREGIR; mostrar las cajas y las sugerencias. |
| 03_revision_manual.png (opcional) | PNG en blanco, creado en Paint: REVISION_MANUAL. |
| 04_metricas.png | Actualizar historial y métricas después de las revisiones. |
| 05_swagger.png | Abrir https://localhost:8443/docs y mostrar las rutas. No mostrar la clave. |
| 06_docker.png | Terminal con `docker compose ps`, mostrando cuatro servicios. |
| 07_https.png | Terminal con `curl.exe -k https://localhost:8443/salud` y `curl.exe -I http://localhost:8081/salud`. Esperado: JSON de salud y redirección 308. |

Usa Win+Shift+S. Guarda los PNG en `resultados/capturas/`. Si la API devuelve 429, deja pasar 60 s o reinicia la API (el reinicio elimina historial y métricas). No es necesario repetir todas las pruebas aprobadas.

## 3. Errores del modelo

Desde la raíz del proyecto ejecuta:

```powershell
docker compose run --rm pruebas python scripts/analizar_errores.py
```

Genera `resultados/analisis_errores.json` y `analisis_errores.csv`. Usa las mismas etiquetas y regla de emparejamiento del evaluador original. Compara las palabras reales, texto OCR y marcas. Se espera reproducir 48 VP, 1 FP y 3 FN por palabra si la versión y los datos coinciden. No fuerces esa cifra si la salida difiere. En el informe identifica 2–3 casos: archivo, texto esperado, texto leído, decisión, posible causa respaldada por la salida y mejora propuesta. Una coincidencia cercana de OCR no demuestra por sí misma la causa del error.

## 4. Medición del proceso empresarial

Dos integrantes revisan las mismas diez piezas sintéticas, cada uno una sola vez por pieza. A comienza con cinco manuales y después cinco asistidas; B usa los métodos contrarios. El objetivo es reducir el efecto del recuerdo y del orden, aunque es una muestra pequeña.

```powershell
python scripts/medir_revision.py A
python scripts/medir_revision.py B
python scripts/medir_revision.py resumen
```

Sigue los mensajes. Manual = revisar visualmente sin IA. Asistido = cargar en el dashboard, analizar y comprobar visualmente antes de decidir. En ambos casos hay que emitir una decisión editorial. El cronómetro se inicia antes de abrir o cargar y termina al pulsar ENTER tras decidir. Registra la decisión final después del cronómetro. El programa guarda cada fila; se puede continuar otro día. No consultes las etiquetas ni compartas resultados entre revisores. El resumen calcula medianas, promedio, falsas aprobaciones, derivaciones innecesarias, exactitud binaria y ahorro porcentual. Meta propuesta: 20% de reducción de mediana sin aumentar falsas aprobaciones. Si no se cumple, informarlo como tal. No usar la latencia de API como tiempo de revisión humana.

## 5. Repositorio y entrega

Antes de publicar, comprueba que `.env`, archivos `.key` y `.crt` están ignorados. No publiques claves ni imágenes con datos personales. Si ya hay un repositorio, conserva su configuración.

```powershell
git status
# Si todavía no hay repositorio:
git init
git check-ignore .env
git add .
git diff --cached --name-only
git status
# Revisar los archivos listados ANTES de confirmar.
git commit -m "Completar EP3 revisor ortografico local"
```

Crea un repositorio vacío en GitHub y, si no hay remoto configurado, ejecuta:

```powershell
git branch -M main
git remote add origin URL_DE_TU_REPOSITORIO
git push -u origin main
```

Si Git indica que `origin` existe, revisa `git remote -v` antes de modificarlo. Si `.env` aparece en archivos ya rastreados, no subas el repositorio hasta retirarlo del historial y cambiar la clave.

Completa los integrantes, número de equipo, docente, URL GitHub y retroalimentación real de EP1/EP2. No inventar observaciones. Los nombres finales serán `EP3_Equipo[N]_Apellidos.pdf` y `EP3_Presentacion_Equipo[N].pdf`. Entrega por AVA según fecha indicada. Revisa que el PDF final mantenga 10 páginas y la presentación 6 láminas.

## 6. Defensa en 15 minutos (guion)

| Tiempo | Contenido |
|---|---|
| 0:00–1:30 | Lámina 1: problema, objetivo, tres decisiones, alcance local y modelo entregado. |
| 1:30–3:30 | Lámina 2: cuatro servicios, REST, puertos, autenticación, TLS y límite. |
| 3:30–7:30 | Lámina 3: demo con img_006 e img_013, cajas, sugerencias, historial y Swagger; salud por HTTPS. |
| 7:30–9:30 | Lámina 4: 41/41, 22/22, métricas de imagen y palabra, falso positivo y omisiones. |
| 9:30–11:30 | Lámina 5: 1–3 réplicas, p95 560→300 ms, 9,71→16,17 req/s, 0% fallos. |
| 11:30–13:00 | Lámina 6: justificación de Docker local, mejora empresarial medida cuando esté disponible, limitaciones y cierre. |
| 13:00–15:00 | Margen para preguntas y contingencias; si el docente incluye preguntas en el tiempo total. |

### Preguntas probables

**¿Qué modelo utilizan?** OCR Tesseract 5 con LSTM preentrenada en español, seguido de un corrector estadístico basado en frecuencias, vocabulario y distancia de edición. No entrenamos una red desde cero; desplegamos el artefacto del docente.

**¿Por qué una API intermedia?** Centraliza validaciones, autenticación, rate limiting, métricas y contrato, y separa el dashboard del modelo. Permite sustituir el modelo sin cambiar el cliente si se conserva el contrato.

**¿Qué significan los tres resultados?** APROBAR si no detecta faltas ni dudas; CORREGIR si detecta posibles faltas; REVISION_MANUAL cuando no hay texto revisable o hay dudas sin faltas claras. Son recomendaciones, no garantía editorial.

**¿Qué diferencia hay entre 98,33% de accuracy y 100% de recall?** Se clasificaron bien 59/60 imágenes; se detuvieron las 33 con faltas. Hubo un falso positivo. A nivel de palabra, el recall fue 94,12% y se omitieron tres faltas.

**¿Por qué el F1 por palabra es menor?** Una imagen puede clasificarse como CORREGIR detectando solo una falta aunque tenga varias. El resultado por imagen no garantiza detectar todas las palabras incorrectas.

**¿Por qué no subir el umbral de confianza a 60?** El F1 de palabra cayó de 96% a 93,88% y las omisiones aumentaron de 3 a 5. El experimento usó test, por lo que no basta para adoptar nuevos hiperparámetros.

**¿Qué es p95?** El 95% de las latencias observadas queda en o por debajo de ese percentil, aproximadamente. No es el promedio.

**¿Por qué dos réplicas?** Aumentan throughput ~52,2% respecto de una; la tercera añade ~9,4% respecto de dos. Tres dan la menor latencia, pero dos pueden equilibrar recursos y rendimiento según la demanda.

**¿Por qué salió 429 durante las pruebas?** El verificador agota la ventana de 60 solicitudes/minuto y la suite siguiente comparte contador. Reiniciamos entre suites, manteniendo la seguridad. No es un error de OCR.

**¿Qué pasa si escalamos la API?** Cada réplica conserva sus propios contadores, historial y métricas. No existe un total global ni un límite global. En producción se podría usar almacenamiento compartido; no se añadió para este laboratorio.

**¿Por qué HTTPS autofirmado?** Cifra tráfico, pero el cliente debe confiar explícitamente en el certificado. En producción se emplearía una CA de confianza y verificación TLS. El flujo interno de Docker utiliza HTTP.

**¿Qué optimizaron?** Escala del sistema medida; lectura limitada a 5 MiB + 1 byte, con reducción aislada del pico de asignación Python de 28,57%; no afirmar que toda la API ahorra ese porcentaje.

**¿Cómo saben que mejoró el negocio?** El rendimiento técnico está medido. Para el ahorro de tiempo humano usamos un piloto cruzado de diez piezas y comparamos tiempo y calidad; reportar solo los resultados reales, incluida la posibilidad de que no mejore.

**¿Por qué local y no cloud ni colas?** El enunciado actualizado requiere Docker local y un flujo síncrono. REST satisface el caso. Una cola sería útil para cargas asíncronas por lotes. El despliegue en AWS no forma parte de este cierre.

**¿Dónde está el código?** `app/api.py` (REST y seguridad), `app/modelo.py` (OCR/corrector original), `app/servidor_modelo.py` (inferencias), `dashboard/dashboard.py` (interfaz), `gateway/default.conf.template` (proxy/TLS), `docker-compose.yml` (servicios), `pruebas/` y `entrenamiento/` (validación). Comprueba los nombres en tu proyecto y ensaya explicando cada función relevante.

## 7. Enviar evidencias para cerrar documentos

```powershell
Compress-Archive -Path resultados -DestinationPath resultados_EP3_final.zip -Force
```

Adjunta ese ZIP y los datos de portada, enlace GitHub y retroalimentación real. Si no hubo EP1/EP2 en este caso o no recibieron comentarios, indícalo expresamente. Se deben reemplazar las imágenes reconstruidas por capturas reales en página 5 y lámina 3, completar los casos de error en página 8, actualizar la medición empresarial en página 9 y corregir pendientes de portada/cierre. No afirmar una medición que no se ejecutó.

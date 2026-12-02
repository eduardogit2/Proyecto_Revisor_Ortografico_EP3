import io
import os
import secrets
import time
from collections import Counter, deque
from threading import Lock
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, Security
from fastapi.security import APIKeyHeader
from PIL import Image, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
TIPOS = {'image/png': 'PNG', 'image/jpeg': 'JPEG'}


def percentil(valores, p):
    if not valores:
        return 0.0
    datos = sorted(valores)
    pos = (len(datos) - 1) * p / 100
    i = int(pos)
    return round(datos[i] + (datos[min(i + 1, len(datos) - 1)] - datos[i]) * (pos - i), 2)


def crear_app(clave, limite=60, modelo_url='http://modelo:8080', backend=None):
    if not clave or limite < 1:
        raise ValueError('API_KEY obligatoria y LIMITE_POR_MINUTO positivo')
    app = FastAPI(title='Revisor ortográfico de piezas gráficas', version='1.0.0',
                  description='API de revisión de afiches y banners. Las rutas v1 requieren X-API-Key.')
    encabezado = APIKeyHeader(name='X-API-Key', auto_error=False)
    lock = Lock()
    solicitudes = deque()
    historial = deque(maxlen=100)
    latencias = deque(maxlen=1000)
    decisiones = Counter()
    errores = Counter()
    inicio = time.monotonic()

    def proteger(api_key: str | None = Security(encabezado)):
        if api_key is None or not secrets.compare_digest(api_key.encode(), clave.encode()):
            raise HTTPException(401, 'Clave ausente o incorrecta')
        ahora = time.monotonic()
        with lock:
            while solicitudes and ahora - solicitudes[0] >= 60:
                solicitudes.popleft()
            if len(solicitudes) >= limite:
                raise HTTPException(429, 'Límite de solicitudes por minuto excedido', headers={'Retry-After': '60'})
            solicitudes.append(ahora)

    def consultar(datos, tipo):
        if backend is not None:
            return backend(datos, tipo)
        respuesta = httpx.post(f'{modelo_url.rstrip("/")}/invocations', content=datos,
                               headers={'Content-Type': tipo}, timeout=60)
        respuesta.raise_for_status()
        return respuesta.json()

    @app.get('/salud', tags=['Sistema'])
    def salud():
        return {'estado': 'ok'}

    @app.post('/v1/revisiones', dependencies=[Depends(proteger)], tags=['Revisiones'],
              responses={400: {'description': 'Imagen inválida'}, 401: {'description': 'Clave incorrecta'},
                         413: {'description': 'Archivo demasiado grande'}, 415: {'description': 'Tipo no soportado'},
                         429: {'description': 'Límite excedido'}, 502: {'description': 'Modelo no disponible'}})
    def revisar(archivo: UploadFile = File(...)):
        t0 = time.perf_counter()
        tipo = (archivo.content_type or '').lower()
        if tipo not in TIPOS:
            raise HTTPException(415, 'Solo se acepta PNG o JPEG')
        datos = archivo.file.read(MAX_BYTES + 1)
        if len(datos) > MAX_BYTES:
            raise HTTPException(413, 'La imagen supera 5 MB')
        try:
            with Image.open(io.BytesIO(datos)) as imagen:
                if imagen.format != TIPOS[tipo]:
                    raise HTTPException(415, 'El formato real no coincide con el tipo declarado')
                if imagen.width * imagen.height > 20_000_000:
                    raise HTTPException(413, 'La imagen supera 20 megapíxeles')
                imagen.verify()
            with Image.open(io.BytesIO(datos)) as imagen:
                imagen.load()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError):
            raise HTTPException(400, 'El archivo no es una imagen válida')
        try:
            resultado = consultar(datos, tipo)
            campos = {'decision', 'motivo_decision', 'resumen', 'faltas', 'dudosas', 'texto_detectado'}
            if (not isinstance(resultado, dict)
                    or not campos <= resultado.keys()
                    or resultado['decision'] not in ('APROBAR', 'CORREGIR', 'REVISION_MANUAL')):
                raise ValueError('Respuesta del modelo inválida')
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            with lock:
                errores['modelo'] += 1
            raise HTTPException(502, 'No se pudo obtener respuesta del modelo')
        resultado = {
            **resultado,
            'id': str(uuid4()),
            'latencia_ms': round((time.perf_counter() - t0) * 1000, 2)
        }
        with lock:
            historial.appendleft({'id': resultado['id'], 'decision': resultado['decision'],
                                  'resumen': resultado['resumen'], 'latencia_ms': resultado['latencia_ms']})
            latencias.append(resultado['latencia_ms'])
            decisiones[resultado['decision']] += 1
        return resultado

    @app.get('/v1/revisiones', dependencies=[Depends(proteger)], tags=['Revisiones'])
    def listar():
        with lock:
            return list(historial)

    @app.get('/v1/metricas', dependencies=[Depends(proteger)], tags=['Sistema'])
    def metricas():
        with lock:
            n = sum(decisiones.values())
            fallas = sum(errores.values())
            return {'latencia_ms': {f'p{p}': percentil(latencias, p) for p in (50, 95, 99)},
                    'decisiones': dict(decisiones), 'revisiones_exitosas': n, 'errores_modelo': fallas,
                    'tasa_error_modelo_pct': round(100 * fallas / max(n + fallas, 1),2),
                    'revisiones_por_segundo': round(n / max(time.monotonic() - inicio, 0.001),3),
                    'alcance': 'solo esta réplica; latencia de las últimas 1000 revisiones exitosas'}
    return app


def crear_app_desde_entorno():
    return crear_app(os.environ['API_KEY'], int(os.getenv('LIMITE_POR_MINUTO', '60')),
                     os.getenv('MODELO_URL', 'http://modelo:8080'))

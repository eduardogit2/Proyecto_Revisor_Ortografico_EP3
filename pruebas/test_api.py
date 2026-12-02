"""Pruebas de la API con backend simulado; no sustituyen las pruebas OCR reales."""
import io
import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from app.api import crear_app, MAX_BYTES, percentil

H = {'X-API-Key':'test-local'}


def simulado(datos, tipo):
    return {'decision':'CORREGIR','motivo_decision':'Ejemplo de prueba',
            'resumen':{'palabras_leidas':1,'palabras_revisadas':1,'faltas':1,'dudosas':0},
            'faltas':[{'palabra':'proyetos','sugerencias':['proyectos'],'motivo':'Simulación',
                       'caja':{'x':0,'y':0,'ancho':10,'alto':10}}], 'dudosas':[], 'texto_detectado':'proyetos'}


@pytest.fixture
def cliente():
    return TestClient(crear_app(H['X-API-Key'], backend=simulado))


def imagen(formato='PNG'):
    b = io.BytesIO()
    Image.new('RGB',(100,100),'white').save(b,formato)
    return b.getvalue()


def enviar(c, datos=None, tipo='image/png', headers=H):
    return c.post('/v1/revisiones', headers=headers, files={'archivo':('prueba.png',imagen() if datos is None else datos,tipo)})


def test_salud(cliente):
    assert cliente.get('/salud').status_code == 200

def test_swagger(cliente):
    assert cliente.get('/docs').status_code == 200
    assert 'APIKeyHeader' in cliente.get('/openapi.json').json()['components']['securitySchemes']

def test_sin_clave(cliente):
    assert enviar(cliente,headers={}).status_code == 401

def test_clave_mala(cliente):
    assert enviar(cliente,headers={'X-API-Key':'mala'}).status_code == 401

def test_tipo_invalido(cliente):
    assert enviar(cliente,b'hola','text/plain').status_code == 415

def test_imagen_invalida(cliente):
    assert enviar(cliente,b'no es imagen').status_code == 400

def test_sin_archivo(cliente):
    assert cliente.post('/v1/revisiones',headers=H).status_code == 422

def test_tamano(cliente):
    assert enviar(cliente,b'x'*(MAX_BYTES+1)).status_code == 413

def test_formato_falso(cliente):
    assert enviar(cliente,imagen('JPEG')).status_code == 415

def test_png(cliente):
    r=enviar(cliente)
    assert r.status_code == 200
    j=r.json()
    assert j['id'] and j['latencia_ms'] >= 0 and j['faltas'][0]['caja']['ancho']==10

def test_jpeg(cliente):
    assert enviar(cliente,imagen('JPEG'),'image/jpeg').status_code == 200

def test_historial(cliente):
    j=enviar(cliente).json()
    assert cliente.get('/v1/revisiones',headers=H).json()[0]['id']==j['id']

def test_metricas(cliente):
    enviar(cliente)
    m=cliente.get('/v1/metricas',headers=H).json()
    assert set(m['latencia_ms'])=={'p50','p95','p99'} and m['revisiones_exitosas']==1

def test_limite():
    c=TestClient(crear_app(H['X-API-Key'],limite=2,backend=simulado))
    assert enviar(c).status_code==200
    assert c.get('/v1/revisiones',headers=H).status_code==200
    assert c.get('/v1/metricas',headers=H).status_code==429

def test_modelo_no_disponible():
    def caido(*args):
        raise httpx.ConnectError('sin conexión')
    c=TestClient(crear_app(H['X-API-Key'],backend=caido))
    assert enviar(c).status_code==502
    assert c.get('/v1/metricas',headers=H).json()['errores_modelo']==1

def test_respuesta_invalida():
    c=TestClient(crear_app(H['X-API-Key'],backend=lambda *a: {}))
    assert enviar(c).status_code==502

def test_percentil():
    assert percentil([10,20,30],50)==20 and percentil([10,20,30],95)==29

def test_historial_protegido(cliente):
    assert cliente.get('/v1/revisiones').status_code==401

def test_metricas_protegidas(cliente):
    assert cliente.get('/v1/metricas').status_code==401

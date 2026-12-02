"""Pruebas contra el sistema REAL. Activar con URL_INTEGRACION y API_KEY."""
import os
import io
import requests
import pytest
from PIL import Image, ImageFilter
from pathlib import Path

URL=os.getenv('URL_INTEGRACION')
pytestmark=pytest.mark.skipif(not URL, reason='Requiere sistema real con Docker y URL_INTEGRACION')


def revisar(datos):
    r=requests.post(URL+'/v1/revisiones', headers={'X-API-Key':os.environ['API_KEY']},
                    files={'archivo':('prueba.png',datos,'image/png')}, verify=False,timeout=75)
    assert r.status_code==200, r.text
    return r.json()


def test_limpia_real(img_limpia):
    assert revisar(img_limpia.read_bytes())['decision']=='APROBAR'

def test_falta_real(img_con_falta):
    r=revisar(img_con_falta[0].read_bytes())
    assert r['decision']=='CORREGIR' and r['faltas']

def test_sin_texto_real():
    b=io.BytesIO()
    Image.new('RGB',(800,400),'white').save(b,'PNG')
    assert revisar(b.getvalue())['decision']=='REVISION_MANUAL'

def test_borrosa_real(img_con_falta):
    b=io.BytesIO()
    with Image.open(img_con_falta[0]) as im:
        im.convert('RGB').filter(ImageFilter.GaussianBlur(50)).save(b,'PNG')
    r=revisar(b.getvalue())
    assert r['decision']=='REVISION_MANUAL', r

def test_tilde_real(etiquetas):
    # Se utiliza una imagen real de test cuyo error de tilde está etiquetado.
    fila=next(f for f in etiquetas if f['particion']=='test' and 'tilde' in f['tipos'] and f['dificultad']=='facil')
    p=Path(__file__).resolve().parents[1]/'datos'/'imagenes'/fila['archivo']
    r=revisar(p.read_bytes())
    assert any(x['tipo']=='tilde' for x in r['faltas']), r

# Contrato y seguridad del servicio operativo, no de un sustituto de OCR.
def test_salud_real():
    assert requests.get(URL+'/salud', verify=False, timeout=10).status_code == 200


def test_sin_clave_real(img_limpia):
    r = requests.post(URL+'/v1/revisiones', files={'archivo':('a.png',img_limpia.read_bytes(),'image/png')}, verify=False, timeout=10)
    assert r.status_code == 401


def test_clave_mala_real(img_limpia):
    r = requests.post(URL+'/v1/revisiones', headers={'X-API-Key':os.environ['API_KEY']+'-incorrecta'}, files={'archivo':('a.png',img_limpia.read_bytes(),'image/png')}, verify=False, timeout=10)
    assert r.status_code == 401


def test_archivo_invalido_real():
    r = requests.post(URL+'/v1/revisiones', headers={'X-API-Key':os.environ['API_KEY']}, files={'archivo':('a.png',b'no es imagen','image/png')}, verify=False, timeout=10)
    assert r.status_code == 400


def test_tipo_invalido_real():
    r = requests.post(URL+'/v1/revisiones', headers={'X-API-Key':os.environ['API_KEY']}, files={'archivo':('a.txt',b'hola','text/plain')}, verify=False, timeout=10)
    assert r.status_code == 415


def test_tamano_real():
    r = requests.post(URL+'/v1/revisiones', headers={'X-API-Key':os.environ['API_KEY']}, files={'archivo':('a.png',b'x'*(5*1024*1024+1),'image/png')}, verify=False, timeout=10)
    assert r.status_code == 413


def test_historial_y_metricas_real(img_limpia):
    revision = revisar(img_limpia.read_bytes())
    h = {'X-API-Key':os.environ['API_KEY']}
    historial = requests.get(URL+'/v1/revisiones',headers=h,verify=False,timeout=10)
    assert historial.status_code == 200
    assert any(x['id']==revision['id'] for x in historial.json())
    metricas = requests.get(URL+'/v1/metricas',headers=h,verify=False,timeout=10)
    assert metricas.status_code == 200
    assert set(metricas.json()['latencia_ms']) == {'p50','p95','p99'}

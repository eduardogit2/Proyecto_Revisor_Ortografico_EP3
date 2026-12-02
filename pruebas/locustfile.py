from pathlib import Path
import os
import random
from locust import HttpUser, task, between
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
IMAGENES = [(p.name,p.read_bytes()) for p in sorted((Path(__file__).resolve().parents[1]/'datos'/'imagenes').glob('*.png'))]

class UsuarioComunicaciones(HttpUser):
    wait_time = between(0.1, 0.3)

    def on_start(self):
        self.client.verify = False  # únicamente para el certificado autofirmado del laboratorio
        self.client.headers.update({'X-API-Key':os.environ['API_KEY']})

    @task
    def revisar(self):
        nombre, datos = random.choice(IMAGENES)
        with self.client.post('/v1/revisiones',files={'archivo':(nombre,datos,'image/png')},name='/v1/revisiones',timeout=75,catch_response=True) as r:
            if r.status_code != 200: r.failure(f'HTTP {r.status_code}')
            elif r.json().get('decision') not in ('APROBAR','CORREGIR','REVISION_MANUAL'): r.failure('Decisión inválida')

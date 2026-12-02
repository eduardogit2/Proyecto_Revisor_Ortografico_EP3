import secrets
from pathlib import Path

archivo = Path(__file__).resolve().parent / '.env'

if archivo.exists():
    print('.env ya existe. No se modifico.')
else:
    clave = secrets.token_urlsafe(32)
    archivo.write_text(f'API_KEY={clave}\nLIMITE_POR_MINUTO=60\n', encoding='utf-8')
    print('.env creado.')

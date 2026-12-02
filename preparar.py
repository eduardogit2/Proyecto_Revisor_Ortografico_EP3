from pathlib import Path
import secrets
p = Path(__file__).resolve().parent / '.env'
if p.exists():
    print('.env ya existe; no se sobrescribió.')
else:
    p.write_text(f'API_KEY={secrets.token_urlsafe(32)}\nLIMITE_POR_MINUTO=60\n', encoding='utf-8')
    print('.env creado. Mantén la clave privada.')

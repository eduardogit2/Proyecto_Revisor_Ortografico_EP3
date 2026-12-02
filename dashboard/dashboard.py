"""Interfaz de comunicaciones: usa la API y nunca invoca el modelo."""
import io
import os
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageOps

API = os.getenv('API_URL', 'https://localhost:8443').rstrip('/')
HEADERS = {'X-API-Key': os.environ['API_KEY']}
# Dentro de Compose se usa la red interna; HTTPS externo valida el certificado por defecto.
VERIFY = os.getenv('API_CA', 'true')
VERIFY = True if VERIFY.lower() == 'true' else VERIFY
st.set_page_config(page_title='Revisor de piezas gráficas', page_icon='📝', layout='wide')
st.title('Revisión ortográfica de piezas gráficas')
st.caption('Dirección de Comunicaciones · Apoyo a la publicación de afiches y banners')


def llamada(metodo, ruta, **kwargs):
    r = requests.request(metodo, API + ruta, headers=HEADERS, timeout=75, verify=VERIFY, **kwargs)
    if not r.ok:
        try:
            detalle = r.json().get('detail', r.reason)
        except ValueError:
            detalle = r.reason
        raise ValueError(f'API {r.status_code}: {detalle}')
    return r.json()


def marcar(datos, resultado):
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert('RGB')
    dibujo = ImageDraw.Draw(img)
    for grupo, color in [('faltas','#dc2626'),('dudosas','#eab308')]:
        for palabra in resultado.get(grupo, []):
            c = palabra['caja']
            dibujo.rectangle((c['x'],c['y'],c['x']+c['ancho'],c['y']+c['alto']), outline=color, width=max(3,img.width//300))
    return img

revision, seguimiento = st.tabs(['Revisar imagen', 'Historial y métricas'])
with revision:
    archivo = st.file_uploader('Seleccione PNG o JPEG (máximo 5 MB)', type=['png','jpg','jpeg'])
    if archivo:
        datos = archivo.getvalue()
        if st.button('Analizar imagen', type='primary'):
            st.session_state.pop('revision', None)
            try:
                with st.spinner('Analizando texto...'):
                    resultado = llamada('POST','/v1/revisiones', files={'archivo':(archivo.name,datos,archivo.type)})
                    st.session_state['revision'] = (datos, resultado)
            except (requests.RequestException, ValueError) as e:
                st.error(str(e))
        if st.session_state.get('revision', (None,))[0] == datos:
            _, r = st.session_state['revision']
            mostrar = {'APROBAR':st.success,'CORREGIR':st.error,'REVISION_MANUAL':st.warning}
            mostrar[r['decision']](r['decision'] + ' · ' + r['motivo_decision'])
            a,b,c,d = st.columns(4)
            a.metric('Palabras revisadas',r['resumen']['palabras_revisadas'])
            b.metric('Faltas',r['resumen']['faltas'])
            c.metric('Dudosas',r['resumen']['dudosas'])
            d.metric('Latencia API',f"{r['latencia_ms']} ms")
            izq,der = st.columns(2)
            izq.image(marcar(datos,r), caption='Rojo: falta · Amarillo: dudosa')
            with der:
                st.subheader('Palabras marcadas')
                filas = [{'Estado':estado,'Palabra':p['palabra'],'Sugerencias':', '.join(p.get('sugerencias',[])), 'Motivo':p['motivo']} for grupo,estado in [('faltas','Falta'),('dudosas','Dudosa')] for p in r.get(grupo,[])]
                if filas: st.dataframe(filas, hide_index=True, use_container_width=True)
                else: st.info('No hay palabras marcadas.')
                st.text_area('Texto detectado',r['texto_detectado'],disabled=True)
            st.caption('La decisión es una recomendación. Una persona conserva la responsabilidad editorial.')
        else:
            try: st.image(datos,caption='Vista previa',width=500)
            except Exception: st.warning('No se pudo mostrar la vista previa.')
with seguimiento:
    st.caption('Datos en memoria de una réplica. No representan el total global si se escala.')
    if st.button('Actualizar historial y métricas'):
        try:
            m = llamada('GET','/v1/metricas'); h = llamada('GET','/v1/revisiones')
            a,b,c = st.columns(3)
            for col, p in zip([a,b,c],['p50','p95','p99']): col.metric(p,f"{m['latencia_ms'][p]} ms")
            st.write(f"Revisiones exitosas: {m['revisiones_exitosas']} · Errores de modelo: {m['errores_modelo']}")
            if m['decisiones']: st.bar_chart({'decision': list(m['decisiones']), 'cantidad': list(m['decisiones'].values())}, x='decision', y='cantidad')
            if h: st.dataframe(h,hide_index=True,use_container_width=True)
            else: st.info('Aún no hay revisiones.')
        except (requests.RequestException, ValueError) as e: st.error(str(e))

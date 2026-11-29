"""Materiales profesionales de Predictive Maintenance AI — Fase III.

Genera una presentación editable PPTX y un documento oral DOCX.
Los datos provienen de evidencias versionadas del repositorio; nunca inventa
resultados de despliegue industrial ni valores de calidad del modelo.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from datetime import date

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.oxml.xmlchemy import OxmlElement
from docx import Document
from docx.shared import Inches as DIn, Pt as DPt, RGBColor as DRGB
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement as DocElement
from docx.oxml.ns import qn

BASE = Path(__file__).resolve().parents[2]
EVID = BASE / 'fase3' / 'evidence'
EVID9 = BASE / 'actividad9' / 'evidence'
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)


def load(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def gather():
    version = load(EVID / 'model_version_comparison.json')
    degradation = load(EVID / 'router_degradation.json')
    operations = load(EVID / 'operations_audit.json')
    release = load(EVID / 'release_manifest.json')
    events = load(EVID / 'deployment_events.json')
    finops = load(EVID9 / 'finops_model.json')
    fairness = load(EVID9 / 'fairness_machine_types.json')
    assert version['stable']['sha256'] != version['candidate']['sha256']
    assert operations['model_version_rollback_verified']
    assert degradation['status'] == 'DEGRADED'
    assert events['events'][2]['type'] == 'ROLLBACK_MODEL'
    return dict(version=version, degradation=degradation, operations=operations,
                release=release, events=events, finops=finops, fairness=fairness,
                incidents=None)

# ─────────── PPTX: visual system ───────────
C = {
    'navy': '0B192B', 'navy2': '142A41', 'card': '1B334B', 'ink': '17324C',
    'teal': '0FC5B4', 'teal_dark': '057F7B', 'orange': 'FFB55A', 'white': 'FFFFFF',
    'muted': 'B6C5D5', 'light': 'F4F8FC', 'pale': 'E5EEF5', 'line': '34506B',
    'coral': 'F07572', 'gray': '63778A', 'green': '39C58B', 'red': 'E26F6A',
}

def rgb(name):
    x = C.get(name, name).lstrip('#')
    return RGBColor.from_string(x)


def add_shape(slide, x, y, w, h, color='card', radius=True, line=None, linewidth=1):
    kind=MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh=slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=rgb(color)
    if line:
        sh.line.color.rgb=rgb(line);sh.line.width=Pt(linewidth)
    else:sh.line.fill.background()
    if radius:
        try:sh.adjustments[0]=0.1
        except Exception:pass
    return sh


def text(slide, words, x,y,w,h, size=17, bold=False, color='white',align='left',
         font='Aptos', margin=0.04, valign=None, line_spacing=1.1):
    shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame;tf.clear();tf.word_wrap=True
    tf.margin_left=tf.margin_right=Inches(margin)
    tf.margin_top=tf.margin_bottom=Inches(margin)
    if valign:tf.vertical_anchor=valign
    for i,line in enumerate(str(words).split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[align]
        p.space_before=Pt(0);p.space_after=Pt(5)
        p.line_spacing=line_spacing
        run=p.add_run();run.text=line
        run.font.name=font;run.font.size=Pt(size);run.font.bold=bold
        run.font.color.rgb=rgb(color)
    return shape


def line(slide, x1,y1,x2,y2,color='line',thick=1.4):
    sh=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    sh.line.color.rgb=rgb(color);sh.line.width=Pt(thick)
    return sh


def arrow(slide,x1,y1,x2,y2,color='teal'):
    line(slide,x1,y1,x2,y2,color,2)
    text(slide,'›',x2-0.09,y2-0.22,0.25,0.42,22,True,color,align='center')


def card(slide,x,y,w,h,title,desc='',tag=None,accent='teal',title_size=18,desc_size=13):
    add_shape(slide,x,y,w,h,'card')
    add_shape(slide,x+0.22,y+0.28,0.07,0.56,accent,False)
    text(slide,title,x+0.42,y+0.22,w-0.65,0.65,title_size,True,'white')
    if desc:text(slide,desc,x+0.3,y+0.93,w-0.56,h-1.0,desc_size,False,'muted')
    if tag:text(slide,tag,x+0.3,y+h-0.45,w-0.55,0.35,11,True,accent)


def pill(slide,label,x,y,w,color='teal',bg='card'):
    add_shape(slide,x,y,w,0.32,bg)
    text(slide,label,x+0.10,y+0.03,w-0.20,0.23,10.5,True,color)


def header(prs,title,eyebrow,slide_no,source='',light=False):
    slide=prs.slides.add_slide(prs.slide_layouts[6])
    bg='light' if light else 'navy'; ink='ink' if light else 'white'
    slide.background.fill.solid();slide.background.fill.fore_color.rgb=rgb(bg)
    add_shape(slide,0,0,0.09,7.5,'teal',False)
    text(slide,eyebrow.upper(),0.58,0.35,10.4,0.28,10.2,True,'teal_dark' if light else 'teal')
    text(slide,title,0.55,0.82,12.1,0.68,29,True,ink)
    line(slide,0.6,1.53,12.78,1.53,'pale' if light else 'line',1.1)
    if source:text(slide,source,0.59,7.09,11.8,0.24,8.0,False,'gray' if light else 'muted')
    text(slide,f'{slide_no:02d}',12.12,7.07,0.53,0.24,9.5,True,'gray' if light else 'muted',align='right')
    return slide


def metric(slide,x,y,w,h,big,label,desc='',color='teal'):
    add_shape(slide,x,y,w,h,'card')
    text(slide,big,x+0.22,y+0.23,w-0.40,0.66,31,True,color)
    text(slide,label,x+0.23,y+0.96,w-0.45,0.37,14,True,'white')
    if desc:text(slide,desc,x+0.23,y+1.44,w-0.44,h-1.48,11.6,False,'muted')


def bar(slide,label,value,display,x,y,w,maxv=1.0,accent='teal',light=False):
    fg='ink' if light else 'white'
    track='pale' if light else 'card'
    text(slide,label,x,y,2.2,0.32,14,True,fg)
    add_shape(slide,x+2.3,y+0.04,w-3.4,0.28,track,False)
    add_shape(slide,x+2.3,y+0.04,max(0.01,(w-3.4)*value/maxv),0.28,accent,False)
    text(slide,display,x+w-1.03,y-0.005,1.05,0.32,13.8,True,fg,align='right')


def dark_footer(slide,msg):
    text(slide,msg,0.6,6.74,11.9,0.25,10,False,'muted')


def make_slides(d):
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    prs.core_properties.title='Predictive Maintenance AI | Portafolio técnico y estratégico'
    prs.core_properties.subject='Fase III | MLOps, GitOps, operación y viabilidad'
    prs.core_properties.author='Equipo del proyecto Predictive Maintenance AI'
    v=d['version'];s=v['stable'];c=v['candidate'];o=d['operations'];de=d['degradation']
    a9=d['finops'];fair=d['fairness']
    # 01 - cover
    sl=prs.slides.add_slide(prs.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=rgb('navy')
    add_shape(sl,0,0,0.13,7.5,'teal',False)
    add_shape(sl,9.1,0,4.23,7.5,'navy2',False)
    for i,h in enumerate([4.25,3.0,4.85,2.15,4.15,1.42]):
        x=9.53+i*0.58;add_shape(sl,x,5.45-h/2,0.24,h,'teal' if i%2==0 else 'orange',False)
    text(sl,'P R O Y E C T O   F A S E   I I I',0.73,0.75,8.2,0.42,13,True,'teal')
    text(sl,'Predictive\nMaintenance AI',0.70,1.55,8.9,1.7,45,True,'white')
    text(sl,'De una predicción a un sistema controlado y recuperable',0.75,3.60,7.9,0.88,22,False,'muted')
    line(sl,0.76,4.86,7.3,4.86,'teal',3)
    text(sl,'Portafolio técnico y estratégico  ·  Tecmilenio',0.75,5.25,7.8,0.40,14,True,'white')
    text(sl,'Modelo a 72 horas  •  Operación observada  •  CI/CD y MLOps',0.75,5.78,8.0,0.6,13,False,'muted')
    text(sl,'01',12.28,7.02,0.4,0.25,9,True,'muted')
    # 02 problem
    sl=header(prs,'El problema que busco resolver','01 · Contexto del negocio',2,
        'Fuente: README §1 y descripción del proyecto · Caso de manufactura ficticia')
    card(sl,0.65,1.92,3.85,3.42,'Fallas no previstas','Paros de maquinaria que alteran la producción y obligan a reaccionar bajo presión.',accent='coral')
    card(sl,4.74,1.92,3.85,3.42,'Costos e incertidumbre','Correctivos urgentes, tiempo perdido y dificultades para asignar prioridades.',accent='orange')
    card(sl,8.84,1.92,3.85,3.42,'Decisión tardía','Se dispone de datos de sensores, pero no siempre de alertas anticipadas y trazables.',accent='teal')
    add_shape(sl,0.69,5.69,11.94,0.72,'navy2')
    text(sl,'Mi objetivo: convertir señales operativas en decisiones de inspección anticipadas y supervisadas.',1.03,5.87,11.25,0.36,17.2,True,'white',align='center')
    # 03 pilot
    sl=header(prs,'Qué construí y hasta dónde llega','02 · Alcance y objetivo',3,
       'Fuentes: actividad8/simulator.py · actividad8/results/evaluation_v2.json')
    metric(sl,0.66,1.99,2.82,2.24,'72 h','Horizonte de riesgo','Probabilidad de falla futura','teal')
    metric(sl,3.66,1.99,2.82,2.24,'60','Máquinas sintéticas','Datos generados para el ejercicio','orange')
    metric(sl,6.65,1.99,2.82,2.24,'12','Máquinas no vistas','Piloto separado del entrenamiento','teal')
    metric(sl,9.66,1.99,2.83,2.24,'6 h','Intervalo de sensores','Etiquetas construidas a 6–72 h','orange')
    card(sl,0.66,4.51,11.82,1.49,'Regla de operación','El sistema prioriza inspecciones; la decisión de mantenimiento permanece bajo supervisión humana.',title_size=17,desc_size=14)
    # 04 evaluation method
    sl=header(prs,'Cómo evité evaluar con datos del entrenamiento','03 · Metodología de evaluación',4,
       'Fuentes: actividad8/simulator.py · actividad8/train_v2.py · actividad8/docs/METODOLOGIA.md')
    layout=[('Entrenamiento','48 máquinas','Ajuste del Random Forest'),('Validación','48 máquinas','Umbral y configuración'),('Prueba temporal','48 máquinas','Generalización temporal'),('Piloto no visto','12 máquinas','PM-049 a PM-060')]
    for i,(title,tag,detail) in enumerate(layout):
        x=0.63+i*3.22
        card(sl,x,2.04,3.01,2.8,title,detail,tag,accent='teal' if i==3 else 'orange',title_size=17,desc_size=13.0)
        if i<3:arrow(sl,x+3.02,3.35,x+3.17,3.35,'teal')
    add_shape(sl,0.65,5.32,12.01,0.88,'navy2')
    text(sl,'El umbral de 0.50 se seleccionó en validación; el piloto se reservó para evaluar.',0.98,5.56,11.3,0.42,16.2,True,'white',align='center')
    # 05 results
    sl=header(prs,'Resultados de clasificación del piloto','04 · Calidad del modelo',5,
       'Fuente: fase3/evidence/model_version_comparison.json (versión estable, holdout de 12 máquinas)')
    for label,value,show,y in [('Precision',s['pilot']['precision'],'72.38%',2.04),('Recall por ventana',s['pilot']['recall'],'78.28%',2.78),('Recall por evento',s['pilot']['event_recall'],'88.57%',3.52),('ROC-AUC',s['pilot']['roc_auc'],'0.9655',4.26)]:
        bar(sl,label,value,show,0.69,y,7.4,accent='teal' if 'evento' in label else 'orange')
    card(sl,8.40,1.98,4.2,3.55,'Matriz de confusión','TP: 346       FP: 132\nFN: 96        TN: 4,322\nEventos detectados: 31 de 35',accent='teal',title_size=18,desc_size=15)
    text(sl,'Resultado de laboratorio: no equivale a desempeño validado en una planta real.',0.72,5.64,11.76,0.72,15,False,'muted')
    # 06 architecture
    sl=header(prs,'De los sensores a la decisión','05 · Arquitectura del sistema',6,
      'Fuentes: actividad8/service.py · fase3/compose.yaml · fase3/router.py · actividad8/dashboard.py')
    nodes=[('Datos','Sensores\ny snapshots'),('Modelo','Random Forest\n72 horas'),('API','FastAPI\n/predict'),('Registro','SQLite\ny trazas'),('Interfaz','Streamlit\ny alertas')]
    for i,(title,body) in enumerate(nodes):
        x=0.45+i*2.64
        card(sl,x,2.16,2.35,2.47,title,body,accent='teal' if i%2==0 else 'orange',title_size=17,desc_size=13)
        if i<4:arrow(sl,x+2.35,3.15,x+2.56,3.15)
    add_shape(sl,2.02,5.11,9.25,0.89,'navy2')
    text(sl,'MLflow + GitHub Actions aseguran trazabilidad del entrenamiento, publicación y recuperación.',2.23,5.32,8.85,0.49,15,True,'white',align='center')
    # 07 CI/CD
    sl=header(prs,'Del entrenamiento al despliegue controlado','06 · MLOps y GitOps',7,
      'Fuentes: .github/workflows/fase3.yml · fase3/release.py · fase3/gitops.py')
    steps=[('01','Pruebas CI'),('02','Entrenamiento\ny MLflow'),('03','Gates de\ncalidad'),('04','SHA-256\ny release'),('05','Docker\ny smoke'),('06','Promover /\nrevertir')]
    for i,(num,label) in enumerate(steps):
        x=0.52+i*2.15
        add_shape(sl,x,2.33,1.9,2.1,'card')
        text(sl,num,x+0.21,2.54,1.3,0.47,23,True,'teal')
        text(sl,label,x+0.20,3.24,1.55,0.82,15,True,'white')
        if i<5:arrow(sl,x+1.91,3.29,x+2.08,3.29)
    add_shape(sl,0.72,5.02,11.85,0.95,'navy2')
    text(sl,'Controles mínimos: precision ≥0.70 · recall ≥0.75 · ROC-AUC ≥0.95 · recall por evento ≥0.85',0.94,5.30,11.4,0.45,15,True,'white',align='center')
    # 08 versions
    sl=header(prs,'Dos versiones reales: estable y candidata','07 · Versionado del modelo',8,
      'Fuente: fase3/evidence/model_version_comparison.json · misma partición, mismo umbral')
    card(sl,0.75,1.9,5.73,3.87,'Stable · 130 árboles',f"Versión: {s['version']}\nROC-AUC: {s['pilot']['roc_auc']:.5f}\nPrecision: {s['pilot']['precision']*100:.2f}%\nSHA: {s['sha256'][:18]}…",accent='orange',desc_size=16.8)
    card(sl,6.83,1.9,5.73,3.87,'Candidate · 135 árboles',f"Versión: {c['version']}\nROC-AUC: {c['pilot']['roc_auc']:.5f}\nPrecision: {c['pilot']['precision']*100:.2f}%\nSHA: {c['sha256'][:18]}…",accent='teal',desc_size=16.8)
    text(sl,'La candidata es un binario distinto. La pequeña diferencia de ROC-AUC no demuestra una mejora industrial significativa.',0.79,6.09,11.98,0.65,14.8,False,'muted')
    # 09 rollback
    sl=header(prs,'Qué ocurrió cuando la candidata se degradó','08 · Recuperación de versiones',9,
      'Fuentes: fase3/evidence/router_degradation.json · deployment_events.json · operations_audit.json')
    events=[('Stable','RF 130','orange'),('Promoción','RF 135','teal'),('Regresión',f"p95 {de['p95_ms']:.2f} ms",'coral'),('Rollback','RF 130','orange'),('Recuperación','RF 135','teal')]
    for i,(label,detail,col) in enumerate(events):
        x=0.41+i*2.62
        add_shape(sl,x,2.36,2.39,2.25,'card')
        add_shape(sl,x+0.16,2.58,0.075,1.3,col,False)
        text(sl,label,x+0.34,2.68,1.87,0.49,17,True,'white')
        text(sl,detail,x+0.34,3.48,1.87,0.70,15.5,True,col)
        if i<4:arrow(sl,x+2.38,3.34,x+2.60,3.34)
    add_shape(sl,0.75,5.1,11.82,0.98,'navy2')
    text(sl,f"Umbral: 500 ms  ·  {de['samples']} respuestas HTTP exitosas medidas  ·  p95 final del backend: {o['api_latency_p95_ms']:.2f} ms",0.99,5.38,11.35,0.4,15.3,True,'white',align='center')
    # 10 monitoring
    sl=header(prs,'No basta con predecir: también debo observar','09 · Monitoreo e incidentes',10,
      'Fuente: actividad8/evidence/incidents.json · pruebas de latencia y PSI')
    card(sl,0.66,1.95,5.83,3.76,'Latencia · incidente A8','Baseline p95: 35.89 ms\nDegradación controlada: 689.22 ms\nDespués del runbook: 37.22 ms',accent='orange',desc_size=17)
    card(sl,6.82,1.95,5.83,3.76,'Drift · incidente A8','PSI inicial: 0.071\nDesviación inducida: 10.361\nTras aislar el lote: 0.056',accent='teal',desc_size=17)
    text(sl,'Las alteraciones fueron controladas; sirven para probar alertas y runbooks, no resultados de producción.',0.8,6.17,11.75,0.51,14,False,'muted')
    # 11 economics
    sl=header(prs,'Escalabilidad con disciplina de costos','10 · FinOps',11,
      'Fuente: actividad9/evidence/finops_model.json · 10 millones de solicitudes/mes, USD, supuestos')
    cost_map={x['architecture_name']:x['total_usd_month'] for x in a9['estimates'] if x['scenario']=='crecimiento'}
    categories=[('Cloud básica\nsin HA',cost_map['cloud_naive'],'gray'),('HA x86',cost_map['ha_without_rightsizing'],'orange'),('HA ARM\noptimizada',cost_map['proposed_rightsized_arm'],'teal')]
    maxv=250
    for i,(name,val,col) in enumerate(categories):
        x=1.05+i*4.10; h=3.21*val/maxv
        add_shape(sl,x,5.45-h,2.74,h,col,False)
        text(sl,f'US$ {val:,.2f}',x+0.05,5.09-h,2.64,0.39,20,True,'white',align='center')
        text(sl,name,x+0.01,5.56,2.73,0.8,15,True,'white',align='center')
    text(sl,'HA ARM vs. HA x86: reducción modelada de 21.5%; requiere validar costos completos y desempeño ARM.',0.9,6.52,11.82,0.45,13.2,False,'muted',align='center')
    # 12 fairness
    sl=header(prs,'Evaluar también dónde falla más el modelo','11 · Fairness operacional',12,
      'Fuente: actividad9/evidence/fairness_machine_types.json · 4 máquinas independientes por tipo')
    for i,(name,g) in enumerate(fair['groups'].items()):
        x=0.72+i*4.13
        add_shape(sl,x,1.97,3.77,3.51,'card')
        text(sl,f'Tipo {name}',x+0.31,2.27,2.1,0.45,19,True,'white')
        text(sl,f"{g['recall_tpr']*100:.1f}%",x+0.29,3.03,2.9,0.93,35,True,'teal' if i>0 else 'orange')
        text(sl,'Recall por ventana',x+0.29,4.09,2.85,0.43,13.7,True,'white')
        text(sl,f"FPR: {g['fpr']*100:.2f}%  ·  n=4",x+0.29,4.72,3.01,0.44,12.8,False,'muted')
    text(sl,f"Brecha máxima de recall: {fair['gaps']['equal_opportunity_tpr_gap']*100:.2f} puntos porcentuales. Muestra insuficiente para certificar paridad.",0.78,6.0,11.9,0.60,14.2,False,'muted')
    # 13 value
    sl=header(prs,'Cómo traduciría las alertas en valor','12 · Impacto económico potencial',13,
      'Fuente: hipótesis de sensibilidad del README §7, NO ahorros observados')
    nodes=[('Riesgo 72 h','Modelar'),('Revisión humana','Priorizar'),('Intervención','Programar'),('Valor neto','Medir')]
    for i,(title,sub) in enumerate(nodes):
        x=0.68+i*3.2
        card(sl,x,2.02,2.89,2.38,title,sub,accent='teal' if i%2 else 'orange',title_size=16,desc_size=14)
        if i<3:arrow(sl,x+2.90,3.13,x+3.17,3.13)
    add_shape(sl,0.75,4.86,11.85,1.15,'navy2')
    text(sl,'Beneficio neto = horas de paro evitadas × costo/hora – intervenciones – falsas alarmas – operación de IA',0.97,5.07,11.4,0.74,16.0,True,'white',align='center')
    # 14 risks and next steps
    sl=header(prs,'Qué falta para llevarlo a una planta','13 · Riesgos y plan de adopción',14,
       'Fuente: README §§8 y 11 · conclusiones y límites operativos del piloto')
    items=[('Datos reales','Validar sensores, etiquetas y deriva fuera del generador sintético'),
           ('Persistencia','Sustituir SQLite aislado por una base de datos compartida'),
           ('Seguridad','Autenticación, cifrado, secretos, roles y auditoría central'),
           ('SLO y recuperación','Ejercitar failover, rollback y costos en infraestructura real')]
    for i,(title,body) in enumerate(items):
        row=i//2;col=i%2;card(sl,0.74+col*6.30,1.9+row*2.22,5.96,1.94,title,body,accent='orange' if row else 'teal',title_size=17.0,desc_size=13.2)
    # 15 conclusions
    sl=header(prs,'Mi conclusión y la siguiente decisión','14 · Cierre ejecutivo',15,
       'Fuentes: README §§11–12 · evidencia de Fase III aprobada en GitHub Actions')
    card(sl,0.77,1.85,3.8,3.44,'Modelo evaluado','El piloto sintético detecta 31 de 35 eventos; la supervisión humana sigue siendo indispensable.',accent='teal',desc_size=14)
    card(sl,4.76,1.85,3.8,3.44,'Sistema gobernado','El modelo se versiona, mide, publica y revierte entre dos binarios diferentes.',accent='orange',desc_size=14)
    card(sl,8.74,1.85,3.8,3.44,'Decisión siguiente','Antes de producción necesito datos reales, controles empresariales y medir ahorro neto.',accent='teal',desc_size=14)
    add_shape(sl,1.00,5.75,11.40,0.70,'navy2')
    text(sl,'Mi propuesta es avanzar a un piloto industrial supervisado, con criterios medibles de aceptación.',1.24,5.93,10.99,0.40,17,True,'white',align='center')
    # 16 sources
    sl=header(prs,'Evidencias reproducibles','15 · Fuentes técnicas',16,
      'Rama: proyecto-fase-iii · Repositorio PredictiveMaintenance-AI-FaseII')
    refs=[('Código y reporte','README.md'),('CI/CD','/.github/workflows/fase3.yml'),
          ('Evaluación y versiones','/fase3/evidence/model_version_comparison.json'),
          ('Regresión de latencia','/fase3/evidence/router_degradation.json'),
          ('Operación y rollback','/fase3/evidence/operations_audit.json'),
          ('Escalabilidad y costos','/actividad9/evidence/finops_model.json'),
          ('Fairness de máquinas','/actividad9/evidence/fairness_machine_types.json')]
    for i,(title,path) in enumerate(refs):
        y=1.79+i*0.57
        add_shape(sl,0.77,y,11.85,0.48,'card')
        text(sl,title,1.05,y+0.105,3.5,0.29,12.5,True,'white')
        text(sl,path,4.35,y+0.105,7.7,0.29,11.3,False,'teal')
    text(sl,'github.com/isaaccg88/PredictiveMaintenance-AI-FaseII/tree/proyecto-fase-iii',0.91,6.55,11.2,0.4,12,True,'muted',align='center')
    path=OUT/'Presentacion_Proyecto_FaseIII.pptx';prs.save(path)
    return path

# ─────────── DOCX: styles, speech, Q&A ───────────

def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr();sh=DocElement('w:shd');sh.set(qn('w:fill'),fill);tcPr.append(sh)

def page_field(para):
    run=para.add_run();fld=DocElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');run._r.addnext(fld)


def heading(doc,txt,level=1):
    p=doc.add_paragraph(txt,style='Heading '+str(level));p.keep_with_next=True
    return p


def para(doc,txt,style=None):
    p=doc.add_paragraph(txt,style=style or 'Body Text');p.paragraph_format.widow_control=True
    return p


def make_doc(d):
    v=d['version'];o=d['operations'];de=d['degradation'];fin=d['finops'];fair=d['fairness']
    doc=Document();section=doc.sections[0]
    section.page_width=DIn(8.5);section.page_height=DIn(11)
    section.top_margin=DIn(0.71);section.bottom_margin=DIn(0.70)
    section.left_margin=DIn(0.88);section.right_margin=DIn(0.88)
    section.header_distance=DIn(0.35);section.footer_distance=DIn(0.39)
    styles=doc.styles
    norm=styles['Normal'];norm.font.name='Aptos';norm.font.size=DPt(10.5);norm.font.color.rgb=DRGB(34,54,76)
    norm.paragraph_format.space_after=DPt(5);norm.paragraph_format.line_spacing=1.16
    body=styles['Body Text'];body.base_style=norm
    body.paragraph_format.space_after=DPt(7);body.paragraph_format.line_spacing=1.18
    for i,fs,before,after in [(1,15,12,5),(2,12.5,10,3)]:
        st=styles['Heading '+str(i)];st.font.name='Aptos Display';st.font.size=DPt(fs);st.font.bold=True;st.font.color.rgb=DRGB(17,93,102)
        st.paragraph_format.space_before=DPt(before);st.paragraph_format.space_after=DPt(after)
        st.paragraph_format.keep_with_next=True
    if 'Question' not in styles:
        q=styles.add_style('Question',WD_STYLE_TYPE.PARAGRAPH);q.base_style=styles['Normal'];q.font.name='Aptos';q.font.bold=True;q.font.size=DPt(11);q.font.color.rgb=DRGB(17,93,102)
        q.paragraph_format.space_before=DPt(12);q.paragraph_format.space_after=DPt(4);q.paragraph_format.keep_with_next=True
    header_p=section.header.paragraphs[0];header_p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    r=header_p.add_run('PREDICTIVE MAINTENANCE AI  |  FASE III');r.bold=True;r.font.name='Aptos';r.font.size=DPt(8);r.font.color.rgb=DRGB(99,124,146)
    footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    r=footer.add_run('Guion de exposición y preguntas  ·  ');r.font.size=DPt(8);r.font.color.rgb=DRGB(99,124,146)
    page_field(footer)
    title=doc.add_paragraph();title.style='Title'
    title.alignment=WD_ALIGN_PARAGRAPH.LEFT
    run=title.add_run('Predictive Maintenance AI');run.font.name='Aptos Display';run.font.bold=True;run.font.size=DPt(25);run.font.color.rgb=DRGB(13,42,63)
    subt=doc.add_paragraph('Guion de exposición y preguntas técnicas y gerenciales')
    subt.style='Subtitle';subt.paragraph_format.space_after=DPt(11)
    p=doc.add_paragraph('PROYECTO FASE III   |   PRESENTACIÓN ORAL');p.runs[0].bold=True;p.runs[0].font.size=DPt(9);p.runs[0].font.color.rgb=DRGB(7,143,137)
    para(doc,'Este guion sigue el orden de la presentación del portafolio. Las cifras corresponden al piloto sintético y a las ejecuciones verificadas en GitHub Actions; no presento estimaciones como resultados industriales.')
    heading(doc,'1. Exposición del proyecto',1)
    speech=[
    ('Apertura — Lámina 1',
     'Buenos días. Quiero presentar mi proyecto Predictive Maintenance AI, que desarrollé a lo largo de estas fases con un objetivo muy concreto: pasar de tener un modelo que predice fallas a contar con un sistema que también puedo monitorear, evaluar, versionar y recuperar cuando algo no funciona como esperaba. Para mí, esa evolución es lo más importante del trabajo.'),
    ('El problema — Lámina 2',
     'Partí de un problema que se presenta en muchas operaciones de manufactura: cuando una máquina falla sin avisar, la empresa pierde tiempo, reprograma actividades y normalmente termina haciendo mantenimiento reactivo. Mi propuesta es utilizar variables de operación para estimar el riesgo de falla dentro de las siguientes 72 horas. No busco que el modelo decida por un técnico; busco que dé información oportuna para que el personal priorice sus inspecciones.'),
    ('El alcance — Lámina 3',
     'Para poder desarrollar y probar todo el flujo trabajé con un caso de manufactura y datos totalmente sintéticos. Generé información de 60 máquinas, con mediciones cada seis horas, y separé 12 máquinas para evaluar el sistema fuera del grupo utilizado en entrenamiento. Esto me permitió construir las APIs, las alertas, el dashboard y las pruebas con evidencia reproducible. Es importante aclarar que todavía no he validado el modelo en equipos industriales reales.'),
    ('La metodología — Lámina 4',
     'Cuidé especialmente cómo separé los datos. Utilicé entrenamiento y validación temporal para ajustar el modelo y seleccionar el umbral; después evalué con una prueba temporal y con las 12 máquinas reservadas. Además, censuré los periodos en los que no se podía observar completo el horizonte futuro de 72 horas. Mi intención fue reducir el riesgo de fuga de información y evitar que las métricas del piloto se inflaran por una evaluación incorrecta.'),
    ('Resultados — Lámina 5',
     'En ese piloto, el modelo estable obtuvo una precisión de 72.38%, un recall por ventana de 78.28% y un ROC-AUC de 0.9655. Pero la métrica que más me interesa explicar es el recall por evento: de 35 fallas evaluables, detectó al menos una alerta previa en 31, es decir, 88.57%. También hubo falsos positivos y fallas no anticipadas. Por eso no presento estos números como una solución perfecta; son el punto de partida para discutir el costo de actuar demasiado pronto contra el costo de no detectar una falla.'),
    ('Arquitectura — Lámina 6',
     'Diseñé un flujo en el que los datos pasan al modelo de Random Forest, el servicio FastAPI expone la predicción y SQLite conserva los registros y las trazas de cada solicitud. En Streamlit puedo consultar máquinas, predicciones e indicadores. Agregué MLflow para registrar experimentos y GitHub Actions para automatizar las pruebas y los despliegues. Así separé la parte analítica del funcionamiento diario del servicio.'),
    ('MLOps y CI/CD — Lámina 7',
     'En la Fase III quise demostrar que no basta con guardar un archivo del modelo. Mi pipeline ejecuta pruebas, reconstruye el entrenamiento, registra métricas en MLflow y aplica condiciones mínimas antes de permitir una publicación. También verifico la huella SHA-256 para saber que el modelo que corre es el mismo que evalué. Después construyo las imágenes Docker y hago pruebas HTTP y de persistencia. Si una de esas etapas falla, la publicación se detiene.'),
    ('Versiones reales — Lámina 8',
     'Una mejora importante fue trabajar con dos versiones distintas. La estable tiene 130 árboles y la candidata tiene 135; comparten datos de entrenamiento y umbral de clasificación, pero generan binarios con hashes diferentes. La candidata alcanzó un ROC-AUC de aproximadamente 0.96577, muy parecido al de la estable. Yo no interpretaría esa diferencia mínima como una mejora de negocio. Lo relevante es que ya puedo demostrar el control del ciclo de vida de versiones reales.'),
    ('Rollback — Lámina 9',
     'Después de promover la candidata, introduje deliberadamente una demora en ese servicio. Las solicitudes siguieron respondiendo, pero el p95 de latencia llegó a 732.18 milisegundos, por arriba del umbral de 500. El sistema registró la degradación y regresó a la versión estable. Lo verifiqué consultando el hash que entregaba la API y realizando nuevas predicciones que quedaron registradas en SQLite. Una vez eliminada la demora, comprobé que la candidata volvía a funcionar y la promoví nuevamente. Esta prueba demuestra recuperación entre versiones, aunque ocurre en un entorno Docker temporal.'),
    ('Observabilidad — Lámina 10',
     'También trabajé incidentes de monitoreo. En uno provoqué latencia y observé cómo el p95 pasó de unos 36 a 689 milisegundos, para después volver aproximadamente a 37. En otro introduje un cambio importante en la distribución de temperatura: el PSI pasó de 0.071 a 10.361 y luego se recuperó a 0.056 al aislar el lote. Estos resultados prueban que puedo detectar y atender situaciones anormales en el laboratorio. No prueban que el modelo recupere automáticamente su precisión en una planta.'),
    ('Escalabilidad y costos — Lámina 11',
     'En la parte económica no me limité a preguntar si el sistema puede crecer. Modelé cuánto podría costar hacerlo. Para diez millones de solicitudes mensuales, el escenario estimado de alta disponibilidad x86 fue de 217.50 dólares y una alternativa ARM optimizada fue de 170.65 dólares. La diferencia modelada es cercana a 21.5%. Son supuestos de un ejercicio FinOps, no facturas ni una cotización completa de AWS. Antes de invertir necesitaría validar el rendimiento ARM y los gastos que aún no están incluidos.'),
    ('Equidad operacional — Lámina 12',
     'Otra revisión fue comparar el recall entre tipos de máquina. Encontré valores cercanos a 72.5%, 80.1% y 81.9% para los tipos A, B y C. La brecha máxima fue de 9.41 puntos porcentuales. Como solo hay cuatro máquinas de cada tipo, no afirmaría que un grupo está definitivamente peor atendido. Para mí, esto señala dónde tendría que ampliar la muestra antes de desplegar una solución real.'),
    ('Valor de negocio — Lámina 13',
     'Lo que busco finalmente es que una alerta contribuya a evitar horas de paro o una reparación costosa. Yo calcularía el beneficio neto tomando las horas realmente evitadas, el costo de esas horas y restando intervenciones, falsas alarmas y operación del sistema. Todavía no reporto ahorros reales porque no he hecho un piloto industrial. Prefiero presentar una metodología verificable para medirlos, en lugar de prometer un ROI que no puedo respaldar.'),
    ('Riesgos — Lámina 14',
     'Antes de llevar esta solución a una fábrica todavía resolvería cuatro temas: conseguir datos y etiquetas reales, sustituir las bases SQLite independientes por almacenamiento compartido, incorporar controles empresariales de seguridad y comprobar la recuperación y los costos en infraestructura real. También evaluaría si el modelo se mantiene estable ante distintos equipos y condiciones operativas.'),
    ('Cierre — Lámina 15',
     'Para cerrar, mi conclusión es que el valor del proyecto no está solamente en haber obtenido un ROC-AUC alto. Está en haber integrado modelado, operación, monitoreo, calidad, costos y control de versiones. Ya pude demostrar un rollback entre dos modelos diferentes y dejar evidencia de cada paso. Mi siguiente decisión sería ejecutar un piloto industrial limitado, supervisado y con criterios de éxito definidos desde el principio. Con eso sí podría evaluar si la propuesta genera valor económico real. Muchas gracias.'),
    ]
    for h,body in speech:
        heading(doc,h,2);para(doc,body)
    doc.add_page_break()
    heading(doc,'2. Preguntas y respuestas',1)
    para(doc,'A continuación reúno respuestas breves que utilizaría para explicar y defender las decisiones técnicas, operativas y económicas del proyecto.')
    qas=[
      ('¿Por qué elegí un problema de mantenimiento predictivo?',
       'Porque combina un problema operativo que puede cuantificarse con datos que normalmente ya existen en la maquinaria. Me interesaba que el trabajo no terminara en una clasificación abstracta, sino que permitiera discutir acciones de mantenimiento, indicadores de servicio, costos y riesgos de decisión.'),
      ('¿Qué significa exactamente predecir una falla a 72 horas?',
       'Mi modelo estima la probabilidad de que ocurra una falla dentro de las siguientes 72 horas, tomando una medición actual de la máquina. No me dice el minuto exacto de la avería. Lo planteé como una alerta de riesgo para priorizar revisión humana, no como una instrucción automática de detener un equipo.'),
      ('¿Por qué utilicé Random Forest?',
       'Trabajé con datos tabulares y variables de operación, y Random Forest me dio una base sólida para aprender relaciones no lineales sin una infraestructura de entrenamiento compleja. También podía integrarlo de forma práctica con scikit-learn, FastAPI y MLflow. No considero que sea necesariamente el mejor modelo industrial: tendría que compararlo contra reglas y otros algoritmos utilizando datos reales.'),
      ('¿Cómo evité que el modelo aprendiera información del futuro?',
       'Primero definí la etiqueta mirando fallas posteriores, pero mantuve como variables de entrada solo señales disponibles en el momento de predicción. Separé periodos temporales para entrenamiento, validación y prueba, censuré observaciones sin horizonte futuro completo y reservé 12 máquinas fuera del grupo conocido. El umbral se fijó con validación, no buscando el mejor resultado del piloto.'),
      ('¿Por qué mi ROC-AUC es 0.9655 y aun así no afirmo que está listo para una fábrica?',
       'Porque lo obtuve sobre un generador sintético que yo mismo conozco y puedo reproducir. Que el modelo separe bien positivos y negativos en ese entorno no garantiza que se comporte igual con sensores reales, cambios de carga, fallas poco frecuentes o mantenimiento irregular. Me falta validación externa y medir el impacto de sus decisiones.'),
      ('¿En qué se diferencia precision de recall en mi proyecto?',
       'La precisión me dice qué proporción de mis alertas positivas correspondió realmente a ventanas de riesgo. El recall me dice qué proporción de ventanas positivas logré detectar. Si busco mucho recall puedo disparar inspecciones innecesarias; si busco demasiada precisión puedo dejar pasar fallas. Necesito balancear ambos según el costo de cada error.'),
      ('¿Por qué reporto además recall por evento?',
       'Porque una falla puede ocupar varias ventanas consecutivas de seis horas. Para mantenimiento es relevante saber si advertí al menos una vez antes de cada evento, no únicamente cuántas filas clasifiqué bien. En mi piloto detecté 31 de 35 eventos evaluables; esa lectura complementa, pero no reemplaza, las métricas por ventana.'),
      ('¿Cómo interpreto las 132 ventanas falsamente positivas?',
       'Son 132 ventanas de seis horas con una alerta que no correspondía a falla en el horizonte definido. No son necesariamente 132 órdenes de mantenimiento distintas, porque una misma situación puede generar varias ventanas. Antes de operar de verdad agruparía alertas por episodio y estimaría el costo por intervención para evitar saturar al equipo.'),
      ('¿Qué aporta MLflow a la solución?',
       'Me permite identificar cómo entrené un modelo, qué parámetros utilicé, cuáles fueron sus métricas y qué artefactos generé. Mi workflow también audita que las métricas registradas coincidan con la evaluación de esa misma ejecución. Eso reduce el riesgo de publicar un archivo sin saber de dónde salió o si corresponde a los resultados que reporté.'),
      ('¿Qué controles implementé antes del despliegue?',
       'El pipeline ejecuta pruebas de datos, funciones y lógica de operación; entrena y registra el modelo; exige mínimos de precisión, recall, ROC-AUC y recall por evento; y comprueba la integridad SHA-256. Luego realiza pruebas reales de salud, inferencia y persistencia. Si alguno de esos controles falla, no debería promocionar la candidata.'),
      ('¿Cuál es la diferencia entre SHA-256 y una firma digital?',
       'SHA-256 me permite comprobar la integridad de un archivo comparándolo con su huella registrada. No equivale a una firma digital con clave privada ni demuestra por sí solo quién autorizó el artefacto. Para una implantación empresarial incorporaría firma autenticada, permisos estrictos y una cadena de suministro de software controlada.'),
      ('¿Cómo demostré que el rollback recupera un modelo diferente?',
       'En la versión actual la estable tiene 130 árboles y la candidata 135. Cada una genera un SHA-256 distinto. Después de promocionar la candidata provoqué una degradación de latencia: el p95 observado fue de 732.18 milisegundos, por arriba del umbral de 500. Al revertir comprobé por la API que volvía el hash estable, y que se podían ejecutar y registrar nuevas predicciones. Después recuperé y promocioné nuevamente la candidata.'),
      ('¿La degradación de la candidata significa que su algoritmo era peor?',
       'No. Esa demora la introduje deliberadamente en el servicio para probar el mecanismo de respuesta. Las métricas de clasificación entre ambos modelos resultaron muy similares. Mi prueba demuestra un rollback motivado por degradación operativa, no que los cinco árboles adicionales provoquen una pérdida natural de capacidad predictiva.'),
      ('¿El GitOps que implementé ya es un sistema productivo?',
       'No. Demostré el principio de controlar un estado deseado y hacer que un router cambie el modelo que atiende solicitudes. Todo corre dentro de un runner temporal de GitHub Actions. No tengo un controlador de Kubernetes observando permanentemente Git, un despliegue multizona ni bases de datos replicadas. En producción necesitaría esas capacidades y procedimientos de gobierno.'),
      ('¿Qué haría si también falla la versión estable?',
       'No declararía la recuperación como exitosa. Mi mecanismo actual solo cubre la situación probada de una candidata degradada con una versión estable sana. Ante la caída de ambas, necesitaría escalamiento operativo, respaldo, recuperación del servicio y pruebas de persistencia; esos controles siguen siendo trabajo de una etapa industrial posterior.'),
      ('¿Qué es el PSI y para qué lo usé?',
       'Es una medida de cambio en la distribución de una variable. En mis incidentes lo usé para detectar alteraciones anormales en temperatura; el valor pasó de 0.071 a 10.361 en la inyección de drift y volvió cerca de 0.056 al aislar el lote. Esto me alerta sobre cambios en los datos, pero no demuestra automáticamente que haya disminuido la precisión del modelo.'),
      ('¿Cómo comprobaría una degradación real de precisión?',
       'Necesitaría esperar a que maduren las etiquetas de falla y comparar las predicciones con los eventos ocurridos, conservando la separación por periodo y máquina. Evaluaría recall por evento, falsos negativos, precisión, calibración y diferencias por tipo de equipo. Un cambio de PSI sin etiquetas sería motivo de investigación, no evidencia suficiente para volver a entrenar.'),
      ('¿Qué observé al comparar los tipos de máquina?',
       'El recall fue de aproximadamente 72.5% para A, 80.1% para B y 81.9% para C. La brecha máxima fue de 9.41 puntos porcentuales. Como solamente hay cuatro máquinas independientes de cada grupo, no asumiría que esa diferencia se mantendrá en un entorno industrial. Primero ampliaría las muestras y revisaría los errores por causa y por equipo.'),
      ('¿Cómo seleccionaría una arquitectura cloud?',
       'Compararía alternativas que ofrezcan un nivel parecido de disponibilidad, seguridad y desempeño. Mis escenarios FinOps muestran 217.50 dólares al mes para alta disponibilidad x86 y 170.65 para una alternativa ARM dimensionada, con el tráfico supuesto. Pero faltan conceptos de costo y pruebas de rendimiento ARM. No escogería simplemente el precio más bajo si sacrifica continuidad.'),
      ('¿Qué necesitaría para demostrar ROI?',
       'Mediría un periodo de operación sin el sistema y un piloto comparable con el sistema, registrando horas de paro evitadas, reparaciones preventivas, intervenciones innecesarias, refacciones, horas de trabajo y costo completo de la infraestructura. Haría la cuenta neta, no solo el ahorro bruto. Hasta entonces presentaría escenarios de sensibilidad, no una rentabilidad realizada.'),
      ('¿Cuál considero el riesgo más importante del proyecto?',
       'La generalización fuera de los datos sintéticos. Puedo tener una arquitectura impecable y métricas atractivas, pero si el patrón de fallas cambia en una fábrica el modelo puede dejar de ser útil. Por eso mi prioridad sería obtener datos representativos, validar etiquetas, medir errores por tipo de máquina y mantener supervisión humana sobre cada acción.'),
      ('¿Qué aprobaría para una siguiente etapa?',
       'Aprobaría un piloto industrial pequeño y controlado, no un despliegue productivo general. Lo condicionaría a contar con sensores y fallas históricas confiables, medidas de seguridad, persistencia compartida, límites de costo, disponibilidad y precisión, y responsables claros de responder a las alertas. Solo escalaría con evidencia de mejora operativa y económica neta.'),
      ('¿Cuál es mi principal aprendizaje del proyecto?',
       'Que entrenar un buen modelo es solo una parte del problema. Para que la IA sea útil necesito saber qué versión está corriendo, cómo se comporta el servicio, qué hago cuando se degrada, cuánto cuesta sostenerlo y cómo afecta las decisiones humanas. En esta Fase III pude integrar esas piezas y comprobar el rollback entre dos versiones reales; eso es lo que considero el avance más relevante.'),
    ]
    for idx,(question,answer) in enumerate(qas,1):
        p=doc.add_paragraph(style='Question');p.add_run(f'{idx:02d}.  {question}')
        para(doc,answer)
    heading(doc,'3. Mensaje de cierre',1)
    para(doc,'Si me quedara con una sola idea para cerrar la conversación, diría esto: ya comprobé que puedo construir y gobernar el ciclo técnico de un modelo predictivo; el siguiente paso es validar que ese ciclo realmente ayude a una operación industrial y que su beneficio sea mayor que su costo. Esa diferencia entre una prueba técnica y una decisión de inversión es precisamente lo que quiero medir en la siguiente etapa.')
    doc.core_properties.title='Predictive Maintenance AI | Guion de exposición y preguntas'
    doc.core_properties.subject='Presentación oral y defensa técnica y gerencial del proyecto'
    doc.core_properties.author='Proyecto Predictive Maintenance AI'
    out=OUT/'Guion_Entrevista_FaseIII.docx';doc.save(out)
    return out


def main():
    d=gather()
    p=make_slides(d); q=make_doc(d)
    print('BUILT',p,round(p.stat().st_size/1024,1),'KB')
    print('BUILT',q,round(q.stat().st_size/1024,1),'KB')
if __name__=='__main__':main()

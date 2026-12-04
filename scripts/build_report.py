"""Generate the final technical report from real evidence and schema."""
import json
import re
import textwrap
from html import escape
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                               PageBreak, KeepTogether, Image, Preformatted)
from reportlab.graphics.shapes import Drawing, Rect, Line, String, Polygon

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
meta = json.loads((DOCS/"report_metadata.json").read_text(encoding="utf-8"))
evidence = json.loads((DOCS/"evidencias/aws.json").read_text(encoding="utf-8"))
newman = json.loads((DOCS/"evidencias/newman-final.json").read_text(encoding="utf-8"))
schema = json.loads((DOCS/"schema.json").read_text(encoding="utf-8"))
font = "Helvetica"
bold = "Helvetica-Bold"
for normal, heavy in [
    (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
]:
    if normal.exists() and heavy.exists():
        pdfmetrics.registerFont(TTFont("Report", str(normal)))
        pdfmetrics.registerFont(TTFont("ReportBold", str(heavy)))
        font, bold = "Report", "ReportBold"
        break

NAVY = colors.HexColor("#17334d")
TEAL = colors.HexColor("#087f8c")
PALE = colors.HexColor("#edf4f8")
GRAY = colors.HexColor("#526371")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="BodyReport", fontName=font, fontSize=9.3, leading=13.5, spaceAfter=7, textColor=NAVY))
styles.add(ParagraphStyle(name="TitleReport", fontName=bold, fontSize=28, leading=34, textColor=NAVY, spaceAfter=14))
styles.add(ParagraphStyle(name="H1Report", fontName=bold, fontSize=19, leading=24, textColor=NAVY, spaceAfter=14, keepWithNext=True))
styles.add(ParagraphStyle(name="H2Report", fontName=bold, fontSize=12, leading=16, textColor=TEAL, spaceBefore=9, spaceAfter=7, keepWithNext=True))
styles.add(ParagraphStyle(name="CellReport", fontName=font, fontSize=8.0, leading=10.7, textColor=NAVY))
styles.add(ParagraphStyle(name="CellHead", fontName=bold, fontSize=8.1, leading=11, textColor=colors.white))
styles.add(ParagraphStyle(name="CaptionReport", fontName=font, fontSize=8, leading=11, textColor=GRAY, spaceAfter=10))
styles.add(ParagraphStyle(name="CodeReport", fontName="Courier", fontSize=8.5, leading=11.5, backColor=PALE, borderPadding=8, spaceAfter=9))
W = A4[0] - 90
story = []

def p(text, style="BodyReport"):
    story.append(Paragraph(escape(str(text)).replace("\n", "<br/>"), styles[style]))

def h(text):
    p(text, "H2Report")

def section(number, title, page=True):
    if page:
        story.append(PageBreak())
    p(f"{number:02d}  {title}", "H1Report")

def table(headers, rows, widths=None):
    data = [[Paragraph(escape(str(x)), styles["CellHead"]) for x in headers]]
    for row in rows:
        data.append([Paragraph(escape(str(x)).replace("\n","<br/>"), styles["CellReport"]) for x in row])
    widths = widths or [W/len(headers)]*len(headers)
    t=Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
        ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
        ("LINEBELOW",(0,0),(-1,0),0.5,NAVY),
    ]))
    story.extend([t, Spacer(1,9)])

def code(data):
    source=json.dumps(data, ensure_ascii=False, indent=2) if not isinstance(data,str) else data
    wrapped="\n".join("\n".join(textwrap.wrap(line, width=95, replace_whitespace=False,
        drop_whitespace=False, subsequent_indent="  ")) if len(line)>95 else line for line in source.splitlines())
    story.append(Preformatted(wrapped, styles["CodeReport"]))

def img(file, maxheight=340):
    iw, ih=ImageReader(str(file)).getSize()
    scale=min(W/iw,maxheight/ih)
    story.append(Image(str(file),width=iw*scale,height=ih*scale,hAlign="CENTER"))
    story.append(Spacer(1,8))

def link(label,url):
    story.append(Paragraph(f'<link href="{escape(url,quote=True)}" color="#087f8c">{escape(label)}</link>',styles["BodyReport"]))

def header(canvas,doc):
    canvas.saveState()
    if doc.page>1:
        canvas.setFont(bold,8)
        canvas.setFillColor(NAVY)
        canvas.drawString(45,A4[1]-27,"SMARTCONNECT  /  INFORME TÉCNICO FINAL")
        canvas.setStrokeColor(colors.HexColor("#cedbe4"))
        canvas.line(45,A4[1]-34,A4[0]-45,A4[1]-34)
    canvas.setFont(font,8)
    canvas.setFillColor(GRAY)
    canvas.drawString(45,24,"TI3041-P2-C1 · Keoni Vergara y Marcos Ortiz")
    canvas.drawRightString(A4[0]-45,24,f"Página {doc.page}")
    canvas.restoreState()

# 1. Cover
story.append(Spacer(1,54))
p("INACAP  ·  LA SERENA", "H2Report")
p("SmartConnect", "TitleReport")
p("Informe técnico de entrega final", "H1Report")
p("Evaluación Sumativa IV · Aplicación API RESTful · Programación Back End")
story.append(Spacer(1,22))
table(["Identificación","Detalle"],[
    ("Integrantes","Keoni Vergara\nMarcos Ortiz"),("Sección","TI3041-P2-C1"),
    ("Docente","Javier Ahumada"),("Fecha",meta["date"]),
    ("Unidad","III · Criterios 3.1.1, 3.1.2, 3.1.3 y 3.1.4"),
], [125,W-125])
story.append(Spacer(1,20))
table(["Pruebas automatizadas","HTTP remoto","Colección exportada"],[
    ("34 en SQLite y 34 en PostgreSQL","80 solicitudes verificadas en AWS","82 solicitudes / 115 aserciones; cero fallos")
])
p("API desplegada con HTTPS y PostgreSQL. Evidencia obtenida de solicitudes reales; credenciales, tokens y códigos QR se redactaron.")
link(meta["aws"]+"/api/info/",meta["aws"]+"/api/info/")
p("La apertura física, el lector y la cercanía móvil son simulados. La defensa y revisión del compañero deben realizarse por los integrantes.", "CaptionReport")

# 2
section(2,"Contexto, problema y objetivo")
p("Un conjunto residencial necesita distinguir quién puede ingresar, por qué punto, con qué credencial y qué ocurrió en cada intento. Compartir permisos globales o confundir persona, tarjeta y puerta impide auditar decisiones y aislar terrenos.")
p("SmartConnect administra personas, terrenos, viviendas y puntos de acceso. Una persona puede participar en varias viviendas con roles diferentes; un trabajador puede tener permiso de ingreso sin poseer ni ocupar vivienda.")
p("El objetivo es integrar una API RESTful reproducible, con JWT y permisos contextuales, operaciones UID/móvil/QR y registros persistentes verificables desde AWS.")
table(["Usuario o componente","Necesidad"],[
("Administrador del terreno","Gestionar su ámbito, autorizaciones, duración de invitaciones e historial territorial."),
("Propietario administrador","Asignar personas en sus viviendas e invitar solo por accesos que pueda autorizar."),
("Propietario normal / arrendatario","Consultar su ámbito e intentar el ingreso según autorización individual."),
("Trabajador","Ingresar con autorización independiente de una vivienda y consultar sus intentos."),
("Operador","Consultar maestros dentro del terreno asignado, sin autoridad de negocio adicional."),
("Invitado","Usar un código temporal de un ingreso, sin requerir cuenta."),
("Lector simulado","Autenticarse como dispositivo ligado a una puerta e identificar titular por UID.")
],[145,W-145])
h("Límites de la simulación")
p("La API decide permitido/denegado y conserva evidencia. No acciona barreras, no valida GPS/Bluetooth ni exige una app móvil. Un resultado permitido no confirma una apertura física.")

#3
section(3,"Arquitectura y organización")
table(["Capa / app","Responsabilidad"],[
("config","Settings por entorno, router, JWT, información pública, errores JSON, paginación y base de permisos."),
("people","Persona, vínculo opcional con cuenta, validación y semillas reproducibles."),
("housing","Terreno/vivienda/punto, participaciones, trabajadores/operadores, autorizaciones e historial."),
("entrances","RFID, lector, invitación, auditoría, autenticación de dispositivo y servicios transaccionales."),
("web","Interfaz con sesión Django y CSRF; conserva CRUD y añade gestión de credenciales RFID."),
("PostgreSQL / SQLite","Persistencia remota/local; restricciones, relaciones e integridad.")
],[120,W-120])
d=Drawing(W,130)
labels=["Apidog / web","Caddy HTTPS","Django / DRF","PostgreSQL"]
bw=(W-36)/4
for i,label in enumerate(labels):
    x=i*(bw+12)
    d.add(Rect(x,65,bw,45,fillColor=PALE,strokeColor=TEAL,rx=5,ry=5))
    d.add(String(x+bw/2,84,label,textAnchor="middle",fontName=bold,fontSize=9,fillColor=NAVY))
    if i<3:
        d.add(Line(x+bw,87,x+bw+12,87,strokeColor=TEAL))
        d.add(Polygon([x+bw+12,87,x+bw+8,90,x+bw+8,84],fillColor=TEAL,strokeColor=TEAL))
d.add(String(W/2,32,"Ruta → autenticación → serializer → permiso/servicio → transacción → JSON",textAnchor="middle",fontName=font,fontSize=8.6,fillColor=NAVY))
story.append(d)
h("Recorrido de un intento")
p("La URL elige la operación. El lector aporta su clave, el móvil su JWT y el invitado su código. El serializer valida el cuerpo; el servicio decide con datos del servidor. La transacción guarda el evento y, si corresponde, consume el QR. La vista devuelve 201 incluso cuando el intento válido fue denegado.")
p("Los maestros filtran por ámbito antes de buscar, ordenar o paginar. Los detalles comprueban autoridad; una ID conocida no evita el control. Los eventos solo se crean mediante operaciones controladas.")

#4
section(4,"Modelo de base de datos")
p("Los diagramas siguientes dividen el mismo ER para conservar legibilidad. Las entidades repetidas son referencias al mismo modelo. Las cardinalidades muestran mínimos/máximos de las FK; la API añade reglas como exigir un propietario al crear una vivienda.")
for name,title in [("01-territorio","Territorio, cuentas y participaciones"),("02-roles","Roles contextuales y autorizaciones"),("03-credenciales","Credenciales e invitaciones"),("04-historial","Historial y auditoría")]:
    h(title)
    img(DOCS/"diagramas"/(name+".png"),480 if name == "01-territorio" else 260)
    if name == "01-territorio":
        story.append(PageBreak())

p("UID y código QR son únicos. Participación, trabajo, operador y autorización tienen unicidad por sus pares. El punto particular debe pertenecer al terreno de su vivienda. La duración se valida entre 1 y 1440 minutos. Los eventos conservan jurisdicción histórica y protegen sus referencias.")
p("El DDL completo fue extraído de PostgreSQL en AWS sin datos: docs/modelo-fisico-postgresql.sql. Las tablas siguientes proceden de la introspección de los modelos sobre PostgreSQL; las migraciones son la fuente reproducible.")
for model in schema:
    h(model["table"])
    rows=[]
    for field in model["fields"]:
        flags=[]
        if field["pk"]: flags.append("PK")
        elif field["unique"]: flags.append("UNIQUE")
        flags.append("NULL" if field["null"] else "NOT NULL")
        relation=field["references"]
        if relation: flags.append("FK "+relation+" / "+field["on_delete"])
        rows.append((field["column"],field["type"],"; ".join(flags)))
    table(["Columna","Tipo PostgreSQL","Clave / nulabilidad / referencia"],rows,[145,110,W-255])
    if model["constraints"]:
        p("Restricciones adicionales: "+"; ".join(model["constraints"]),"CaptionReport")

#5
section(5,"Endpoints y contrato")
p("Base URL: "+meta["aws"]+". Los IDs de los ejemplos se descubren en la colección. Los cuerpos y respuestas exactos de la ejecución están en docs/evidencias/aws.json; el contrato ampliado está en docs/api-final.md.")
table(["Ruta / métodos","Operación y permiso","Cuerpo / salida"],[
("/api/info/ GET","Público","Objeto autor, asignatura, proyecto, descripcion y version."),
("/api/token/ POST; /refresh/ POST","Público","username/password → access/refresh; refresh → access."),
("/api/personas/ GET,POST; /{id}/ GET,PUT,PATCH,DELETE","Maestro contextual","first_name, last_name, email, phone → persona con id."),
("/api/terrenos/ GET,POST; /{id}/ GET,PUT,PATCH,DELETE","Administrador / lectura contextual","name, administrator, duracion_invitaciones → terreno."),
("/api/viviendas/ GET,POST; /{id}/ GET,PUT,PATCH,DELETE","Administrador / propietario admin / participante","site, kind, owner_ids, description → vivienda con memberships."),
("/api/puntos-acceso/ GET,POST; /{id}/ GET,PUT,PATCH,DELETE","Administrador / lectura contextual","site, dwelling opcional, name, kind, enabled → punto."),
("/api/viviendas/{id}/asignaciones/ GET,POST","Autoridad sobre vivienda","GET candidatos paginados; POST person,role,since → participación."),
("/api/puntos-acceso/{id}/autorizaciones/ PUT","Administrador del terreno","persona,activa → acceso/persona/activa (201 o 200)."),
("/api/credenciales/ y /{id}/ CRUD","Propia lectura; admin gestiona ámbito","uid,person,active → credencial con id."),
("/api/accesos/uid/ POST","Clave de lector","uid,acceso → intento 201."),
("/api/accesos/movil/ POST","JWT","acceso → intento 201."),
("/api/accesos/invitacion/ POST","Público con código","codigo_qr,acceso → decisión 201."),
("/api/invitaciones/ GET,POST; /{id}/ GET","JWT; solicitante/admin","nombre_invitado,acceso → invitación, link_qr/codigo_qr."),
("/api/invitaciones/{id}/qr/ GET","Solicitante/admin","Imagen PNG; código idéntico al emitido."),
("/api/invitaciones/{id}/duracion/ PATCH; /revocar/ POST","Admin ajusta; solicitante/admin revoca","duracion_minutos / cuerpo vacío → invitación."),
("/api/intentos-acceso/ GET; /{id}/ GET","Propios o terrenos administrados","Historial paginado / evento. POST conserva operación móvil web."),
("/api/auditoria-duracion/ GET; /{id}/ GET","Admin del terreno","Actor, fecha, anterior/nuevo, terreno/invitación.")
],[158,150,W-308])
h("Ejemplo de CRUD")
code({"solicitud":{"metodo":"POST","url":"/api/puntos-acceso/","json":{"site":1,"name":"Puerta peatonal","kind":"DOOR"}},
      "respuesta":{"status":201,"json":{"id":101,"site":1,"dwelling":None,"name":"Puerta peatonal","kind":"DOOR","enabled":True}}})
p("GET detalle devuelve el objeto; PATCH cambia campos parciales; PUT requiere los obligatorios; DELETE devuelve 204 o 400 si hay referencias protegidas. IDs ilustrativos.")

#6
section(6,"Autenticación, roles y permisos")
p("JWT identifica la cuenta, no concede autoridad territorial por sí solo. Se obtiene y renueva con SimpleJWT. El header es Authorization: Bearer <access>. Login, renovación, info y canje QR son públicos; la gestión restante está protegida. La sesión web usa CSRF.")
code({"login":{"username":"lia.demo","password":"[REDACTADO]"},"respuesta":{"access":"[REDACTADO]","refresh":"[REDACTADO]"},
      "renovacion":{"refresh":"[REDACTADO]"},"header":"Authorization: Bearer [REDACTADO]"})
table(["Rol / identidad","Permiso efectivo"],[
("Administrador","Gestiona sus terrenos, viviendas/puntos y personas del ámbito; autorizaciones, invitaciones/duración e historial territorial."),
("Propietario administrador","Asigna en sus viviendas. Invita a un punto permitido dentro de su ámbito con autorización individual. No hereda todo el historial del terreno."),
("Propietario / arrendatario / conviviente","Consulta su ámbito y sus intentos; no invita por defecto."),
("Trabajador","Autorización individual independiente de vivienda; propios intentos."),
("Operador","Consulta maestros solo de terrenos asignados; no adquiere permiso de ingreso o gestión por ese rol."),
("is_staff","No omite filtros ni permisos de objetos. Permite alta de terreno bajo su responsabilidad y panel según permisos Django."),
("Lector","ID/secreto validado contra hash; activo y ligado a una puerta. JWT residencial no lo reemplaza."),
("Invitado QR","No requiere cuenta; el código limita puerta, vigencia y un solo uso.")
],[140,W-140])
p("La asignación de personas y owner_ids exige relaciones del ámbito o registro por su administrador. Se rechazan asociaciones ajenas y duplicadas. Los detalles fuera del ámbito responden 403 y los inexistentes 404.")

#7
section(7,"Reglas de acceso e invitaciones")
table(["Medio","Identidad del servidor","Permitir / denegar"],[
("UID","Lector autenticado; titular de UID","Permitir solo si credencial activa, punto habilitado y autorización. Bloqueada/desconocida/sin permiso → denegado."),
("Móvil","request.user.person desde JWT","Punto habilitado y autorización individual. El body no selecciona persona ni resultado."),
("QR","Invitación; invitado y solicitante separados","Puerta/terreno, estado, vencimiento y uso único; punto habilitado. Rechazo no revela datos personales.")
],[65,180,W-245])
h("Emisión y acceso al código")
p("El propietario administrador autorizado solicita nombre_invitado y acceso. El servidor fija solicitante, emisión, duración y vencimiento. Solo solicitante o administrador obtiene codigo_qr o imagen mediante link_qr; conocer ID no basta. La imagen PNG codifica el mismo código. Consultarla no consume.")
code({"POST /api/invitaciones/":{"nombre_invitado":"Camila Soto","acceso":1},
      "201":{"id":1,"nombre_invitado":"Camila Soto","acceso":1,"duracion_minutos":30,
      "emitida_en":"<hora del servidor>","vence_en":"<emisión + 30 min>",
      "codigo_qr":"[REDACTADO]","link_qr":meta["aws"]+"/api/invitaciones/1/qr/"}})
h("Duración y revocación")
p("Predeterminada 30 minutos, configurable solo por admin del terreno en duracion_invitaciones. Límites 1–1440. Cambiar el predeterminado afecta solo nuevas emisiones. El ajuste explícito conserva emisión y código; vence_en = emitida_en + duración. Se audita actor, fecha, valor anterior y nuevo. El ajuste debe mantener un vencimiento futuro.")
p("No se ajusta una invitación utilizada, revocada o vencida. Revocación por solicitante/admin, solo mientras vigente. El servidor consulta siempre el vencimiento actualizado. La puerta incorrecta no consume el ingreso.")
h("Atomicidad y minimización")
p("El servicio abre una transacción, bloquea punto e invitación y comprueba el estado. La actualización exige que siga vigente y no vencida; solo una solicitud cambia a utilizada. El evento y el consumo se guardan juntos. Si falla el evento, se revierte el consumo. Se verificó con dos clientes simultáneos en PostgreSQL remoto.")
p("Un canje permitido devuelve nombre del invitado, punto y estado utilizada. Un rechazo devuelve intento_id, resultado y motivo sin datos personales. El historial incluye medio, hora del servidor, persona identificada o invitado/invitación/solicitante; no incluye tokens, UID ni código QR.")
p("Rate limit público: 30 solicitudes/minuto/IP, caché de BD compartida por workers, respuesta 429 al exceder. Las respuestas protegidas con QR usan Cache-Control: no-store.")

#8
section(8,"Paginación, ordenamiento y filtros")
p("Todas las colecciones usan page y page_size; tamaño predeterminado 10, máximo 100. Respuesta: count, next, previous y results. Primero se limita ámbito, luego filtros, orden y paginación. Información, detalles y operaciones devuelven objetos sin paginar.")
table(["Recurso","Campos de ordering","Predeterminado / filtros"],[
("Personas","id, first_name, last_name","id; search nombres"),
("Terrenos","id, name","id; search nombre"),
("Viviendas","id, description, kind, site","id; search descripción/referencia"),
("Puntos","id, name, kind, site, enabled","id; search nombre"),
("Historial","id, fecha, resultado, medio, acceso","-fecha,-id; persona, acceso, resultado, medio, desde, hasta"),
("Invitaciones","id, issued_at, expires_at, guest_name","-issued_at,-id; estado"),
("RFID","id, uid, active","id; alcance aplicado"),
("Auditoría","id, changed_at","-changed_at,-id; terreno administrado"),
("Candidatos","id, first_name, last_name","last_name,id; excluye asignados y ajenos")
],[90,190,W-280])
p("El prefijo - cambia a descendente y se añade ID como desempate estable. Las fechas son inclusivas en hora de Santiago, formato AAAA-MM-DD. Los filtros de historial se eligieron para localizar un evento por persona, puerta, medio, resultado y período sin ampliar permisos.")
code("GET /api/intentos-acceso/?page=1&ordering=-fecha\nGET /api/intentos-acceso/?page=2&ordering=-fecha\nGET /api/intentos-acceso/?page=1&ordering=fecha\nGET /api/intentos-acceso/?medio=qr&resultado=denegado\nGET /api/terrenos/?ordering=-name&page_size=10")
p("La carga final genera al menos 25 intentos de Luz. Las evidencias remotas muestran dos páginas, cambio de orden y consulta vacía al intentar leer esos eventos desde Lía.")

#9
section(9,"Validaciones y errores")
table(["Validación","Resultado"],[
("Nombres menores de 3 caracteres","400 antes de guardar."),
("UID repetida","400 y restricción UNIQUE."),
("Tipo/rol/estado no permitido","400 por ChoiceField/BooleanField y modelo."),
("Referencia inexistente","400 al validar asociación; 404 para objeto/ruta solicitados."),
("Persona ajena / gestión sin autoridad","403; no se modifica la relación."),
("Asignación duplicada","400; par persona–vivienda único."),
("Duración 0, negativa, >1440 o expiración resultante pasada","400; emisión original preservada."),
("Campo persona/medio/resultado impuesto en intento móvil","400; identidad y decisión del servidor."),
("JWT o clave de lector ausente/inválida","401; no crea intento."),
("Punto existente sin permiso","201 denegado; crea intento."),
("Borrado con referencias protegidas","400; preserva integridad."),
("Ruta desconocida con DEBUG=False","404 JSON mediante handler404.")
],[255,W-255])
for label in ["Cuerpo manipulado","Lector sin autenticación","Asignación sin autoridad","Ruta inexistente JSON"]:
    entry=next(x for x in evidence["evidencias"] if x["prueba"]==label)
    h(label+" · HTTP "+str(entry["status"]))
    code(entry["respuesta"])
p("No se confunden errores de solicitud con intentos válidos denegados. La suite verifica además que la falta de autenticación y el cuerpo manipulado no aumentan el historial.")

#10
section(10,"Pruebas ejecutadas desde AWS")
p("Entorno observado: "+meta["aws"]+" (TLS verificado por clientes HTTP, PostgreSQL, DEBUG=False). Los siguientes fragmentos proceden de docs/evidencias/aws.json. Tokens, contraseñas, UID y códigos se sustituyen por [REDACTADO].")
table(["Ejecución","Resultado"],[
("Django SQLite","34 pruebas aprobadas."),
("Django PostgreSQL en AWS","34 pruebas aprobadas; cierre de conexiones de concurrencia verificado."),
("Verificador HTTP remoto","80 solicitudes aprobadas; incluye persistencia, concurrencia y vencimiento real."),
("Colección Postman ejecutada con Newman","82 solicitudes y 115 aserciones aprobadas; compatible para importar en Apidog.")
],[190,W-190])
required=["UID permitido","UID denegado","Móvil permitido","Móvil denegado","QR permitido","QR denegado"]
for i,label in enumerate(required,1):
    if i>1:
        story.append(PageBreak())
    h(f"Prueba obligatoria {i}/6 · {label}")
    entry=next(x for x in evidence["evidencias"] if x["prueba"]==label)
    persisted=next(x for x in evidence["evidencias"] if x["prueba"]==label+" - registro persistido")
    p(entry["metodo"]+" "+entry["url"])
    code({"solicitud":entry["solicitud"],"HTTP":entry["status"],"respuesta":entry["respuesta"]})
    p("Verificación posterior: "+persisted["url"])
    code(persisted["respuesta"])
    p("El ID retornado coincide con el registro consultado bajo JWT del administrador. La decisión, medio, acceso, hora y sujeto se conservan en PostgreSQL.","CaptionReport")
story.append(PageBreak())
h("Pruebas adicionales y límites")
extra_labels=["UID permitido trabajador","QR puerta incorrecta","Puerta incorrecta no consume QR","Ajuste sin permiso","Duración inválida","Ajuste autorizado a 60","No reactivar QR consumido","QR revocado","Canje simultáneo 1","Canje simultáneo 2","QR vencido por reloj del servidor","No reactivar QR vencido","Aislamiento residente"]
rows=[]
for label in extra_labels:
    entry=next(x for x in evidence["evidencias"] if x["prueba"]==label)
    data=entry["respuesta"]
    result=data.get("resultado",data.get("estado",data.get("count","Validación comprobada"))) if isinstance(data,dict) else "Comprobado"
    rows.append((label,entry["status"],str(result)))
table(["Prueba real","HTTP","Resultado"],rows,[280,45,W-325])
p("El verificador consultó los registros de ambos canjes simultáneos: uno permitido y uno denegado. El vencimiento se produjo por esperar el reloj real (más de un minuto), sin cambiar manualmente el código ni el servidor. La suite adicional comprueba rollback si falla guardar el evento, límite 429 y aislamiento del operador.")
story.append(PageBreak())
h("Capturas remotas")
img(DOCS/"evidencias/aws-info.png",220)
p("Captura del GET público /api/info/ desde el dominio HTTPS desplegado. El JSON completo está en la evidencia legible.","CaptionReport")
img(DOCS/"evidencias/aws-interfaz.png",285)
p("Interfaz real en AWS, sesión de laboratorio bruno.demo; datos ficticios. La demostración principal de UID/QR se realiza con Apidog.","CaptionReport")

#11
section(11,"Despliegue en AWS")
table(["Componente","Configuración observada"],[
("EC2","SmartConnect-Final · i-07721177ba0c6c073 · t3.small · Ubuntu 24.04 · us-east-1"),
("IP / HTTPS","32.197.220.250 · "+meta["aws"]),
("Red","443 público; 80 certificado/redirección; SSH limitado a IP del equipo. 8000 y 5432 privados en Compose."),
("Aplicación","Gunicorn, 2 workers; Django 5.2.19 / DRF 3.18.3; DEBUG=False."),
("Base de datos","PostgreSQL 16; volumen persistente pg_data."),
("TLS","Caddy obtiene/renueva certificado; volúmenes caddy_data y caddy_config."),
("Secretos","Archivo .env privado fuera de Git; hash del lector en BD; archivo del lector en demo_state."),
("Variables","DOMAIN, DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS, DB_PASSWORD, SMARTCONNECT_DEMO_PASSWORD."),
("Proxy/cookies","SECURE_PROXY_SSL_HEADER configurado solo detrás del proxy; redirección HTTPS, cookies seguras y HSTS.")
],[120,W-120])
p("Se creó una instancia exclusiva y se desplegó un archivo del commit de la rama. El arranque aplica migraciones, crea la tabla de caché compartida y recoge archivos estáticos. Se ejecutó seed_final y se verificaron respuestas públicas, JWT, rutas protegidas y operaciones sobre la BD real.")
p("La guía deploy/README.md reproduce la instalación y operaciones. El chequeo de despliegue conserva solo la advertencia W021: HSTS preload no se activa para un dominio temporal del laboratorio. HSTS normal, HTTPS y cookies seguras sí están activos.")
p("AWS Academy debe estar activo. La IP pública automática puede cambiar tras detener/iniciar EC2; se deben actualizar DOMAIN, URL base y referencias si eso ocurre. No se programó apagado automático.")
link("Referencia oficial: TLS automático de Caddy","https://caddyserver.com/docs/automatic-https")
link("Referencia oficial: claves y acceso a EC2","https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html")
link("Referencia oficial: Docker en Ubuntu","https://docs.docker.com/engine/install/ubuntu/")

#12
section(12,"Repositorio, versión y aportes")
link(meta["repo"],meta["repo"])
p("Rama: "+meta["branch"])
p("Commit de código/documentación desplegado antes de incorporar este PDF:")
code(meta["code_commit"])
link("Pull request #11 · revisión del cierre",meta["pr"])
p("El hash final que contiene el PDF se entrega junto al repositorio y puede obtenerse con git rev-parse HEAD. El PDF referencia el commit de código para evitar la autorreferencia circular de un archivo que incluye su propio hash de commit.")
p("El repositorio incluye código, requirements.txt, migraciones, .env.example, semillas, README, ER, DDL PostgreSQL, informe, colección pública sin credenciales y evidencias redactadas. Las credenciales privadas para ejecutar la demo no forman parte del repositorio.")
h("Aportes")
if meta.get("contributions"):
    for name,contribution in meta["contributions"].items():
        p(name+": "+contribution)
else:
    p("Keoni Vergara y Marcos Ortiz son los integrantes declarados. La distribución individual de implementación está pendiente de confirmación de ambos; no se atribuyen tareas personales sin evidencia.")
p("El cierre técnico fue preparado con asistencia de Codex por solicitud del equipo. Los commits de la rama conservan su autor configurado y su diff. El historial previo incluye contribuciones de kj y entradas de preparación/asistencia; no basta para deducir automáticamente aportes individuales de Marcos.")
p(meta["peer_review"])
p("Cada integrante debe revisar y comprender el código que presenta, ejecutar localmente, explicar las reglas y responder la defensa. La asistencia y las pruebas automatizadas no sustituyen esa demostración.")

#13
section(13,"Limitaciones y correcciones")
table(["Aspecto","Estado / tratamiento"],[
("CRUD/JWT/asignación e historial","Conservados y adaptados a permisos contextuales; se actualizaron regresiones al contrato paginado."),
("RFID y QR","Implementados y verificados en AWS; lector/cercanía/apertura siguen simulados."),
("Permisos de personal","Se eliminó el acceso global por is_staff; ámbito aplicado a listados, detalles y modificaciones."),
("Producción","HTTPS, DEBUG=False y secretos externos. Se creó la tabla de caché antes de pruebas remotas."),
("Concurrencia","Un solo canje permitido en PostgreSQL. Se corrigió el cierre de conexiones de los hilos del test para poder eliminar la BD de pruebas."),
("Interfaz","CRUD web y credenciales disponibles; el flujo completo de invitaciones se demuestra por API/Apidog."),
("Herramienta de colección","Validada con Newman; el expositor importa el mismo archivo Postman v2.1 en Apidog."),
("GitHub Actions","Jobs no iniciados: bloqueo de facturación de la cuenta. El workflow está configurado; las pruebas aprobadas documentadas se ejecutaron en local y en AWS."),
("Infraestructura académica","Disponibilidad depende de AWS Academy; IP dinámica y servicio DNS externo requieren comprobación antes de la clase."),
("Aportes y revisión","La distribución individual debe confirmarse; Marcos debe realizar la revisión del PR. No se simulan esas evidencias humanas."),
("Fuera de alcance","Hardware real, app móvil y recuperación de contraseña.")
],[150,W-150])
h("Verificación antes de entregar")
p("Comprobar /api/info/ por HTTPS, ejecutar colección con entorno privado, obtener hash final, revisar el PR con el compañero e importar el PDF y la colección públicos en la entrega académica. El guion docs/defensa.md organiza la explicación y señala los archivos a abrir.")
p("Los resultados presentados en este informe son verificaciones técnicas reales. No se afirma una calificación obtenida ni una defensa o revisión humana ya realizada.")

doc=SimpleDocTemplate(str(DOCS/"informe-final.pdf"),pagesize=A4,rightMargin=45,leftMargin=45,topMargin=48,bottomMargin=43,
                      title="SmartConnect · Informe técnico final",author="Keoni Vergara y Marcos Ortiz")
doc.build(story,onFirstPage=header,onLaterPages=header)
print("PDF generado:",DOCS/"informe-final.pdf")

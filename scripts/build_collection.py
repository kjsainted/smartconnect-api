"""Build a Postman v2.1 collection importable in Apidog, without credentials."""
import json
from pathlib import Path

folders = []
def folder(name):
    group = {"name": name, "item": []}
    folders.append(group)
    return group["item"]

def add(group, name, method, route, body=None, who="admin", status=200, script="", pre="", headers=None):
    request = {"method": method, "url": "{{base_url}}"+route,
        "header": [{"key":"Content-Type", "value":"application/json"}]+(headers or []),
        "auth": {"type":"bearer", "bearer":[{"key":"token", "value":"{{token_"+who+"}}", "type":"string"}]} if who else {"type":"noauth"}}
    if body is not None:
        request["body"] = {"mode":"raw", "raw":json.dumps(body, ensure_ascii=False), "options":{"raw":{"language":"json"}}}
    tests = f'pm.test("HTTP {status}", () => pm.response.to.have.status({status}));'
    if script:
        tests += "\n"+script
    item = {"name":name, "request":request, "event":[{"listen":"test", "script":{"type":"text/javascript", "exec":tests.splitlines()}}]}
    if pre:
        item["event"].append({"listen":"prerequest", "script":{"type":"text/javascript", "exec":pre.splitlines()}})
    group.append(item)
    return item

def save(key, field="id"):
    return 'pm.environment.set('+json.dumps(key)+', pm.response.json()['+json.dumps(field)+']);'

def invitation(group, name, prefix):
    add(group, name, "POST", "/api/invitaciones/", {"nombre_invitado":"Invitado Apidog", "acceso":"{{gate_id}}"}, "lia", 201,
        save(prefix+"_id")+save(prefix+"_code", "codigo_qr"))

def event(group, name, route, body, medium, outcome, who=None, headers=None):
    script = 'const r=pm.response.json(); pm.test("Decisión",()=>pm.expect(r.resultado).to.eql('+json.dumps(outcome)+')); pm.environment.set("event_id",r.id || r.intento_id);'
    if medium == "qr" and outcome == "denegado":
        script += 'pm.test("Sin datos personales",()=>pm.expect(r).not.to.have.property("persona"));'
    add(group,name,"POST",route,body,who,201,script,headers=headers)
    add(group,name+" / persistencia","GET","/api/intentos-acceso/{{event_id}}/",script='pm.test("Registro persistido",()=>{const r=pm.response.json();pm.expect(r.medio).to.eql('+json.dumps(medium)+');pm.expect(r.resultado).to.eql('+json.dumps(outcome)+');});')

g=folder("01 · Información, JWT y escenario")
add(g,"Información pública","GET","/api/info/",who=None,script='pm.test("Integrantes",()=>pm.expect(pm.response.json().autor).to.eql(["Keoni Vergara","Marcos Ortiz"]));')
add(g,"401 sin JWT","GET","/api/personas/",who=None,status=401)
for key,username in [("admin","bruno"),("lia","lia"),("worker","luz"),("denied","teo")]:
    add(g,"Login "+username,"POST","/api/token/",{"username":username+".demo","password":"{{clave_demo}}"},None,script=save("token_"+key,"access")+(save("refresh_admin","refresh") if key=="admin" else ""))
add(g,"Renovar JWT","POST","/api/token/refresh/",{"refresh":"{{refresh_admin}}"},None,script=save("token_admin","access"))
add(g,"Descubrir puertas","GET","/api/puntos-acceso/?page_size=100",script='const p=pm.response.json().results;const gate=p.find(x=>x.name==="Portón norte");pm.environment.set("gate_id",gate.id);pm.environment.set("site_id",gate.site);pm.environment.set("door_id",p.find(x=>x.name==="Puerta A-101").id);')
add(g,"Descubrir personas","GET","/api/personas/?page_size=100",script='const p=pm.response.json().results;pm.environment.set("admin_id",p.find(x=>x.first_name==="Bruno").id);pm.environment.set("worker_id",p.find(x=>x.first_name==="Luz").id);')
add(g,"Viviendas disponibles","GET","/api/viviendas/")
add(g,"Terrenos disponibles","GET","/api/terrenos/")

g=folder("02 · Seis pruebas y trabajador sin vivienda")
for label,uid,result in [("UID permitido","{{uid_activa}}","permitido"),("UID bloqueado","{{uid_bloqueada}}","denegado"),("UID trabajador sin vivienda","{{uid_trabajador}}","permitido")]:
    event(g,label,"/api/accesos/uid/",{"uid":uid,"acceso":"{{gate_id}}"},"uid",result,headers=[{"key":"X-Device-Key","value":"{{reader_key}}"}])
event(g,"Móvil permitido","/api/accesos/movil/",{"acceso":"{{gate_id}}"},"movil","permitido","lia")
event(g,"Móvil denegado","/api/accesos/movil/",{"acceso":"{{door_id}}"},"movil","denegado","lia")
add(g,"Predeterminado 30 minutos","PATCH","/api/terrenos/{{site_id}}/",{"duracion_invitaciones":30})
invitation(g,"Crear invitación 30 minutos","qr")
add(g,"Imagen QR autorizada","GET","/api/invitaciones/{{qr_id}}/qr/",who="lia",script='pm.test("PNG",()=>pm.expect(pm.response.headers.get("Content-Type")).to.include("image/png"));')
add(g,"Imagen QR ajena","GET","/api/invitaciones/{{qr_id}}/qr/",who="denied",status=403)
event(g,"QR permitido","/api/accesos/invitacion/",{"codigo_qr":"{{qr_code}}","acceso":"{{gate_id}}"},"qr","permitido")
event(g,"QR reutilizado","/api/accesos/invitacion/",{"codigo_qr":"{{qr_code}}","acceso":"{{gate_id}}"},"qr","denegado")
add(g,"Rechazar ajuste consumido","PATCH","/api/invitaciones/{{qr_id}}/duracion/",{"duracion_minutos":60},status=400)

g=folder("03 · Duración, revocación y puerta incorrecta")
add(g,"Predeterminado 45 minutos","PATCH","/api/terrenos/{{site_id}}/",{"duracion_invitaciones":45})
invitation(g,"Nueva invitación usa predeterminado","adjust")
g[-1]["event"][0]["script"]["exec"].append('pm.test("45 minutos",()=>pm.expect(pm.response.json().duracion_minutos).to.eql(45));')
add(g,"Restaurar predeterminado 30","PATCH","/api/terrenos/{{site_id}}/",{"duracion_invitaciones":30})
add(g,"Invitación anterior conserva 45","GET","/api/invitaciones/{{adjust_id}}/",script='pm.test("Emisión conservada",()=>pm.expect(pm.response.json().duracion_minutos).to.eql(45));')
event(g,"Puerta incorrecta","/api/accesos/invitacion/",{"codigo_qr":"{{adjust_code}}","acceso":"{{door_id}}"},"qr","denegado")
add(g,"Puerta incorrecta no consume","GET","/api/invitaciones/{{adjust_id}}/",script='pm.test("Sigue vigente",()=>pm.expect(pm.response.json().estado).to.eql("vigente"));')
add(g,"Ajuste sin autoridad","PATCH","/api/invitaciones/{{adjust_id}}/duracion/",{"duracion_minutos":60},"lia",403)
add(g,"Duración cero","PATCH","/api/invitaciones/{{adjust_id}}/duracion/",{"duracion_minutos":0},status=400)
add(g,"Ajuste autorizado 60","PATCH","/api/invitaciones/{{adjust_id}}/duracion/",{"duracion_minutos":60},script='pm.test("Mismo código",()=>pm.expect(pm.response.json().codigo_qr).to.eql(pm.environment.get("adjust_code")));')
event(g,"QR original tras ajuste","/api/accesos/invitacion/",{"codigo_qr":"{{adjust_code}}","acceso":"{{gate_id}}"},"qr","permitido")
invitation(g,"Crear invitación revocable","revoked")
add(g,"Revocar invitación propia","POST","/api/invitaciones/{{revoked_id}}/revocar/",{},"lia")
event(g,"QR revocado","/api/accesos/invitacion/",{"codigo_qr":"{{revoked_code}}","acceso":"{{gate_id}}"},"qr","denegado")
add(g,"Auditoría de duración","GET","/api/auditoria-duracion/")

g=folder("04 · Historial, filtros y errores")
for route,name in [("?page=1&ordering=-fecha","Página 1 descendente"),("?page=2&ordering=-fecha","Página 2 descendente"),("?page=1&ordering=fecha","Orden ascendente"),("?medio=qr&resultado=denegado","Filtro QR denegados")]:
    add(g,name,"GET","/api/intentos-acceso/"+route)
add(g,"Residente no consulta trabajador","GET","/api/intentos-acceso/?persona={{worker_id}}",who="lia",script='pm.test("Ámbito aislado",()=>pm.expect(pm.response.json().count).to.eql(0));')
add(g,"Rechazar identidad manipulada","POST","/api/accesos/movil/",{"acceso":"{{gate_id}}","persona":"{{worker_id}}"},"lia",400)
add(g,"JWT no autentica al lector","POST","/api/accesos/uid/",{"acceso":"{{gate_id}}","uid":"{{uid_activa}}"},"lia",401)
add(g,"404 de ruta JSON","GET","/api/no-existe/",who=None,status=404)
add(g,"404 de objeto JSON","GET","/api/viviendas/999999999/",status=404)

g=folder("05 · CRUD y asignación con limpieza")
add(g,"Crear persona","POST","/api/personas/",{"first_name":"Persona","last_name":"Entrega","email":"demo{{run_tag}}@example.com"},status=201,script=save("new_person"),pre='pm.environment.set("run_tag",Date.now().toString());')
add(g,"Crear terreno","POST","/api/terrenos/",{"name":"Terreno {{run_tag}}","administrator":"{{admin_id}}"},status=201,script=save("new_site"))
add(g,"Crear vivienda","POST","/api/viviendas/",{"site":"{{new_site}}","kind":"HOUSE","owner_ids":["{{new_person}}"]},status=201,script=save("new_home"))
add(g,"Crear punto","POST","/api/puntos-acceso/",{"site":"{{new_site}}","dwelling":"{{new_home}}","name":"Puerta demo","kind":"DOOR"},status=201,script=save("new_point"))
for resource,key,data in [("personas","new_person",{"first_name":"Editada"}),("terrenos","new_site",{"name":"Editado {{run_tag}}"}),("viviendas","new_home",{"description":"Editada"}),("puntos-acceso","new_point",{"name":"Puerta editada"})]:
    route="/api/"+resource+"/{{"+key+"}}/"
    add(g,"Editar "+resource,"PATCH",route,data)
    add(g,"Consultar "+resource,"GET",route)
add(g,"Asignación válida","POST","/api/viviendas/{{new_home}}/asignaciones/",{"person":"{{worker_id}}","role":"TENANT"},status=201)
add(g,"Asignación duplicada","POST","/api/viviendas/{{new_home}}/asignaciones/",{"person":"{{worker_id}}","role":"TENANT"},status=400)
add(g,"Asignación sin autoridad","POST","/api/viviendas/{{new_home}}/asignaciones/",{"person":"{{worker_id}}","role":"TENANT"},"lia",403)
add(g,"Borrado protegido","DELETE","/api/terrenos/{{new_site}}/",status=400)
for resource,key in [("puntos-acceso","new_point"),("viviendas","new_home"),("terrenos","new_site"),("personas","new_person")]:
    add(g,"Eliminar "+resource,"DELETE","/api/"+resource+"/{{"+key+"}}/",status=204)

g=folder("06 · Vencimiento real (espera 62 segundos)")
add(g,"Predeterminado temporal 1 minuto","PATCH","/api/terrenos/{{site_id}}/",{"duracion_invitaciones":1})
invitation(g,"Crear QR que vencerá","expiry")
add(g,"Restaurar 30 minutos","PATCH","/api/terrenos/{{site_id}}/",{"duracion_invitaciones":30})
event(g,"QR vencido","/api/accesos/invitacion/",{"codigo_qr":"{{expiry_code}}","acceso":"{{gate_id}}"},"qr","denegado")
g[-2]["event"].append({"listen":"prerequest","script":{"type":"text/javascript","exec":["setTimeout(function () {}, 62000);"]}})
add(g,"Rechazar reactivación vencida","PATCH","/api/invitaciones/{{expiry_id}}/duracion/",{"duracion_minutos":120},status=400)

collection={"info":{"name":"SmartConnect · Entrega final TI3041","schema":"https://schema.getpostman.com/json/collection/v2.1.0/collection.json","description":"Ejecutar carpetas en orden. Definir base_url, clave_demo, reader_key y UID en un entorno privado. No exportar ese entorno al repositorio. La carpeta 06 espera 62 segundos; configurar timeout de script >=70000 ms. Concurrencia real adicional: scripts/verify_api.py y pruebas Django."},"item":folders,"variable":[{"key":"base_url","value":"https://32-197-220-250.sslip.io"}]+[{"key":key,"value":""} for key in ("clave_demo","reader_key","uid_activa","uid_bloqueada","uid_trabajador")]}
path=Path("docs/apidog/entrega-final.postman_collection.json")
path.parent.mkdir(parents=True,exist_ok=True)
path.write_text(json.dumps(collection,ensure_ascii=False,indent=2),encoding="utf-8")
print(sum(len(f["item"]) for f in folders), "solicitudes generadas")

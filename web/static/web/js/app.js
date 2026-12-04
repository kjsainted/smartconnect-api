import {setAsciiBackground} from "./ascii.js?v=avance2-ascii-2";

// Cómo modificar
// Cada módulo declara sus campos, su ruta y las funciones que presentan sus datos.
// Para activar un recurso previsto, completa su entrada y cambia su estado a «activo».
// Los colores, dimensiones y posiciones del escenario se editan en tokens.css.
const personName = person => [person.first_name, person.last_name].join(" ");
const MODULES = {
  people: {
    endpoint: "/api/personas/", singular: "persona", plural: "Personas", state: "activo",
    fields: [
      {name:"first_name", label:"Nombre", type:"text", required:true, max:100},
      {name:"last_name", label:"Apellido", type:"text", required:true, max:100},
      {name:"email", label:"Correo", type:"email", required:true, max:254},
      {name:"phone", label:"Teléfono", type:"tel", required:false, max:20}
    ],
    title: personName, short: p => (p.first_name[0] + p.last_name[0]).toUpperCase(),
    summary: p => [p.email],
    detail: p => [["ID",p.id],["Nombre",p.first_name],["Apellido",p.last_name],["Correo",p.email],["Teléfono",p.phone]]
  },
  housing: {
    endpoint: "/api/viviendas/", singular:"vivienda", plural:"Viviendas", state:"activo",
    fields: [

      {name:"site", label:"Terreno", type:"select", required:true, optionsUrl:"/api/terrenos/"},
      {name:"kind", label:"Tipo de vivienda", type:"select", required:true,
       options:[{id:"HOUSE",name:"Casa"},{id:"APARTMENT",name:"Departamento"}]},
      {name:"description", label:"Descripción", type:"text", required:false, max:200},
      {name:"owner_ids", label:"Propietarios", type:"checkboxes", required:true, source:"people", read:"owners"}
    ],
    title: h => h.reference || "Vivienda " + h.code, short: h => h.reference || h.code,
    summary: h => [h.description, h.owners.length + (h.owners.length === 1 ? " propietario" : " propietarios")],
    detail: h => [["ID",h.id],["Código",h.code],...(h.reference ? [["Referencia anterior",h.reference]] : []),
      ["Terreno",h.site_name],["Tipo",h.kind_label],["Descripción",h.description],
      ["Propietarios",ownerLinks(h)],
      ["Participación por persona",h.memberships.map(m => personName(m.person) + " · " + m.role_label +
        (m.assigned_by ? " · Asignó la persona con ID " + m.assigned_by : "") + (m.since ? " · Desde " + m.since : "")).join("\n")]]
  },
  credentials: {
    endpoint:"/api/credenciales/", singular:"credencial", plural:"Credenciales", state:"activo",
    fields:[{name:"uid",label:"UID de la tarjeta",type:"text",required:true,max:128},
      {name:"person",label:"Titular",type:"select",required:true,optionsUrl:"/api/personas/",optionLabel:personName},
      {name:"active",label:"Estado",type:"select",required:true,options:[{id:"true",name:"Activa"},{id:"false",name:"Bloqueada"}]}],
    title:c=>c.uid, short:c=>c.active ? "Activa" : "Bloqueada",
    summary:c=>["Titular · ID "+c.person],
    detail:c=>[["ID",c.id],["UID",c.uid],["Titular",c.person],["Estado",c.active ? "Activa" : "Bloqueada"]]
  },
  sites: {
    endpoint:"/api/terrenos/", singular:"terreno", plural:"Terrenos", state:"activo",
    fields:[{name:"name",label:"Nombre",type:"text",required:true,max:100},
      {name:"administrator",label:"Persona responsable",type:"select",required:true,optionsUrl:"/api/personas/",
       optionLabel:p=>"ID "+p.id+" · "+personName(p)}],
    title:s=>s.name, short:s=>s.name, summary:s=>["Responsable · ID "+s.administrator],
    detail:s=>[["ID",s.id],["Nombre",s.name],["ID de responsable",s.administrator]]
  },
  accessPoints: {
    endpoint:"/api/puntos-acceso/", singular:"punto de acceso", plural:"Puntos de acceso", state:"activo",
    fields:[{name:"name",label:"Nombre",type:"text",required:true,max:100},
      {name:"site",label:"Terreno",type:"select",required:true,optionsUrl:"/api/terrenos/"},
      {name:"dwelling",label:"ID de vivienda (vacío para acceso común)",type:"number"},
      {name:"kind",label:"Tipo",type:"select",required:true,options:[{id:"GATE",name:"Portón"},{id:"DOOR",name:"Puerta"}]}],
    title:p=>p.name, short:p=>p.name, summary:p=>[p.dwelling ? "Vivienda · ID "+p.dwelling : "Acceso común"],
    detail:p=>[["ID",p.id],["Nombre",p.name],["Tipo",p.kind==="GATE" ? "Portón" : "Puerta"],
      ["ID de terreno",p.site],["Vivienda",p.dwelling || "Acceso común"]]
  }
};
const $ = id => document.getElementById(id);
const stage = $("stage");
const panel = $("panel");
const state = {module:"people", records:[], index:0, phase:"loading", revision:0, saving:false};
const config = () => MODULES[state.module];
const active = () => state.records[state.index];
let panelRevision = 0;
let returnFocus = null;
let feedbackTimer;
const staff = stage.dataset.staff === "true";
const viewer = Number(stage.dataset.person);
const managedSites = new Set(JSON.parse($("managed-sites").textContent));
function ownLink(home) { return home.memberships.find(link => link.person.id === viewer); }
function canAssign(home) { return managedSites.has(home.site) || ownLink(home)?.role === "ADMIN_OWNER"; }
function canCreate() { return state.module === "sites" ? staff : managedSites.size > 0; }
function canEdit(record) {
  if (!record) return false;
  if (state.module === "people") return record.id === viewer || managedSites.size > 0;
  if (state.module === "credentials") return managedSites.size > 0;
  if (state.module === "housing") return canAssign(record);
  return managedSites.has(state.module === "sites" ? record.id : record.site);
}
function canDelete(record) { return canEdit(record) && (state.module !== "people" || managedSites.size > 0); }
function announce(message) {
  clearTimeout(feedbackTimer);
  const status = panel.open ? panel.querySelector('[role="status"]') : $("feedback");
  if (!status) return;
  status.textContent = message;
  feedbackTimer = setTimeout(() => {status.textContent = "";}, 4500);
}

function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function button(label, action, className) {
  const el = element("button", label, className);
  el.type = "button";
  el.addEventListener("click", action);
  return el;
}
function resizeStage() {
  setAsciiBackground(stage, state.module);
  fitTitle();
}
function fitTitle() {
  const title = $("title");
  const width = title.parentElement.clientWidth;
  let low = 14, high = 240;
  while (high - low > 0.5) {
    const size = (low + high)/2;
    title.style.fontSize = size + "px";
    if (title.offsetWidth <= width) low = size; else high = size;
  }
  title.style.fontSize = low + "px";
}
async function request(url, method="GET", data) {
  const token = document.cookie.split("; ").find(item => item.startsWith("csrftoken="))?.slice(10) || "";
  const headers = {"Accept":"application/json","X-CSRFToken":token};
  if (data !== undefined) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(url,{method,headers,credentials:"same-origin",body:JSON.stringify(data)});
  } catch {
    $("connection").textContent = "Sin conexión";
    $("connection").dataset.online = "false";
    throw new Error("No se pudo conectar con la API. Comprueba el servidor y vuelve a intentar.");
  }
  $("connection").textContent = "API conectada";
  $("connection").dataset.online = "true";
  if (res.status === 204) return null;
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(payload.detail || ("La API devolvió un error (" + res.status + ")."));
    err.fields = payload;
    throw err;
  }
  if (Array.isArray(payload.results)) {
    const rows = payload.results;
    if (payload.next) { const next = await request(payload.next); rows.push(...(next.people || next)); }
    return payload.roles ? {people: rows, roles: payload.roles} : rows;
  }
  return payload;
}
function nav() {
  const menu = $("nav");
  menu.replaceChildren(button("Inicio", () => openModule("people")));
  for (const [key, info] of Object.entries(MODULES)) {
    const pending = info.state !== "activo";
    const item = button(info.plural, () => openModule(key));
    if (pending) item.append(element("span","Próximamente","pending"));
    item.disabled = pending;
    if (key === state.module) item.setAttribute("aria-current","page");
    menu.append(item);
  }
  const api = element("a","API");
  api.href="/api/"; api.target="_blank"; api.rel="noopener";
  menu.append(api);
}
function paint() {
  const module = config();
  const cards = $("cards");
  cards.replaceChildren();
  for (let offset=-3; offset<=1; offset++) {
    const index = state.index + offset, record = state.records[index], selected = offset === 0;
    const card = button("", () => selected ? showDetail() : select(index), "card" + (selected ? " active" : ""));
    if (record) {
      card.setAttribute("aria-label",(selected ? "Ver detalle de " : "Seleccionar ") + module.title(record));
      card.append(element("span","ID " + record.id,"card-id"),element("strong",selected ? module.title(record) : module.short(record)));
      if (selected) for (const line of module.summary(record).filter(Boolean)) card.append(element("small",line));
      card.append(element("span",selected ? "Ver ficha →" : "Elegir","card-hint"));
      card.title = [module.title(record), ...module.summary(record)].join(" · ");
    } else {
      card.disabled = true;
      if (selected && state.phase === "ready") {
        card.classList.add("empty");
        card.append(element("strong","Sin registros"),element("small",canCreate() ? "Usa «Crear "+module.singular+"» para empezar." : "Aún no tienes registros asignados."));
      } else if (selected) card.textContent = state.phase === "loading" ? "Cargando…" : "Sin conexión";
      else card.setAttribute("aria-hidden","true");
    }
    cards.append(card);
  }
  $("caption").textContent = active() ? (state.index+1) + " de " + state.records.length : "0 de 0";
  $("previous").disabled = state.index === 0 || !active();
  $("next").disabled = state.index >= state.records.length - 1;
  for (const id of ["edit","delete","copy"]) $(id).disabled = !active();
  if (active()) $("json").href = module.endpoint + active().id + "/?format=json";
  else $("json").removeAttribute("href");
  $("edit").hidden = !canEdit(active());
  $("delete").hidden = !canDelete(active());
  $("create").hidden = !canCreate();
  $("create").disabled = state.phase !== "ready";
}
function select(index) {
  if (state.saving || index < 0 || index >= state.records.length) return;
  closePanel(false);
  state.index = index;
  paint();
}
async function openModule(key, wantedId=null, fallbackIndex=3) {
  if (state.saving) return;
  const revision = ++state.revision;
  closePanel(false);
  if (key !== state.module || !stage.querySelector(".ascii-pattern").textContent) setAsciiBackground(stage, key);
  Object.assign(state,{module:key,phase:"loading",records:[],index:0});
  nav();
  $("title").textContent=config().plural;
  $("module-label").textContent="MÓDULO · " + config().plural.toLocaleUpperCase("es");
  $("create").textContent="Crear " + config().singular;
  fitTitle(); paint();
  try {
    const records = await request(config().endpoint);
    if (revision !== state.revision) return;
    state.records=records;
    const found = records.findIndex(r => r.id === wantedId);
    state.index=found >= 0 ? found : Math.max(0,Math.min(fallbackIndex,records.length-1));
    state.phase="ready"; paint();
  } catch (err) {
    if (revision !== state.revision) return;
    state.phase="error"; paint();
    startPanel("Error de conexión");
    panel.append(element("p",err.message),button("Reintentar",() => openModule(key),"pill"));
  }
}
function closePanel(restore=true) {
  if (state.saving) return;
  ++panelRevision;
  if (panel.open) panel.close();
  panel.hidden=true;
  if (restore) (returnFocus?.isConnected && returnFocus !== document.body ? returnFocus : $("create")).focus();
}
function startPanel(title) {
  if (panel.hidden) returnFocus=document.activeElement;
  const revision = ++panelRevision;
  panel.hidden=false;
  if (!panel.open) panel.showModal();
  const head=element("div",undefined,"panel-head");
  const heading=element("h2",title); heading.id="panel-title"; heading.tabIndex=-1;
  const close=button("×",() => closePanel(),"close"); close.setAttribute("aria-label","Cerrar panel");
  const status=element("div","","feedback"); status.setAttribute("role","status");
  head.append(heading,close); panel.replaceChildren(head,status); heading.focus();
  return revision;
}
function panelError(error) {
  const msg=element("p",error.message,"error"); msg.setAttribute("role","alert"); panel.append(msg);
}
function ownerLinks(home) {
  const links = document.createDocumentFragment();
  for (const owner of home.owners) {
    links.append(button(personName(owner) + " · ID " + owner.id, () => showOwner(owner, home), "owner-link"));
  }
  return links;
}

function detailList(rows) {
  const list = element("dl");
  for (const [label, value] of rows) {
    const row = element("div", undefined, "detail-row");
    const description = element("dd");
    description.append(value || "Sin especificar");
    row.append(element("dt", label), description);
    list.append(row);
  }
  return list;
}

async function showOwner(owner, home) {
  const rev = startPanel("Detalle de persona");
  const back = button("Volver a la vivienda", () => showDetail(), "pill");
  try {
    let rows;
    if (owner.can_view_profile) {
      const person = await request(MODULES.people.endpoint + owner.id + "/");
      rows = MODULES.people.detail(person);
    } else {
      const membership = home.memberships.find(link => link.person.id === owner.id);
      rows = [["ID", owner.id], ["Nombre", owner.first_name], ["Apellido", owner.last_name],
              ["Participación", membership?.role_label], ["Vivienda", MODULES.housing.title(home)]];
    }
    if (rev === panelRevision) panel.append(detailList(rows), back);
  } catch (err) {
    if (rev === panelRevision) { panelError(err); panel.append(back); }
  }
}

function addAccessAttempt(point) {
  const result = element("p");
  result.setAttribute("role", "status");
  const attempt = button("Intentar acceso", async () => {
    attempt.disabled = true;
    result.textContent = "Registrando intento…";
    try {
      const row = await request("/api/intentos-acceso/", "POST", {acceso: point.id});
      result.textContent = "Acceso " + row.resultado + ". " + row.motivo + " Intento n.º " + row.id + ".";
    } catch (error) {
      result.textContent = error.message;
    } finally {
      attempt.disabled = false;
    }
  }, "pill");
  panel.append(attempt, result);
}

async function showDetail() {
  if (!active() || state.saving) return;
  const module=config(), id=active().id, rev=startPanel("Detalle de " + module.singular);
  const loading=element("p","Cargando…"); panel.append(loading);
  try {
    const record=await request(module.endpoint+id+"/");
    if (rev !== panelRevision) return;
    loading.remove();
    const rows = module.detail(record);
    if (state.module === "housing") {
      const roles = [ownLink(record)?.role_label, managedSites.has(record.site) ? "Responsable del terreno" : ""].filter(Boolean);
      rows.splice(2, 0, ["Tu participación", roles.join(" · ") || "Personal de gestión"]);
    }
    panel.append(detailList(rows));
    if (state.module === "accessPoints") addAccessAttempt(record);
    if (state.module === "housing" && canAssign(record)) panel.append(button("Asignar persona",()=>showAssignment(record),"pill"));
    if (canEdit(record)) panel.append(button("Editar",()=>showForm(true),"pill"));
  } catch (err) { if (rev === panelRevision) { loading.remove(); panelError(err); } }
}
async function showAssignment(home) {
  const rev = startPanel("Asignar persona");
  const url = MODULES.housing.endpoint + home.id + "/asignaciones/";
  panel.append(element("p", MODULES.housing.title(home) + " · " + home.site_name));
  const back = button("Volver a la vivienda", () => showDetail(), "pill");
  try {
    const choices = await request(url);
    if (rev !== panelRevision) return;
    if (!choices.people.length) {
      panel.append(element("p","Todas las personas disponibles ya participan en esta vivienda."), back);
      return;
    }
    const form = element("form");
    for (const [key, title, options] of [
      ["person", "Persona", choices.people.map(p => [p.id, personName(p) + " · ID " + p.id])],
      ["role", "Participación", Object.entries(choices.roles)]
    ]) {
      const group = element("div", undefined, "field");
      const label = element("label", title), select = element("select");
      select.id = "assignment-" + key; label.htmlFor = select.id;
      select.name = key; select.required = true;
      select.append(new Option("Seleccionar…",""));
      for (const [value, name] of options) select.append(new Option(name,value));
      group.append(label,select); form.append(group);
    }
    const error = element("p","","error"); error.setAttribute("role","alert");
    const submit = element("button","Asignar","primary"); submit.type = "submit";
    const actions = element("div",undefined,"panel-actions"); actions.append(back,submit);
    form.append(error,actions); panel.append(form);
    form.onsubmit = async event => {
      event.preventDefault();
      if (state.saving) return;
      const data = Object.fromEntries(new FormData(form));
      state.saving = true; back.disabled = submit.disabled = true; submit.textContent = "Asignando…";
      try {
        await request(url,"POST",data);
        state.saving = false;
        await openModule("housing",home.id); await showDetail();
        announce("Participación guardada en " + MODULES.housing.title(home) + ".");
      } catch (err) { error.textContent = err.fields ? errorText(err.fields) : err.message; }
      finally { state.saving = false; back.disabled = submit.disabled = false; submit.textContent = "Asignar"; }
    };
  } catch (err) { if (rev === panelRevision) { panelError(err); panel.append(back); } }
}

function errorText(value) {
  if (value && typeof value === "object") return Object.values(value).map(errorText).join(" ");
  return String(value);
}
async function showForm(editing) {
  if (state.saving || state.phase !== "ready" || (editing ? !canEdit(active()) : !canCreate())) return;
  const module=config(), record=editing ? active() : {};
  const rev=startPanel((editing ? "Editar " : "Crear ") + module.singular);
  const loading=element("p","Cargando…"); panel.append(loading);
  const form=element("form"); form.noValidate=true;
  const errors={};
  try {
    for (const field of module.fields) {
      const group=element("div",undefined,"field");
      const fieldId="field-"+field.name;
      if (field.type === "checkboxes") {
        const box=element("fieldset"); box.append(element("legend",field.label));
        const choices=await request(MODULES[field.source].endpoint);
        if (rev !== panelRevision) return;
        const current = record[field.read] || [];
        const available = new Set(choices.map(p=>p.id));
        choices.push(...current.filter(p=>!available.has(p.id)));
        const selected=new Set(current.map(p=>p.id));
        if (!choices.length) box.append(element("p","Crea primero una persona para poder seleccionarla."));
        for (const item of choices) {
          const label=element("label"), input=element("input");
          Object.assign(input,{type:"checkbox",name:field.name,value:item.id,checked:selected.has(item.id)});
          input.setAttribute("aria-describedby",fieldId+"-error");
          label.append(input,document.createTextNode(" "+MODULES[field.source].title(item)+" · ID "+item.id));
          box.append(label);
        }
        group.append(box);
      } else if (field.type === "select") {
        const options = field.options || await request(field.optionsUrl);
        if (rev !== panelRevision) return;
        const label = element("label",field.label), select = element("select");
        label.htmlFor=fieldId; select.id=fieldId; select.name=field.name; select.required=field.required;
        select.setAttribute("aria-describedby",fieldId+"-error");
        const blank=element("option","Seleccionar…"); blank.value=""; blank.disabled=!!field.required; select.append(blank);
        for (const item of options) {
          const option=element("option",field.optionLabel ? field.optionLabel(item) : item.name);
          option.value=item.id; select.append(option);
        }
        select.value=record[field.name] || "";
        group.append(label,select);
      } else {
        const label=element("label",field.label); label.htmlFor=fieldId;
        const input=element("input");
        Object.assign(input,{type:field.type,id:fieldId,name:field.name,value:record[field.name] || "",required:!!field.required});
        if (field.max) input.maxLength=field.max;
        if (field.type === "tel") {
          input.inputMode="numeric"; input.pattern="[0-9]*";
          input.addEventListener("input", () => { input.value=input.value.replace(/[^0-9]/g,""); });
        }
        input.setAttribute("aria-describedby",fieldId+"-error");
        group.append(label,input);
      }
      errors[field.name]=element("p","","error"); errors[field.name].id=fieldId+"-error";
      group.append(errors[field.name]); form.append(group);
    }
  } catch (err) { if (rev===panelRevision) { loading.remove(); panelError(err); } return; }
  if (rev !== panelRevision) return;
  loading.remove();
  const general=element("p","","error"); general.setAttribute("role","alert");
  const actions=element("div",undefined,"panel-actions"), submit=element("button","Guardar","primary");
  submit.type="submit"; actions.append(button("Cancelar",()=>closePanel()),submit);
  form.append(general,actions); panel.append(form);
  form.addEventListener("submit", async event=>{
    event.preventDefault();
    if (state.saving) return;
    if (!form.reportValidity()) return;
    const values=new FormData(form), data={};
    for (const field of module.fields) {
      data[field.name]=field.type==="checkboxes" ? values.getAll(field.name).map(Number) : values.get(field.name);
      if (field.type==="number" && !data[field.name]) data[field.name]=null;
      errors[field.name].textContent="";
      for (const control of form.querySelectorAll('[name="'+CSS.escape(field.name)+'"]')) control.removeAttribute("aria-invalid");
    }
    general.textContent=""; state.saving=true; submit.disabled=true; submit.textContent="Guardando…";
    try {
      const result=await request(module.endpoint+(editing ? record.id+"/" : ""),editing ? "PUT" : "POST",data);
      state.saving=false;
      await openModule(state.module,result.id);
      if (active()?.id===result.id) await showDetail();
      announce((editing ? "Cambios guardados en " : "Registro creado: ") + module.title(result) + ".");
    } catch (err) {
      if (err.fields && Object.keys(err.fields).length) {
        for (const [name,msg] of Object.entries(err.fields)) {
          (errors[name] || general).textContent=errorText(msg);
          for (const control of form.querySelectorAll('[name="'+CSS.escape(name)+'"]')) control.setAttribute("aria-invalid","true");
        }
        const first=Object.keys(err.fields)[0];
        form.querySelector('[name="'+CSS.escape(first)+'"]')?.focus();
      } else general.textContent=err.message;
    } finally { state.saving=false; submit.disabled=false; submit.textContent="Guardar"; }
  });
  form.querySelector("input")?.focus();
}
function confirmDelete() {
  if (!canDelete(active()) || state.saving) return;
  const module=config(), record=active();
  startPanel("Eliminar " + module.singular);
  panel.append(element("p","¿Eliminar a "+module.title(record)+"? Esta acción no se puede deshacer."));
  const actions=element("div",undefined,"panel-actions");
  const error=element("p","","error"); error.setAttribute("role","alert");
  const submit=button("Eliminar",async ()=>{
    if (state.saving) return;
    state.saving=true; submit.disabled=true; submit.textContent="Eliminando…";
    try {
      await request(module.endpoint+record.id+"/","DELETE");
      state.saving=false;
      await openModule(state.module,null,state.index);
      announce("Registro eliminado: " + module.title(record) + ".");
    } catch (err) {error.textContent=err.message;}
    finally {state.saving=false; submit.disabled=false; submit.textContent="Eliminar";}
  },"primary");
  actions.append(button("Cancelar",()=>closePanel()),submit); panel.append(actions,error);
}
function setTheme(theme) {
  document.documentElement.dataset.tema = theme;
  const label = theme === "claro" ? "Activar tema oscuro" : "Activar tema claro";
  $("theme").setAttribute("aria-label", label);
  $("theme").title = label;
}
try {
  const saved = localStorage.getItem("smartconnect.tema");
  if (saved === "claro" || saved === "oscuro") setTheme(saved);
} catch { /* El tema sigue disponible cuando el navegador bloquea el almacenamiento. */ }
$("theme").onclick = () => {
  const theme = document.documentElement.dataset.tema === "claro" ? "oscuro" : "claro";
  setTheme(theme);
  try { localStorage.setItem("smartconnect.tema",theme); } catch { /* Preferencia en memoria. */ }
};
$("previous").onclick = () => select(state.index - 1);
$("next").onclick = () => select(state.index + 1);
$("create").onclick=()=>showForm(false);
$("edit").onclick=()=>showForm(true);
$("delete").onclick=confirmDelete;
$("copy").onclick=async ()=>{
  const id=active()?.id;
  if (!id) return;
  try {await navigator.clipboard.writeText(String(id)); $("caption").textContent="ID copiado · "+id;}
  catch {startPanel("Copiar ID"); panel.append(element("p",String(id)));}
};
panel.addEventListener("cancel",event=>{event.preventDefault();closePanel();});
document.addEventListener("keydown",event=>{
  if (event.altKey || event.ctrlKey || event.metaKey || state.saving) return;
  if (event.key==="Escape" && panel.open) {event.preventDefault();closePanel(); return;}
  if (event.target.closest("input,textarea,select,form") || !panel.hidden) return;
  const actions={ArrowLeft:()=>select(state.index-1),ArrowRight:()=>select(state.index+1),
    n:()=>showForm(false),e:()=>showForm(true),Delete:confirmDelete};
  if (event.key==="Enter" && !event.target.closest("button,a")) {event.preventDefault();showDetail();}
  const action=actions[event.key.length===1 ? event.key.toLowerCase() : event.key];
  if (action) {event.preventDefault();action();}
});
window.addEventListener("resize",resizeStage);
stage.classList.add("enter");
setTimeout(()=>stage.classList.remove("enter"),1180);
openModule("people");


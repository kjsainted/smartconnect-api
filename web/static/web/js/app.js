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
      {name:"code", label:"Código", type:"text", required:true, max:20},
      {name:"site", label:"Terreno", type:"select", required:true, optionsUrl:"/api/terrenos/"},
      {name:"kind", label:"Tipo de vivienda", type:"select", required:true,
       options:[{id:"HOUSE",name:"Casa"},{id:"APARTMENT",name:"Departamento"}]},
      {name:"description", label:"Descripción", type:"text", required:false, max:200},
      {name:"owner_ids", label:"Propietarios", type:"checkboxes", required:true, source:"people", read:"owners"}
    ],
    title: h => h.code, short: h => h.code,
    summary: h => [h.description, h.owners.length + (h.owners.length === 1 ? " propietario" : " propietarios")],
    detail: h => [["ID",h.id],["Código",h.code],["Terreno",h.site_name],["Tipo",h.kind_label],["Descripción",h.description],
      ["Propietarios",h.owners.map(p => personName(p) + " · ID " + p.id).join("\n")],
      ["Participación por persona",h.memberships.map(m => personName(m.person) + " · " + m.role_label +
        (m.assigned_by ? " · Asignó la persona con ID " + m.assigned_by : "") + (m.since ? " · Desde " + m.since : "")).join("\n")]]
  },
  credentials: {plural:"Credenciales",state:"proximamente"},
  sites: {
    endpoint:"/api/terrenos/", singular:"terreno", plural:"Terrenos", state:"activo",
    fields:[{name:"name",label:"Nombre",type:"text",required:true,max:100},
      {name:"administrator",label:"ID de la persona responsable",type:"number",required:true}],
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
function scaleStage() {
  stage.style.setProperty("--scale", Math.min(innerWidth/stage.offsetWidth, innerHeight/stage.offsetHeight));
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
      card.title = [module.title(record), ...module.summary(record)].join(" · ");
    } else {
      card.disabled = true;
      if (selected) card.textContent = ({loading:"Cargando…",error:"Sin conexión",ready:"Sin registros"})[state.phase];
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
  panel.hidden=true;
  if (restore) (returnFocus?.isConnected && returnFocus !== document.body ? returnFocus : $("create")).focus();
}
function startPanel(title) {
  if (panel.hidden) returnFocus=document.activeElement;
  const revision = ++panelRevision;
  panel.hidden=false;
  const head=element("div",undefined,"panel-head");
  const heading=element("h2",title); heading.id="panel-title"; heading.tabIndex=-1;
  const close=button("×",() => closePanel(),"close"); close.setAttribute("aria-label","Cerrar panel");
  head.append(heading,close); panel.replaceChildren(head); heading.focus();
  return revision;
}
function panelError(error) {
  const msg=element("p",error.message,"error"); msg.setAttribute("role","alert"); panel.append(msg);
}
async function showDetail() {
  if (!active() || state.saving) return;
  const module=config(), id=active().id, rev=startPanel("Detalle de " + module.singular);
  const loading=element("p","Cargando…"); panel.append(loading);
  try {
    const record=await request(module.endpoint+id+"/");
    if (rev !== panelRevision) return;
    loading.remove();
    const list=element("dl");
    for (const [label,value] of module.detail(record)) {
      const row=element("div",undefined,"detail-row");
      row.append(element("dt",label),element("dd",value || "Sin especificar"));
      list.append(row);
    }
    panel.append(list,button("Editar",()=>showForm(true),"pill"));
  } catch (err) { if (rev === panelRevision) { loading.remove(); panelError(err); } }
}
function errorText(value) {
  if (value && typeof value === "object") return Object.values(value).map(errorText).join(" ");
  return String(value);
}
async function showForm(editing) {
  if (state.saving || state.phase !== "ready" || (editing && !active())) return;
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
        const blank=element("option","Seleccionar…"); blank.value=""; select.append(blank);
        for (const item of options) {
          const option=element("option",item.name); option.value=item.id; select.append(option);
        }
        select.value=record[field.name] || "";
        group.append(label,select);
      } else {
        const label=element("label",field.label); label.htmlFor=fieldId;
        const input=element("input");
        Object.assign(input,{type:field.type,id:fieldId,name:field.name,value:record[field.name] || "",required:!!field.required});
        if (field.max) input.maxLength=field.max;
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
    const values=new FormData(form), data={};
    for (const field of module.fields) {
      data[field.name]=field.type==="checkboxes" ? values.getAll(field.name).map(Number) : values.get(field.name);
      if (field.type==="number" && !data[field.name]) data[field.name]=null;
      errors[field.name].textContent="";
      for (const control of form.querySelectorAll('[name="'+CSS.escape(field.name)+'"]')) control.removeAttribute("aria-invalid");
    }
    general.textContent=""; state.saving=true; submit.disabled=true;
    try {
      const result=await request(module.endpoint+(editing ? record.id+"/" : ""),editing ? "PUT" : "POST",data);
      state.saving=false;
      await openModule(state.module,result.id);
      if (active()?.id===result.id) await showDetail();
    } catch (err) {
      if (err.fields && Object.keys(err.fields).length) {
        for (const [name,msg] of Object.entries(err.fields)) {
          (errors[name] || general).textContent=errorText(msg);
          for (const control of form.querySelectorAll('[name="'+CSS.escape(name)+'"]')) control.setAttribute("aria-invalid","true");
        }
        const first=Object.keys(err.fields)[0];
        form.querySelector('[name="'+CSS.escape(first)+'"]')?.focus();
      } else general.textContent=err.message;
    } finally { state.saving=false; submit.disabled=false; }
  });
  form.querySelector("input")?.focus();
}
function confirmDelete() {
  if (!active() || state.saving) return;
  const module=config(), record=active();
  startPanel("Eliminar " + module.singular);
  panel.append(element("p","¿Eliminar a "+module.title(record)+"? Esta acción no se puede deshacer."));
  const actions=element("div",undefined,"panel-actions");
  const error=element("p","","error"); error.setAttribute("role","alert");
  const submit=button("Eliminar",async ()=>{
    if (state.saving) return;
    state.saving=true; submit.disabled=true;
    try {
      await request(module.endpoint+record.id+"/","DELETE");
      state.saving=false;
      await openModule(state.module,null,state.index);
    } catch (err) {error.textContent=err.message;}
    finally {state.saving=false; submit.disabled=false;}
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
document.addEventListener("keydown",event=>{
  if (event.altKey || event.ctrlKey || event.metaKey || state.saving) return;
  if (event.key==="Escape") {closePanel(); return;}
  if (event.target.closest("input,textarea,select,form") || !panel.hidden) return;
  const actions={ArrowLeft:()=>select(state.index-1),ArrowRight:()=>select(state.index+1),
    n:()=>showForm(false),e:()=>showForm(true),Delete:confirmDelete};
  if (event.key==="Enter" && !event.target.closest("button,a")) {event.preventDefault();showDetail();}
  const action=actions[event.key.length===1 ? event.key.toLowerCase() : event.key];
  if (action) {event.preventDefault();action();}
});
window.addEventListener("resize",scaleStage);
scaleStage();
stage.classList.add("enter");
setTimeout(()=>stage.classList.remove("enter"),1180);
openModule("people");


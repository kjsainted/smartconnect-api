import {icon} from "./icons.js";
import {request, pageRequest, hasInvitationLogin, signInForInvitations} from "./api.js";
import {setAsciiBackground} from "./ascii.js?v=panel-1";

const personName = person => [person.first_name, person.last_name].join(" ");
const MODULES = {
  people: {
    placeholder:"Buscar por nombre, correo o ID",
    columns:["Nombre","Correo electrónico","Teléfono"],
    cells:p => [personName(p),p.email,p.phone],
    endpoint: "/api/personas/", singular: "persona", plural: "Personas",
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
    placeholder:"Buscar por referencia, terreno o ID",
    columns:["Vivienda","Terreno","Tipo","Descripción"],
    cells:h => [h.reference || "Vivienda " + h.code,h.site_name,h.kind_label,h.description],
    endpoint: "/api/viviendas/", singular:"vivienda", plural:"Viviendas",
    fields: [
      {name:"site", label:"Terreno", type:"select", required:true, optionsUrl:"/api/terrenos/"},
      {name:"kind", label:"Tipo de vivienda", type:"select", required:true,
       options:[{id:"HOUSE",name:"Casa"},{id:"APARTMENT",name:"Departamento"}]},
      {name:"description", label:"Descripción", type:"text", required:false, max:200},
      {name:"owner_ids", label:"Propietarios", type:"checkboxes", required:true, source:"people", read:"owners"}
    ],
    title: h => h.reference || "Vivienda " + h.code,
    summary: h => [h.description, h.owners.length + (h.owners.length === 1 ? " propietario" : " propietarios")],
    detail: h => [["ID",h.id],["Código",h.code],...(h.reference ? [["Referencia anterior",h.reference]] : []),
      ["Terreno",h.site_name],["Tipo",h.kind_label],["Descripción",h.description],
      ["Propietarios",ownerLinks(h)],
      ["Participación por persona",h.memberships.map(m => personName(m.person) + " · " + m.role_label +
        (m.assigned_by ? " · Asignó la persona con ID " + m.assigned_by : "") + (m.since ? " · Desde " + m.since : "")).join("\n")]]
  },
  credentials: {
    placeholder:"Buscar por UID, estado o ID",
    columns:["UID","Titular","Estado"],
    cells:c => [c.uid,"ID " + c.person,c.active ? "Activa" : "Bloqueada"],
    endpoint:"/api/credenciales/", singular:"credencial", plural:"Credenciales",
    fields:[{name:"uid",label:"UID de la tarjeta",type:"text",required:true,max:128},
      {name:"person",label:"Titular",type:"select",required:true,optionsUrl:"/api/personas/",optionLabel:personName},
      {name:"active",label:"Estado",type:"select",required:true,options:[{id:"true",name:"Activa"},{id:"false",name:"Bloqueada"}]}],
    title:c=>c.uid,
    summary:c=>["Titular · ID "+c.person],
    detail:c=>[["ID",c.id],["UID",c.uid],["Titular",c.person],["Estado",c.active ? "Activa" : "Bloqueada"]]
  },
  sites: {
    columns:["Terreno","Responsable","Duración de invitaciones"],
    cells:s => [s.name,"ID " + s.administrator,s.duracion_invitaciones + " min"],
    endpoint:"/api/terrenos/", singular:"terreno", plural:"Terrenos",
    fields:[{name:"name",label:"Nombre",type:"text",required:true,max:100},
      {name:"administrator",label:"Persona responsable",type:"select",required:true,optionsUrl:"/api/personas/",
       optionLabel:p=>"ID "+p.id+" · "+personName(p)}],
    title:s=>s.name, summary:s=>["Responsable · ID "+s.administrator],
    detail:s=>[["ID",s.id],["Nombre",s.name],["ID de responsable",s.administrator]]
  },
  accessPoints: {
    columns:["Punto de acceso","Terreno","Tipo","Estado"],
    cells:p => [p.name,"ID " + p.site,p.kind === "GATE" ? "Portón" : "Puerta",p.enabled ? "Habilitado" : "Deshabilitado"],
    endpoint:"/api/puntos-acceso/", singular:"punto de acceso", plural:"Puntos de acceso",
    fields:[{name:"name",label:"Nombre",type:"text",required:true,max:100},
      {name:"site",label:"Terreno",type:"select",required:true,optionsUrl:"/api/terrenos/"},
      {name:"dwelling",label:"ID de vivienda (vacío para acceso común)",type:"number"},
      {name:"kind",label:"Tipo",type:"select",required:true,options:[{id:"GATE",name:"Portón"},{id:"DOOR",name:"Puerta"}]}],
    title:p=>p.name, summary:p=>[p.dwelling ? "Vivienda · ID "+p.dwelling : "Acceso común"],
    detail:p=>[["ID",p.id],["Nombre",p.name],["Tipo",p.kind==="GATE" ? "Portón" : "Puerta"],
      ["ID de terreno",p.site],["Vivienda",p.dwelling || "Acceso común"]]
  },
  history: {
    endpoint:"/api/intentos-acceso/", singular:"intento", plural:"Historial",
    title: r => "Intento " + r.id,
    columns: ["Fecha y hora", "Acceso", "Medio", "Resultado"],
    cells: r => [dateLabel(r.fecha), pointName(r.acceso), medium[r.medio], r.resultado],
    detail:r => [["Fecha", dateLabel(r.fecha)], ["Acceso",pointName(r.acceso)], ["Medio", medium[r.medio]],
      ["Resultado",r.resultado], ["Motivo",r.motivo], ["Persona", r.nombre_invitado || (r.persona ? "ID " + r.persona : "Sin identificar")],
      ...(r.invitacion ? [["Invitación", r.invitacion],["Solicitante",r.solicitante]] : [])],
    filters: [
      ["medio","Medio",{"":"Todos los medios",uid:"RFID",movil:"Móvil",qr:"QR"}],
      ["resultado","Resultado",{"":"Todos los resultados",permitido:"Permitido",denegado:"Denegado"}],
      ["ordering","Orden",{"-fecha":"Más recientes",fecha:"Más antiguos"}]
    ]
  },
  invitations: {
    endpoint:"/api/invitaciones/", singular:"invitación", plural:"Invitaciones",
    title:r => r.nombre_invitado,
    columns:["Invitado","Acceso","Vencimiento","Estado"],
    cells:r => [r.nombre_invitado, pointName(r.acceso), dateLabel(r.vence_en), r.estado],
    detail:r => [["Invitado",r.nombre_invitado],["Acceso",pointName(r.acceso)],["Estado",r.estado],
      ["Emisión",dateLabel(r.emitida_en)],["Vencimiento",dateLabel(r.vence_en)],["Duración",r.duracion_minutos + " min"]],
    filters:[["estado","Estado",{"":"Todos los estados",vigente:"Vigentes",utilizada:"Utilizadas",revocada:"Revocadas",vencida:"Vencidas"}]],
    fields:[
      {name:"nombre_invitado",label:"Nombre del invitado",type:"text",required:true,max:120},
      {name:"acceso",label:"Punto de acceso",type:"select",required:true,optionLabel:p => p.name + " · ID " + p.id}
    ]
  }
};
const $ = id => document.getElementById(id);
const stage = $("stage");
const panel = $("panel");
const state = {
  module:"people", mode:"list", all:[], records:[], index:0, page:1, total:0,
  points:new Map(), choices:[], phase:"loading", revision:0, saving:false
};
let qrUrl;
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
function canCreate() {
  if (state.module === "invitations") return state.choices.length > 0;
  if (state.module === "history") return false;
  return state.module === "sites" ? staff : managedSites.size > 0;
}
function canEdit(record) {
  if (!record || isActivity()) return false;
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
const PAGE_SIZE = 10;
const medium = {uid:"RFID",movil:"Móvil",qr:"QR"};
const dateFormat = new Intl.DateTimeFormat("es-CL", {
  dateStyle:"short", timeStyle:"short", timeZone:"America/Santiago"
});
const dateLabel = value => dateFormat.format(new Date(value));
const pointName = id => state.points.get(id)?.name || "Acceso " + id;
const isActivity = () => Boolean(config().filters);
const isCarousel = () => !isActivity() && state.mode === "cards";

function control(symbol, label, action) {
  const el = button("", action, "icon-button");
  el.title = label;
  el.setAttribute("aria-label", label);
  el.append(icon(symbol));
  return el;
}

function actionsFor(record, index) {
  const actions = element("div", undefined, "actions");
  const name = config().title(record);
  function act(callback) {
    state.index = index;
    callback();
  }
  if (canEdit(record)) actions.append(control("edit", "Editar " + name, () => act(() => showForm(true))));
  if (canDelete(record)) actions.append(control("delete", "Eliminar " + name, () => act(confirmDelete)));
  const open = control("right", "Ver ficha de " + name, () => act(showDetail));
  if (state.module === "invitations" && record.estado === "vigente") {
    open.replaceChildren(icon("invitations"));
    open.title = "Ver QR de " + name;
    open.setAttribute("aria-label", open.title);
  }
  actions.append(open);
  return actions;
}

function drawTable(start) {
  const table = $("results");
  const {columns, cells} = config();
  const head = element("tr");
  for (const label of ["ID", ...columns, "Acciones"]) {
    const th = element("th", label);
    th.scope = "col";
    head.append(th);
  }
  table.tHead.replaceChildren(head);
  const rows = state.records.slice(start, start + PAGE_SIZE).map((record, offset) => {
    const index = start + offset;
    const row = element("tr");
    const open = () => {
      state.index = index;
      showDetail();
    };
    row.append(element("td", record.id, "record-id"));
    const values = cells(record);
    values.forEach((value, col) => {
      const cell = element("td");
      cell.dataset.label = columns[col];
      if (col === 0) {
        const name = button("", open, "record-title");
        if (state.module === "people") name.append(element("span",config().short(record),"avatar"));
        name.append(element("span",value));
        cell.append(name);
      } else if (["Resultado","Estado"].includes(columns[col])) {
        const badge = element("span", value, "badge");
        badge.dataset.status = value;
        cell.append(badge);
      } else {
        cell.textContent = value || "—";
      }
      row.append(cell);
    });
    const tools = element("td");
    tools.append(actionsFor(record, index));
    row.append(tools);
    row.addEventListener("click", event => {
      if (!event.target.closest("button") && !getSelection().toString()) open();
    });
    return row;
  });
  table.tBodies[0].replaceChildren(...rows);
}

function drawCarousel() {
  const module = config();
  const cards = $("cards");
  cards.replaceChildren();
  for (let offset = -1; offset <= 1; offset++) {
    const index = state.index + offset;
    const record = state.records[index];
    if (!record) {
      cards.append(element("div"));
      continue;
    }
    const card = element("article", undefined, offset ? "card" : "card active");
    const choose = button("", () => offset ? select(index) : showDetail(), "card-content");
    choose.setAttribute("aria-label", (offset ? "Seleccionar " : "Ver ficha de ") + module.title(record));
    choose.append(element("small","ID " + record.id), element("strong",module.title(record)));
    for (const line of module.summary(record).filter(Boolean)) choose.append(element("span",line));
    card.append(choose);
    if (!offset) card.append(actionsFor(record,index));
    cards.append(card);
  }
}

function paint() {
  const loading = state.phase === "loading";
  const ready = state.phase === "ready";
  const carousel = isCarousel();
  const visible = ready && Boolean(active());
  const count = isActivity() ? state.total : state.records.length;
  const start = (state.page - 1) * PAGE_SIZE;
  $("records").setAttribute("aria-busy", loading);
  $("results").hidden = !visible || carousel;
  $("cards").hidden = !visible || !carousel;
  $("empty").hidden = visible;
  $("pagination").hidden = !visible;
  $("create").hidden = !canCreate();
  $("create").disabled = !ready;
  $("list-mode").setAttribute("aria-pressed", !carousel);
  $("card-mode").setAttribute("aria-pressed", carousel);
  if ($("results").hidden) $("results").tBodies[0].replaceChildren();
  if ($("cards").hidden) $("cards").replaceChildren();
  if (!visible) {
    const box = $("empty");
    box.replaceChildren();
    if (loading) box.textContent = "Cargando…";
    else if (state.phase === "locked") {
      box.append(button("Confirmar identidad", confirmIdentity, "pill"));
    } else if (state.phase === "error") {
      box.append(element("p",state.message),button("Reintentar", () => loadRecords(), "pill"));
    } else if ($("search").value) {
      box.append(element("p","No hay coincidencias."),button("Borrar búsqueda",clearSearch,"pill"));
    } else if (state.module === "invitations" && !canCreate()) {
      box.textContent = "No hay invitaciones para mostrar. Tu cuenta no tiene accesos habilitados para invitar.";
    } else box.textContent = "No hay registros para mostrar.";
    return;
  }
  if (carousel) drawCarousel();
  else drawTable(isActivity() ? 0 : start);
  const position = carousel ? state.index + 1 : start + 1 + "–" + Math.min(start + PAGE_SIZE, count);
  $("caption").textContent = position + " de " + count;
  $("previous").disabled = carousel ? state.index === 0 : start === 0;
  $("next").disabled = carousel ? state.index + 1 === count : start + PAGE_SIZE >= count;
}

function select(index) {
  if (state.saving || index < 0 || index >= state.records.length) return;
  state.index = index;
  state.page = Math.floor(index / PAGE_SIZE) + 1;
  paint();
}

function move(direction) {
  if (state.phase !== "ready" || (direction === -1 ? $("previous") : $("next")).disabled) return;
  if (isCarousel()) return select(state.index + direction);
  state.page += direction;
  if (isActivity()) loadRecords();
  else select((state.page - 1) * PAGE_SIZE);
}

function normalize(value) {
  return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}

function searchRecords(wantedId, fallback = 0) {
  const term = normalize($("search").value);
  const id = /^#?\d+$/.test(term) ? Number(term.replace("#","")) : null;
  state.records = state.all.filter(record => {
    if (!term) return true;
    if (id === record.id) return true;
    if (term.startsWith("#") && id !== null) return false;
    if (id !== null && state.module === "people") return record.phone === term;
    return config().cells(record).some(value => value && normalize(value).includes(term));
  });
  const found = state.records.findIndex(record => record.id === wantedId);
  if (wantedId && found === -1 && term) {
    $("search").value = "";
    return searchRecords(wantedId, fallback);
  }
  state.index = found >= 0 ? found : Math.max(0,Math.min(fallback,state.records.length-1));
  state.page = Math.floor(state.index / PAGE_SIZE) + 1;
  paint();
}

function clearSearch() {
  $("search").value = "";
  searchRecords();
  $("search").focus();
}

function setupFilters() {
  const box = $("filters");
  box.replaceChildren();
  box.hidden = !isActivity();
  $("modes").hidden = $("search-box").hidden = isActivity();
  $("search").placeholder = config().placeholder || "Buscar por nombre o ID";
  $("search").setAttribute("aria-label",$("search").placeholder);
  if (!isActivity()) return;
  for (const [name, label, options] of config().filters) {
    const filter = element("select");
    filter.name = name;
    filter.setAttribute("aria-label", label);
    for (const [value, title] of Object.entries(options)) filter.append(new Option(title,value));
    filter.onchange = () => {
      state.page = 1;
      loadRecords();
    };
    box.append(filter);
  }
  box.append(button("Actualizar", () => loadRecords(), "pill"));
}

async function loadRecords(wantedId = null, fallback = 0) {
  const revision = ++state.revision;
  state.phase = "loading";
  state.records = [];
  state.index = 0;
  paint();
  const module = config();
  try {
    if (state.module === "invitations" && !hasInvitationLogin()) {
      state.phase = "locked";
      paint();
      confirmIdentity();
      return;
    }
    if (isActivity()) {
      const params = new URLSearchParams({page:state.page, page_size:PAGE_SIZE});
      for (const filter of $("filters").querySelectorAll("select")) {
        if (filter.value) params.set(filter.name,filter.value);
      }
      const requests = [pageRequest(module.endpoint + "?" + params), request("/api/puntos-acceso/?page_size=100")];
      if (state.module === "invitations") requests.push(request("/api/puntos-acceso/?para_invitar=1&page_size=100"));
      const [batch, points, choices] = await Promise.all(requests);
      if (revision !== state.revision) return;
      state.points = new Map(points.map(p => [p.id,p]));
      state.choices = choices || [];
      state.records = batch.results;
      state.total = batch.count;
      state.index = Math.max(0, state.records.findIndex(r => r.id === wantedId));
      state.phase = "ready";
      paint();
    } else {
      const rows = await request(module.endpoint + "?page_size=100");
      if (revision !== state.revision) return;
      state.all = rows;
      state.phase = "ready";
      searchRecords(wantedId, fallback);
    }
  } catch (err) {
    if (revision !== state.revision) return;
    if (state.module === "invitations" && !hasInvitationLogin()) {
      state.phase = "locked";
      paint();
      confirmIdentity();
      return;
    }
    if (err.status === 404 && state.page > 1) {
      state.page = 1;
      return loadRecords();
    }
    state.phase = "error";
    state.message = err.message;
    paint();
  }
}

function openModule() {
  if (state.saving) {
    history.replaceState(null, "", "#" + state.module);
    return;
  }
  const hash = location.hash.slice(1);
  const key = Object.hasOwn(MODULES,hash) ? hash : "people";
  closePanel(false);
  state.module = key;
  state.page = 1;
  state.all = [];
  state.choices = [];
  $("search").value = "";
  for (const link of $("nav").querySelectorAll("a")) {
    if (link.hash === "#" + key) link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
  $("title").textContent = config().plural;
  document.title = config().plural + " · SmartConnect";
  $("module-label").textContent = isActivity() ? "Actividad" : "Administración";
  $("create").querySelector("span").textContent = "Crear " + config().singular;
  setAsciiBackground($("hero"), key);
  setupFilters();
  loadRecords();
}

function releaseQR() {
  if (qrUrl) URL.revokeObjectURL(qrUrl);
  qrUrl = null;
}
function closePanel(restore=true) {
  if (state.saving) return;
  releaseQR();
  ++panelRevision;
  if (panel.open) panel.close();
  panel.hidden=true;
  panel.replaceChildren();
  if (restore) {
    const fallback = $("menu").offsetWidth ? $("menu") : $("nav").querySelector("[aria-current]");
    (returnFocus?.isConnected && returnFocus !== document.body ? returnFocus : fallback).focus();
  }
}
function startPanel(title) {
  releaseQR();
  if (panel.hidden) returnFocus=document.activeElement;
  panel.scrollTop=0;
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

function confirmIdentity() {
  const rev = startPanel("Invitaciones");
  const form = element("form");
  const user = stage.dataset.username;
  const label = element("label", "Contraseña de " + user, "field");
  const password = element("input");
  password.type = "password";
  password.autocomplete = "current-password";
  password.required = true;
  label.append(password);
  const error = element("p", "", "error");
  error.setAttribute("role","alert");
  const submit = element("button", "Continuar", "primary");
  form.append(label,error,submit);
  panel.append(element("p","Confirma tu identidad para acceder a los códigos QR."),form);
  form.onsubmit = async event => {
    event.preventDefault();
    if (submit.disabled) return;
    submit.disabled = true;
    try {
      await signInForInvitations(user, password.value);
      password.value = "";
      if (rev !== panelRevision) return;
      closePanel(false);
      await loadRecords();
    } catch (err) {
      error.textContent = err.status === 401 ? "Revisa tu contraseña e intenta de nuevo." : err.message;
      password.select();
    } finally {
      submit.disabled = false;
    }
  };
  password.focus();
}

async function invitationTools(record, rev) {
  if (record.estado !== "vigente") return;
  const endpoint = config().endpoint + record.id + "/";
  const tools = element("div", undefined, "invitation-tools");
  const qr = element("div", "Cargando QR…", "qr");
  const actions = element("div", undefined, "panel-actions");
  if (managedSites.has(state.points.get(record.acceso)?.site)) {
    actions.append(button("Ajustar duración", () => changeInvitation(record, "duracion")));
  }
  actions.append(button("Revocar", () => changeInvitation(record, "revocar")));
  tools.append(qr,actions);
  panel.append(tools);
  try {
    const image = await request(endpoint + "qr/");
    if (rev !== panelRevision) return;
    qrUrl = URL.createObjectURL(image);
    const img = element("img");
    img.src = qrUrl;
    img.alt = "QR de " + record.nombre_invitado;
    const download = element("a", "Descargar QR", "pill");
    download.href = qrUrl;
    download.download = "invitacion-" + record.id + ".png";
    qr.replaceChildren(img,download);
  } catch (err) {
    if (rev === panelRevision) qr.textContent = err.message;
  }
}

function changeInvitation(record, action) {
  const changingTime = action === "duracion";
  startPanel(changingTime ? "Ajustar duración" : "Revocar invitación");
  const form = element("form");
  form.append(element("p", record.nombre_invitado + " · " + pointName(record.acceso)));
  const minutes = element("input");
  if (changingTime) {
    const label = element("label","Minutos desde la emisión (1 a 1440)", "field");
    Object.assign(minutes,{type:"number",min:1,max:1440,required:true,value:record.duracion_minutos});
    label.append(minutes);
    form.append(label);
  } else {
    form.append(element("p","El código QR dejará de funcionar. Esta acción es irreversible."));
  }
  const controls = element("div", undefined, "panel-actions");
  const submit = element("button",changingTime ? "Guardar" : "Revocar","primary");
  const error = element("p", "", "error");
  error.setAttribute("role","alert");
  controls.append(button("Cancelar",showDetail),submit);
  form.append(error,controls);
  panel.append(form);
  form.onsubmit = async event => {
    event.preventDefault();
    if (state.saving) return;
    state.saving = submit.disabled = true;
    try {
      const url = config().endpoint + record.id + "/" + action + "/";
      await request(url,changingTime ? "PATCH" : "POST",changingTime ? {duracion_minutos:Number(minutes.value)} : {});
      state.saving = false;
      closePanel(false);
      await loadRecords(record.id);
      announce(changingTime ? "Duración actualizada." : "Invitación revocada.");
    } catch (err) {
      error.textContent = err.fields ? errorText(err.fields) : err.message;
    } finally {
      state.saving = submit.disabled = false;
    }
  };
}

function detailActions(record) {
  const row = element("div",undefined,"panel-actions");
  if (canEdit(record)) row.append(button("Editar",() => showForm(true)));
  if (canDelete(record)) row.append(button("Eliminar",confirmDelete));
  row.append(button("Copiar ID",async () => {
    try {
      await navigator.clipboard.writeText(String(record.id));
      announce("ID copiado.");
    } catch {
      announce("ID " + record.id);
    }
  }));
  if (state.module !== "invitations") {
    const json = element("a","Ver JSON");
    json.href = config().endpoint + record.id + "/?format=json";
    json.target = "_blank";
    json.rel = "noopener";
    row.append(json);
  }
  panel.append(row);
}

async function showDetail() {
  if (!active() || state.saving) return;
  const module=config(), id=active().id, rev=startPanel("Detalle de " + module.singular + " · " + id);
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
    if (state.module === "invitations") invitationTools(record,rev);
    detailActions(record);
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
        closePanel(false);
        await loadRecords(home.id);
        if (state.module !== "housing") return;
        if (active()?.id === home.id) await showDetail();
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
        const options = state.module === "invitations" ? state.choices : field.options || await request(field.optionsUrl);
        if (rev !== panelRevision) return;
        const label = element("label",field.label), select = element("select");
        label.htmlFor=fieldId; select.id=fieldId; select.name=field.name; select.required=field.required;
        select.setAttribute("aria-describedby",fieldId+"-error");
        const blank=element("option","Seleccionar…"); blank.value=""; blank.disabled=!!field.required; select.append(blank);
        for (const item of options) {
          const option=element("option",field.optionLabel ? field.optionLabel(item) : item.name);
          option.value=item.id; select.append(option);
        }
        select.value=record[field.name] ?? "";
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
      closePanel(false);
      if (state.module === "invitations") {
        state.page = 1;
        setupFilters();
      }
      await loadRecords(result.id);
      if (module !== config()) return;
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
  panel.append(element("p","¿Eliminar «"+module.title(record)+"» (ID "+record.id+")? Esta acción no se puede deshacer."));
  const actions=element("div",undefined,"panel-actions");
  const error=element("p","","error"); error.setAttribute("role","alert");
  const submit=button("Eliminar",async ()=>{
    if (state.saving) return;
    state.saving=true; submit.disabled=true; submit.textContent="Eliminando…";
    try {
      await request(module.endpoint+record.id+"/","DELETE");
      state.saving=false;
      closePanel(false);
      await loadRecords(null,state.index);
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
  $("theme").replaceChildren(icon(theme === "claro" ? "moon" : "sun"));
}
function setMode(mode) {
  state.mode = mode;
  state.page = Math.floor(state.index / PAGE_SIZE) + 1;
  paint();
  try { localStorage.setItem("smartconnect.vista",mode); } catch { /* Preferencia en memoria. */ }
}
function setMenu(open) {
  $("menu").setAttribute("aria-expanded",String(open));
  $("navigation").classList.toggle("expanded",open);
}
for (const el of document.querySelectorAll("[data-icon]")) el.prepend(icon(el.dataset.icon));
for (const link of document.querySelectorAll(".utilities a")) link.append(icon("external"));
try {
  if (localStorage.getItem("smartconnect.vista") === "cards") state.mode = "cards";
  if (localStorage.getItem("smartconnect.tema") === "claro") setTheme("claro");
} catch { /* El modo y el tema siguen disponibles sin almacenamiento. */ }
setTheme(document.documentElement.dataset.tema);
$("theme").onclick = () => {
  const theme = document.documentElement.dataset.tema === "claro" ? "oscuro" : "claro";
  setTheme(theme);
  try { localStorage.setItem("smartconnect.tema",theme); } catch { /* Preferencia en memoria. */ }
};
$("menu").onclick = () => setMenu($("menu").getAttribute("aria-expanded") !== "true");
$("nav").onclick = event => {
  if (event.target.closest("a")) setMenu(false);
};
$("list-mode").onclick = () => setMode("list");
$("card-mode").onclick = () => setMode("cards");
$("search").oninput = () => searchRecords();
$("previous").onclick = () => move(-1);
$("next").onclick = () => move(1);
$("create").onclick = () => showForm(false);
panel.addEventListener("cancel",event => { event.preventDefault(); closePanel(); });
document.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey || state.saving || panel.open) return;
  if (event.key === "Escape") setMenu(false);
  if (event.target.closest("input,textarea,select,form")) return;
  if (event.key === "/" && !isActivity()) {
    event.preventDefault();
    $("search").focus();
  }
  if (event.key.toLowerCase() === "n" && canCreate()) showForm(false);
  if (!isCarousel()) return;
  if (event.key === "ArrowLeft") move(-1);
  if (event.key === "ArrowRight") move(1);
  if (event.key === "Enter" && !event.target.closest("button,a")) showDetail();
  if (event.key.toLowerCase() === "e") showForm(true);
  if (event.key === "Delete") confirmDelete();
});
window.addEventListener("hashchange",openModule);
new ResizeObserver(() => setAsciiBackground($("hero"),state.module)).observe($("hero"));
openModule();

// Los JWT de invitaciones solo viven en la pestaña y se descartan al recargar.
let tokens = null;
let refreshing = null;

export function hasInvitationLogin() {
  return Boolean(tokens);
}

export async function signInForInvitations(username, password) {
  tokens = await request("/api/token/", "POST", {username, password});
}

async function refreshAccess() {
  try {
    const renewed = await request("/api/token/refresh/", "POST", {refresh: tokens.refresh});
    tokens.access = renewed.access;
  } catch (error) {
    tokens = null;
    throw error;
  } finally {
    refreshing = null;
  }
}

async function send(url, method, data, retry = true) {
  const invitation = url.startsWith("/api/invitaciones/");
  const headers = {Accept: "application/json"};
  if (invitation) {
    if (!tokens) throw new Error("Confirma tu contraseña para consultar las invitaciones.");
    headers.Authorization = "Bearer " + tokens.access;
  }
  if (data !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET") {
    headers["X-CSRFToken"] = document.querySelector("[name=csrfmiddlewaretoken]").value;
  }
  const status = document.getElementById("connection");
  let response;
  try {
    response = await fetch(url, {method, headers, credentials:"same-origin", body:JSON.stringify(data)});
  } catch {
    status.textContent = "Sin conexión";
    status.dataset.online = "false";
    throw new Error("No se pudo conectar con la API. Vuelve a intentarlo.");
  }
  status.textContent = "API conectada";
  status.dataset.online = "true";
  if (invitation && response.status === 401 && retry) {
    refreshing ??= refreshAccess();
    await refreshing;
    return send(url, method, data, false);
  }
  if (response.status === 204) return null;
  if (response.ok && response.headers.get("content-type") === "image/png") return response.blob();
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload) {
    if (invitation && response.status === 401) tokens = null;
    const err = new Error(payload?.detail || "La API devolvió un error (" + response.status + ").");
    err.fields = payload;
    err.status = response.status;
    throw err;
  }
  return payload;
}

export function pageRequest(url) {
  return send(url, "GET");
}

// Las listas de selección y la búsqueda de maestros necesitan todo el conjunto autorizado.
export async function request(url, method="GET", data) {
  const first = await send(url, method, data);
  if (!Array.isArray(first?.results)) return first;
  const records = first.results;
  let next = first.next;
  while (next) {
    const page = new URL(next, location.origin);
    const batch = await pageRequest(page.pathname + page.search);
    records.push(...batch.results);
    next = batch.next;
  }
  return first.roles ? {people: records, roles: first.roles} : records;
}

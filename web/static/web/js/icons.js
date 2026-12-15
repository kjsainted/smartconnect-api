// Trazos sobre una cuadrícula de 24 unidades. Las etiquetas accesibles están en los controles.
const paths = {
  people: "M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M16 3.5a4 4 0 0 1 0 7.3m2 3.5a5 5 0 0 1 4 5V21",
  housing: "M3 10 12 3l9 7v10a1 1 0 0 1-1 1h-5v-8H9v8H4a1 1 0 0 1-1-1Z",
  sites: "m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3Zm6-3v15m6-12v15",
  accessPoints: "M3 21h18M6 21V3h12v18m-4-9v1",
  credentials: "M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Zm-2 5h20M6 15h4",
  history: "M3 5v5h5M3 10a9 9 0 1 1 1 7m8-10v5l3 2",
  invitations: "M3 3h6v6H3zm12 0h6v6h-6zM3 15h6v6H3zm12 0h2v2h-2zm6-2v4m-8 4h4m4 0h.1",
  external: "M6 18 18 6M6 6h12v12",
  menu: "M3 6h18M3 12h18M3 18h18",
  code: "m7 7-5 5 5 5M17 7l5 5-5 5m-3-14-4 18",
  settings: "M4 6h6m4 0h6M4 12h1m4 0h11M4 18h10m4 0h2M10 4h4v4h-4zM5 10h4v4H5zm9 6h4v4h-4z",
  logout: "M10 4H4v16h6m5-13 5 5-5 5M8 12h12",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6",
  list: "M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5",
  cards: "M7 4h10v16H7zM3 7v10M21 7v10",
  add: "M12 5v14M5 12h14",
  edit: "M15 5l4 4M4 16 17 3a2 2 0 0 1 3 0l1 1a2 2 0 0 1 0 3L8 20l-5 1Z",
  delete: "M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15m-9 4v7m4-7v7",
  left: "m15 6-6 6 6 6", right: "m9 6 6 6-6 6",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  moon: "M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z",
};

export function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}

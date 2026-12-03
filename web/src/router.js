// Hash router: #/translate (default), #/phrasebook, #/insights, #/evaluation, #/resources.
// Pages are lazy dynamic imports (code splitting): vite.dev/guide/features#dynamic-import
import { h, clear, notice, announce } from "./components/dom.js";

export const routes = {
  translate: { title: "Translate", load: () => import("./pages/translate.js") },
  phrasebook: { title: "Phrasebook", load: () => import("./pages/phrasebook.js") },
  insights: { title: "Insights", load: () => import("./pages/insights.js") },
  evaluation: { title: "Evaluation & How it works", load: () => import("./pages/evaluation.js") },
  resources: { title: "Resources", load: () => import("./pages/resources.js") },
};

let token = 0;
let first = true;

export function currentRoute() {
  const m = /^#\/([a-z]+)/.exec(window.location.hash);
  return m && routes[m[1]] ? m[1] : null;
}

async function render() {
  const name = currentRoute();
  if (!name) {
    window.location.replace("#/translate");
    return;
  }
  const route = routes[name];
  const mine = ++token;
  document.title = `${route.title} · Traveler Translator`;
  for (const a of document.querySelectorAll(".nav-list a")) {
    if (a.getAttribute("href") === `#/${name}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  const view = document.getElementById("view");
  clear(view).append(notice("Loading page…"));
  try {
    const mod = await route.load();
    if (mine !== token) return;
    clear(view);
    await mod.render(view);
  } catch (err) {
    console.error(err);
    if (mine !== token) return;
    clear(view).append(h("h1", {}, route.title), notice(`This page could not be shown: ${err.message}`, "error"));
  }
  if (mine !== token) return;
  // Move focus to the page heading after navigation (not on first load) for keyboard and screen-reader users.
  const heading = view.querySelector("h1");
  if (heading && !first) {
    heading.setAttribute("tabindex", "-1");
    heading.focus({ preventScroll: false });
  }
  if (!first) announce(`${route.title} page`);
  first = false;
}

export function startRouter() {
  window.addEventListener("hashchange", render);
  render();
}

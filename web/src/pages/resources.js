import { h, nextId } from "../components/dom.js";
import { resources } from "../resources.js";

export async function render(root) {
  const total = resources.reduce((n, g) => n + g.items.length, 0);
  const jump = h(
    "ul",
    { class: "chips", style: "list-style:none;padding:0" },
    resources.map((g, i) => h("li", {}, h("a", { href: `#res-${i}`, onclick: (e) => jumpTo(e, `res-${i}`) }, g.group))),
  );
  const list = h(
    "div",
    { testid: "resources-list" },
    resources.map((g, i) => {
      const hid = `res-${i}`;
      return h(
        "section",
        { class: "res-group", "aria-labelledby": hid },
        h("h2", { id: hid, tabindex: "-1" }, g.group),
        h(
          "ul",
          {},
          g.items.map((it) =>
            h(
              "li",
              {},
              h("a", { href: it.url, target: "_blank", rel: "noopener noreferrer", testid: "resource-link" }, it.title),
              it.note ? h("span", { class: "muted" }, ` — ${it.note}`) : null,
            ),
          ),
        ),
      );
    }),
  );
  root.append(
    h("h1", {}, "Resources"),
    h("p", {}, `${total} links to the documentation, code and data this project relies on. They open the external sites in a new tab; this page itself never contacts them.`),
    h("nav", { "aria-label": "Resource groups" }, jump),
    list,
  );
}

function jumpTo(e, id) {
  e.preventDefault(); // the hash is used by the router, so scroll and focus manually
  const el = document.getElementById(id);
  if (el) {
    el.scrollIntoView();
    el.focus();
  }
}

---
name: accessibility-responsive
description: "Accessible, responsive UI: semantic HTML, labels, focus order, aria-live for async results, color contrast, lang attributes for ES/IT/FR text. Use before marking any page done."
metadata:
  roster-code: E4
  owners: [frontend-engineer]
  shared-with: [qa-engineer]
---

# Accessibility and responsive layout (E4)

**Owner (accountable):** `frontend-engineer`
**Shared with (working competence):** `qa-engineer`

- Every input has a <label>; buttons are <button>; headings in order.
- `aria-live="polite"` region for translation results and loading status.
- Set `lang="es"|"it"|"fr"` on translated text so screen readers pronounce it correctly.
- WCAG AA contrast; visible focus; works at 360 px width and 200% zoom.
- QA checks keyboard-only flow in Playwright.
- Reference: `knowledge/frontend-engineer/04-charts-and-a11y.md`

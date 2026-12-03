# Charts and accessibility checklist

**Sources (official docs, retrieved Dec 2026):**
- https://www.w3.org/WAI/WCAG22/quickref/
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Attributes/aria-live
- https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/lang

## Charts
- Horizontal bar charts for phrase counts (labels readable), grouped bars for BLEU per direction, grid table for the confusion matrix.
- Every chart has a title, axis labels and a data-table fallback (`<details>`).
- Bundle any chart library through npm/Vite. No `<script src="https://cdn...">`.
## Accessibility (WCAG 2.2 AA)
- Labels for every control; real `<button>`s; logical heading order; skip link.
- `aria-live="polite"` for translation output and loading status; `aria-busy` during work.
- `lang` attribute on translated text (`lang="es"` etc.).
- Contrast ≥ 4.5:1 for text; visible focus ring; usable at 360 px width and 200% zoom; color is never the only signal (entity highlights also get an underline or label).

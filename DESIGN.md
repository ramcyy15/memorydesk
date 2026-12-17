# Design Notes

The interface follows the supplied reference: a light warm-gray canvas, white rounded cards with generous padding, filled gray inputs, solid black primary buttons, and a single sans-serif typeface. It is intentionally quiet and functional rather than decorative.

## Direction

| Aspect | Choice |
|---|---|
| Canvas | Solid `#f4f4f2` |
| Cards | Solid `#ffffff`, radius 16px, no border, no shadow |
| Filled areas | Solid `#efefec` for inputs, memory items, source items, agent replies, conflict cards |
| Text | Solid `#111111` primary, `#5f5f5b` secondary |
| Controls | Solid `#111111` primary buttons, radius 10px; filled `#efefec` secondary buttons |
| Type | Geist, one sans family, normal tracking |
| Logo | Black line-art desk lamp, book, and brain mark in the navbar and as the favicon; web versions are optimized from `frontend/assets/LOGO.png` |
| Layout | Three white cards on gray: memory sidebar, conversation, sources. Onboarding is two cards side by side. |

## AI slop indicators removed

1. **Tags & pills** — no category badges, citation chips, count pills, or pill-shaped buttons. Citations are plain muted inline text; counts are plain text.
2. **Excessive italics** — no italic styling anywhere.
3. **Instrument Serif** — removed; Geist is the only typeface.
4. **Negative kerning** — all headings use normal tracking.
5. **Over-the-top detailed UI** — removed legend sections, method explanations, similarity scores, source indices, chunk numbers, conversation IDs, and extra meta rows.
6. **Overusing dividers** — no rules or divider lines; spacing and soft filled surfaces group content.
7. **Color shades & opacities** — five solid tokens only; no alpha, no `opacity`, no extra grays.
8. **Containers with borders** — no card, input, button, or conflict borders.
9. **Overly detailed diagrams** — no process diagrams or ASCII diagrams in the UI.
10. **Verbose, redundant text** — short single-line explanations; no marketing copy.
11. **Code breadcrumbs** — sources show a heading and file name only, without `#chunk` fragments.
12. **Section numbering** — removed step numbers from onboarding, sources, and method lists.
13. **Eyebrows** — no small labels above headings.
14. **Dithering** — none.
15. **ASCII images** — none.
16. **Squircles** — standard CSS rounded rectangles (16px cards, 10px controls).
17. **Excessive mono fonts** — monospace removed entirely; numbers use the sans font.
18. **ALL CAPS subtitles** — all text is sentence case.
19. **Gradient backgrounds** — none.
20. **Periods in titles** — titles, headings, and the wordmark have no trailing period.

## Help modal

The product explanation lives in a help modal opened from a `?` button at the end of the navbar. This keeps the onboarding screen focused on a single session card while keeping the explanation one click away from both onboarding and the desk.

Research used:

- **W3C WAI ARIA APG — Dialog (Modal) Pattern**: focus moves into the dialog on open, Tab and Shift+Tab stay inside it, Escape closes it, focus returns to the invoking element on close, and the dialog is labelled by its visible title. Because the content is structured (headings, lists, steps), focus is placed on the title (`tabindex="-1"`) and `aria-describedby` is omitted.
- **MDN `<dialog>` reference**: use native `showModal()` so the browser provides top-layer rendering, an inert background, focus containment, and Escape dismissal; include an explicit close button because light dismiss and Escape are not enough on touch devices. Do not put `tabindex` on the dialog element itself.
- **Nielsen Norman Group — Modal & Nonmodal Dialogs**: modals should never appear unprompted; they are reserved for user-invoked, short, focused content. This modal only opens from the `?` button, has a single purpose, and stays concise.

Applied behavior:

- Native `<dialog>` opened with `showModal()`; the rest of the page is inert and dimmed behind a solid scrim (no opacity).
- Trigger is the last item in the navbar on every screen, with `aria-label="About MemoryDesk"`, `aria-haspopup="dialog"`, and `aria-expanded`.
- Closes via the top-right × button, the bottom Close button, Escape, or clicking outside the dialog.
- Focus starts on the dialog title, stays trapped while open, and returns to the `?` button on close.
- Page scroll is locked while open; the dialog itself scrolls when the viewport is short, so content is never cut off on mobile.
- Content: short intro, three capabilities, a three-step "Try it" list, and the demo-data note.

## Functional states

- **Onboarding**: one centered session card with the email/name form and demo email shortcut.
- **Help**: accessible modal holding the product explanation, capabilities, and Try it steps.
- **Empty conversation**: a short heading and four sample questions as filled rows.
- **Working**: a single muted status line describing the current step.
- **Conflict confirmation**: a filled panel inside the conversation card with two white value tiles (old vs. new), the verbatim quote, a one-line explanation, and two solid buttons. The composer locks with a clear placeholder while a confirmation is open.
- **Failure**: an inverted bar with Dismiss; reply failures keep the message and offer Retry; fact-extraction failures still answer using existing memory with a notice.
- **Mobile**: cards stack with the conversation first, a sticky composer, and full-width conflict buttons. Memory and sources follow below.

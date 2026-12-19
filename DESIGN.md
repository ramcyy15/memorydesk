# Design Notes

The interface is a quiet **black-and-white** workspace with structured depth: a cool gray canvas, crisp white panels with hairline borders and soft shadows, chat bubbles, and a single sans-serif typeface. It stays functional rather than decorative while giving each column clear hierarchy.

## Direction

| Aspect | Choice |
|---|---|
| Canvas | Solid `#f3f4f6` |
| Cards | Solid `#ffffff`, radius 16px, 1px `#e5e7eb` border, soft shadow |
| Tinted surfaces | `#f9fafb` sidebar and message surfaces; `#f3f4f6` for filled areas |
| Memory cards | Full-width white cards with 1px `#e5e7eb` borders inside the tinted left sidebar, so every left and right edge aligns; short facts use a compact inline value row; amber "Needs review" badge for pending changes |
| Text | Solid `#111111` primary, `#6b7280` secondary |
| Controls | Solid `#111111` primary buttons, radius 10px; bordered white send button inside the composer; focus rings on inputs |
| Conversation | Right-aligned black customer bubbles, left-aligned tinted agent bubbles with borders; role and time/status attached to each message; animated skeleton loader while working |
| Sources | Cited sections plus a persistent knowledge-base list; centered icon empty state before the first reply |
| Type | Geist, one sans family, normal tracking |
| Logo | Black line-art desk lamp, book, and brain mark in the navbar and as the favicon; web versions are optimized from `frontend/assets/LOGO.png` |
| Layout | Three structured panels on the cool gray canvas: tinted memory sidebar, white conversation card, white sources card. The navbar shows actions only; the customer email lives in the sidebar. Onboarding is one centered session card. |

## AI slop indicators removed

1. **Tags & pills** — no category badges, citation chips, count pills, or pill-shaped buttons. Citations are plain muted inline text; counts are plain text.
2. **Excessive italics** — no italic styling anywhere.
3. **Instrument Serif** — removed; Geist is the only typeface.
4. **Negative kerning** — all headings use normal tracking.
5. **Over-the-top detailed UI** — removed legend sections, method explanations, similarity scores, source indices, chunk numbers, conversation IDs, and extra meta rows.
6. **Overusing dividers** — no rules or divider lines; spacing and soft filled surfaces group content.
7. **Color shades & opacities** — restrained neutral tokens plus a single amber state for pending memory changes; no gradients or decorative color.
8. **Decorative containers** — borders are limited to hairline structural strokes (`#e5e7eb`) and input focus states; no ornamental frames or nested boxes.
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
- **Working**: a left-aligned skeleton bubble with pulsing dots, skeleton lines, and a status label attached to the conversation.
- **Memory panel**: compact fact cards showing a category icon, capitalized field label, value, subtle quote, confirmed date, and hover/focus edit and delete controls. Add memory opens an inline form; pending memories show an amber "Needs review" badge with Approve and Dismiss.
- **Sources**: centered icon empty state before the first answer, then cited sections; the indexed knowledge-base docs stay visible below.
- **Conflict confirmation**: a filled panel inside the conversation card with two white value tiles (old vs. new), the verbatim quote, a one-line explanation, and two solid buttons. The composer locks with a clear placeholder while a confirmation is open.
- **Failure**: an inverted bar with Dismiss; reply failures keep the message and offer Retry; fact-extraction failures still answer using existing memory with a notice.
- **Mobile**: panels stack with the conversation first, a sticky composer, and full-width conflict buttons. Memory and sources follow below; touch devices keep memory card actions visible.

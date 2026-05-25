# Creating a .pptx with `create_document`

`create_document(file_path, format="pptx", slides=..., title=..., content=...)`

## The `slides` argument (preferred)

A list of slide specs, one dict per slide. Each slide has a `title` and a body given as `bullets` (a list) or `content` (a string):

```
create_document(
  file_path="/q3-readout.pptx",
  format="pptx",
  slides=[
    {"title": "Q3 Results", "bullets": ["Revenue +12% QoQ", "Churn down to 3%", "8 enterprise wins"]},
    {"title": "What Worked", "bullets": ["Enterprise motion", "Faster onboarding"]},
    {"title": "Next Steps", "bullets": ["Hire 2 AEs", "Ship usage dashboard"]},
  ],
  activity="Building the Q3 readout deck",
)
```

Each slide uses a Title + Content layout: the `title` becomes the slide title, and `bullets` become the body lines (first bullet is the first paragraph, the rest follow).

## Single-slide shortcut

If you omit `slides`, one slide is built from `title` + `content`:
```
create_document(file_path="/note.pptx", format="pptx", title="Heads up", content="Launch moved to Friday.", activity="Making a one-slide note")
```

## Structuring a good deck

- Open with a title/summary slide, then details, then next steps.
- One idea per bullet; keep them short and parallel (verb-led phrases).
- A handful of bullets per slide — if a slide needs 10 bullets, split it.

## Limitations

- Titles and bullet text only — **no images, charts, tables, speaker notes, themes, transitions, or custom layouts**.
- No in-place edit: to change a deck, parse it, rebuild the slides, and recreate.
- If the user needs visuals/charts/branding, say those aren't supported by this tool.

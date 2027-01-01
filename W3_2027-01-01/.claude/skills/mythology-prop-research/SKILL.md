---
name: mythology-prop-research
description: Research a game asset from the Ramayana, Mahabharata or ancient India and turn it into a sourced design and animation brief before modelling. Covers props and buildings. Use it whenever the user wants to make, design, animate or choose a prop, weapon, vehicle, vessel, jewel, instrument, game piece, relic, wall, gate, fort, castle, palace or temple in this theme, or asks what something such as the Vajra, Pushpaka Vimana, Kavacha-Kundala or Lanka's walls looked like, even if they only say "make the next prop" or "more mythology assets" and do not ask for research.
---

# Mythology prop research

Produce one brief per prop that a modeller and an animator can build from, where every design choice says what it rests on.

The point is that popular memory of the epics (TV serials, comics, calendar art) differs from the texts, and the text is usually more interesting. The Akshaya Patra is a good example: most retellings say "endless food", while the text has Surya promise food "for five and seven years together". That odd phrase became the prop's design, five petals inside seven. Look for details like that. They are what make a prop feel researched instead of generic gold.

## Workflow

1. **Choose the prop.** If the user named one, use it. Otherwise pick from `references/prop-catalog.md`, which lists candidates with checked passages and what has already been made. For a set, mix game roles (weapon, interactive object, puzzle, set dressing), both epics, and different kinds of movement.
2. **Read the passage itself.** Search first, then open the page. A search summary is a pointer, not a source: summaries drop details and add popular ones. `references/sources.md` lists which sites work, which block automated reading, and known translation errors.
3. **Look for what is not there.** Note popular beliefs the passage does not support. This prevents errors that knowledgeable players will spot, and frees up design room: if the text is silent, the team may invent.
4. **Find physical evidence.** One or two dated objects or reliefs from museums or excavations that show how such a thing was made or shaped. Record the date and place. See `references/visual-language.md` for choosing a period and ornament.
5. **Decide the design.** List each visible choice with a grade (below). Aim for one strong idea that comes from the text, not ten small ones.
6. **Design the movement.** Give every clip a story reason. Ask what the object does in the story, and what it does when nobody touches it. Each moving part needs a pivot that could physically exist.
7. **Check respect and rights** using the section in `references/visual-language.md`. These are objects of living worship for many players.
8. **Write the brief** from `assets/brief-template.md` and run the checker:
   `python3 scripts/check_brief.py <brief.md> [more.md ...]`
9. **Hand over to the build.** `references/pipeline.md` has this project's sizes, budgets, naming, scripts and known pitfalls.

For a building kit, add a **Pieces** table (group, pieces, size) to the brief and grade the grid size like any other decision.

Save briefs in `<collection>/Source/Research/<Prop_Name>.md`.

## Evidence grades

Every row in the design table carries one grade. This lets a director overrule an invention freely while knowing which choices are load-bearing.

| Grade | Meaning | Needs |
|---|---|---|
| **T** | Stated in the epic | Passage and link, opened and read |
| **M** | Shown by a dated object, relief or excavation | Object, date, place and link |
| **L** | Later tradition: Puranas, regional retellings, medieval temples, modern worship | Name the tradition |
| **D** | Our design choice | The reason |

If something could not be confirmed, write it under "Not confirmed" in the brief instead of quietly grading it T. A brief with honest gaps is useful; one with a wrong citation gets the whole set distrusted.

## Citing

- Give the book, section or sarga, and verse if the page shows one, plus the edition. Ganguli's section numbers differ from the Critical Edition, so always name the edition.
- Paraphrase, and quote only the few words the design depends on.
- Two retellings that copy each other are one source.

## Research effort

A single prop usually needs two or three searches and one or two pages read in full. Stop when the brief's tables are filled and the main idea rests on a T or M row. If three attempts do not settle a point, record it as not confirmed and move on.

## Reference files

- `references/sources.md`: where to look and how far to trust it. Read before searching.
- `references/prop-catalog.md`: candidate props with passages and animation ideas. Read when choosing. Update it after making a prop.
- `references/architecture.md`: walls, gates, forts and palaces, with checked passages, real measurements and a modular grid. Read for any building.
- `references/visual-language.md`: periods, ornament, symbols, respect and rights. Read before the design step.
- `references/pipeline.md`: technical specification, animation patterns and build scripts for this project. Read before writing the build and animation tables.

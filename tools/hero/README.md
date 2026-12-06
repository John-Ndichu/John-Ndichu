# Hero generator

Draws `assets/hero.svg`, the animated title sheet at the top of the profile README.

```bash
pip install fonttools Hershey-Fonts
python tools/hero/hero.py            # writes assets/hero.svg
```

Open the `CONFIG` block at the top of `hero.py` to change the name, role, notes, the four layer labels or the
title block. Set `"stamp"` to `None` once you start a job and the stamp disappears.

## How it works

- Every piece of lettering is converted to outlines, so the SVG looks the same on every machine and needs no fonts.
- The name is single-stroke lettering (the Hershey Futura Light font), drawn as polylines that plot themselves.
- The stack is projected from 3D coordinates in `slab_svg()`, with nearer parts painted over farther ones.
- The animation is CSS only and plays once. Each element's resting state is the finished drawing, so if animation
  is blocked, or the visitor prefers reduced motion, the sheet is already complete.

## Credits

- Labels: Barlow Semi Condensed by The Barlow Project Authors, SIL Open Font License 1.1 (`fonts/OFL.txt`).
- Name: Hershey Futura Light, a public domain single-stroke font.

---
name: ui-style-system
description: Use this skill before you add or change a screen, a component, a CSS file, a colour, an icon, a dialog or a tooltip in the UI, and when tools/check_ui_style.py or its hook reports a finding.
---

# UI style system

This skill uses ASD-STE100 Simplified Technical English.
The UI rules of [`AGENTS.md`](../../../AGENTS.md) also apply. They name the components and the
decisions of this repository.
The UI of this repository uses one style system: tokens, shared components and one scale. A new
variant of a control makes the UI less consistent and makes each later change slower. This skill
tells how to make a UI change in the system.

## Where the system is

- The tokens are in `skellycam-ui/src/styles/color.css`. Only the token files define a colour, a ramp value or a
  z-index value.
- The shared components are in `skellycam-ui/src/components/ui-components`.
- The source of the shared style is the FreeMoCap repository. Its `tools/style_copy.py` copies the shared files here and lists them in `skellycam-ui/style-copy.toml`. Do not change a copied style file here.
  Change the source, then copy it again.
- The design notes are in the UI rules of `skellycam-ui/AGENTS.md`.

## Steps

1. Find the parts that you need before you write code.
   - Search `skellycam-ui/src/components/ui-components` for a component that does the job. Search the CSS files for a
     class that does the job.
   - Find a screen that has the same kind of part, and use the same component and the same classes.
2. Use a shared part when one is there.
   - A button, a checkbox, a switch, a select, a dialog, a tooltip or an icon: use the shared
     component or class. Do not write a raw `<button>`, `<select>`, checkbox `<input>`, `<dialog>`,
     `role="dialog"`, `role="switch"` or inline `<svg>` outside `skellycam-ui/src/components/ui-components`.
   - A colour: use a semantic token, for example a text, surface, border or status token. Do not use
     a ramp token such as `--gray-800` outside the token files. Do not write a hex, `rgb()` or
     `hsl()` value.
   - A layer: use a z-index token. Do not write a z-index number.
   - A size: use the steps of the type scale and the corner scale. Do not write a size between two
     steps.
   - A layout: use a utility class or a class in the CSS file of the screen. Do not add
     `style={{...}}` for a fixed value. A value that changes at run time can stay inline.
3. When the shared part does not do the job, extend it.
   - Add a prop or a variant to the shared component. Keep its default the same, so that each
     current caller stays the same.
   - Add the new class or token to the shared files, not to the screen.
   - When the shared style comes from another repository, make the change there first.
   - When a new kind of part is necessary, ask the user before you make it. Tell which shared part
     you examined and why it does not do the job.
4. Keep the disabled state, the focus state and the status colours in the shared component. Dim a
   disabled control by colour. Do not dim it with opacity.
5. Run the check before you commit.
   - Run `uv run python tools/check_ui_style.py` on the files that you changed. Fix each finding.
   - When the check reports a count that is lower than the baseline, run
     `uv run python tools/check_ui_style.py --write-baseline` and commit the new baseline in the
     same commit.
   - Do not raise a count of the baseline to make the check pass. A raised count needs the
     agreement of the user and a decision entry.
6. When a rule of the system is wrong for a real case, tell the user. Do not work around the rule in
   the screen. The fix goes to the shared part, the scale or the check.

## The check

`tools/check_ui_style.py` reads the table `[check_ui_style]` of `kit.toml`. It reports undefined
tokens, literal colours, ramp tokens, raw elements, z-index numbers, inline styles, sizes off the
scale, and a changed style copy. The pre-commit hook runs it on the files of the commit. The agent hook
`tools/ui_style_hook.py` runs it on each UI file that an agent edits (Claude Code reads it from
`.claude/settings.json`; another agent can run the same command after an edit).

The ratchet baseline holds the count of each rule for each file. A file fails when a count goes up.
`undefined-token` and `copy-drift` are always errors.

# AppKit Demo Catalog Additions

Status: implemented and tested. This record lists the kinds added to the AppKit
catalog so that three grip-py-demo applications can be built on it: the main
Grip demo, file compare, and a macOS showcase. It does not change the layout
mounts design, the stack parameters, or the size props.

## How the kinds are built

- Specs live in `_DEMO_KINDS` in `src/pyrolyze_appkit/_proof_manifest.py`. Each
  prop has a one-line `doc` that reaches the generated method docstrings.
- Their props are setterless, like the size props, so core never writes them.
  The engine creates one controller per native object
  (`src/pyrolyze_appkit/native_kinds.py`). The controller configures the
  object once, validates and applies prop changes in a fixed order, reads event
  payloads, and releases what it holds on disposal.
- `native_host` loads the controllers only when a demo kind is first used, so
  importing the host needs no extra AppKit classes.
- Native controls reapply editable value props on update so a handler can
  reject an edit. `code_view` applies `value` only when the rendered prop
  changes, preserving native edits during unrelated updates.
- Prop writes are silent: events raised while the engine writes a native
  object are dropped.
- Families: `containers` (box), `display` (paragraph, progress), `editors`
  (code_view), `choices` (popup, segmented, switch), `values` (slider,
  stepper, level), `pickers` (date_picker, color_well, path_control,
  token_field). The A1 groups keep their shape.
- `button` gains `enabled` (`setEnabled_`/`isEnabled`, a normal setter prop).

Every kind also takes `frame`, the four size props, `on_mount` and
`on_unmount`. Every default below is the value the controller applies when a
prop is omitted.

## Kinds

| Kind | AppKit class | Props (default) | Events (payload) |
| --- | --- | --- | --- |
| `box` | `NSBox` subclass `AppKitBox` | `title` ('') | none. Up to one child in the `views` mount; see Mount Points |
| `paragraph` | `NSTextField` (wrapping label) | `value` (''), `style` ('body'), `alignment` ('left'), `color` (None), `wrap_width` (0) | none |
| `progress` | `NSProgressIndicator` | `value` (None = indeterminate, animated), `max_value` (100), `style` ('bar') | none |
| `popup` | `NSPopUpButton` | `items` (()), `selected` (None), `enabled` (True) | `on_select(str)` |
| `segmented` | `NSSegmentedControl`, select one | `labels` (()), `selected` (None), `enabled` (True) | `on_select(int)` |
| `switch` | `NSSwitch` | `checked` (False), `enabled` (True) | `on_toggle(bool)` |
| `slider` | `NSSlider` | `value` (0), `min_value` (0), `max_value` (100), `circular` (False), `vertical` (False), `tick_marks` (0), `snap` (False), `enabled` (True) | `on_change(float)`, sent continuously |
| `stepper` | `NSStepper` | `value` (0), `min_value` (0), `max_value` (100), `increment` (1), `wraps` (False), `enabled` (True) | `on_change(float)` |
| `level` | `NSLevelIndicator` | `value` (0), `min_value` (0), `max_value` (5), `warning` (None), `critical` (None), `style` ('continuous'), `editable` (False), `tick_marks` (0) | `on_change(float)` when editable |
| `date_picker` | `NSDatePicker` | `value` (None = keep), `style` ('stepper'), `elements` ('datetime'), `enabled` (True) | `on_change(datetime)` (naive local) |
| `color_well` | `NSColorWell` | `color` ('#000000'), `style` ('default'), `enabled` (True) | `on_change(str)` as `#RRGGBB` |
| `path_control` | `NSPathControl` | `path` (''), `style` ('standard'), `enabled` (True) | `on_select(str)`: the clicked component's path |
| `token_field` | `NSTokenField` | `tokens` (()), `placeholder` (''), `enabled` (True) | `on_change(tuple[str, ...])` when editing ends |
| `code_view` | `NSScrollView` holding a monospaced `NSTextView` | `value` (''), `editable` (True), `highlights` (()), `top_line` (None), `font_size` (12) | `on_edit(str)`, `on_scroll(int)`, `on_select_line(int)` |

Choices:

- `paragraph.style`: 'body', 'headline', 'title', 'large_title', 'caption',
  'monospaced', or 'display' (26-point monospaced). `alignment`: 'left',
  'center', or 'right'.
- `progress.style`: 'bar' or 'spinner'.
- `level.style`: 'continuous', 'discrete', 'relevancy', or 'rating'.
- `date_picker.style`: 'stepper', 'textual', or 'graphical' (calendar and
  clock). `elements`: 'date', 'time', or 'datetime'.
- `color_well.style`: 'default', 'minimal', or 'expanded' (macOS 13 or later;
  ignored before that).
- `path_control.style`: 'standard' or 'popup'.

### Code view details

- `value` changes are applied as one undoable replacement of the differing
  middle, so the caret, the selection and the scroll position survive a model
  round trip.
- `highlights` is a tuple of `(first_line, end_line, color)`. Lines are
  zero-based and `end_line` is exclusive. When `first_line == end_line`, a
  2-point marker is drawn at that boundary. Bands span the full width.
  `color` is `#RRGGBB` or `#RRGGBBAA`.
- `top_line` scrolls so that the line is the first visible line. It is applied
  only when the value changes, and the scroll does not raise `on_scroll`.
- `on_scroll` reports the first visible line, only when it changes.
  `on_select_line` reports the caret's line on every selection change,
  including the moves made while typing.

## Mount Points

The catalog has four kinds that take children. Each has one mount point,
`views`, which accepts AppKit views and is the default mount, so a child needs
no `mount()` call. The window's `content` mount (one view, required) belongs to
the host, not to the catalog.

| Kind | Children | Child parameters | Placement |
| --- | --- | --- | --- |
| `view` | 0 or 1 | none | The child keeps its own frame (its `frame` argument). Size props have no effect. |
| `row` | any number | `stretch`, `hugging`, `compression`, `spacing_after`, `visibility` | Arranged leading to trailing, in order, by the `NSStackView`. |
| `column` | any number | same as `row` | Arranged top to bottom, in order. |
| `box` | 0 or 1 | none | Added for the demos. The child goes into the box's content view and is pinned to all four of its edges, so inside a row or column the box takes its size from the child. To hold several views, put a `row` or `column` in the box. |

A second child in `view` or `box` raises `ValueError` ("A1 plain view accepts
one root only"). The `row` and `column` parameters are specified in
`AppKitLayoutMountsDesign.md`. The box's mount has none, so
`mount(mounts.views(stretch=1))` around the box's child fails with core's
"Cannot attach child kind" error. The same mount around the box itself, inside
a row or column, works as for any other child.

Every mount point has a one-line note in `MOUNT_NOTES` in
`src/pyrolyze_appkit/_proof_manifest.py`. The generator prints these notes
under a "Children:" heading in each container's method docstring, and it
refuses to generate when a mount point has no note, so a new container kind
cannot ship with its children undocumented.

## Known gaps

- `top_line` set to its current value again does not scroll. To scroll to the
  same line again, pass None for one render first.
- `code_view` has no line-number gutter, no connector gutter between two
  panes, and no undo-availability event. To undo, an `on_mount` handler can
  keep the scroll view and call `documentView().undoManager().undo()`.
- `token_field` reports only when editing ends (Return, Tab, or focus loss),
  not on each token change.
- `popup` titles must be unique, because AppKit merges equal titles.
- `row`/`column` still have no alignment or edge-inset props. Use an
  `on_mount` handler for `setAlignment_`/`setEdgeInsets_`, as the existing
  prototype demo does.
- An asynchronously updated model can still send `code_view` an older edit
  as a changed value. The file compare demo uses Grip Pyrolyze's
  `BufferedTextInput` to preserve newer drafts through those echoes.

## Tests

`tests/test_catalog_demo_kinds.py` covers each control kind: creation, prop
updates in place, events through the native target, value write-back,
validation, and disposal. `tests/test_catalog_demo_scene.py` covers the code
view, the box (including its one-child limit and its parameterless mount), and a compiled scene where derived state flows through retained
controls. The scene runs in both Transactional and Direct Mode.

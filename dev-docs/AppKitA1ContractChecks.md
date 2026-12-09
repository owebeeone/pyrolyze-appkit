# A1 Contract Checks

Status: role/signature preparation is implemented; independent review of
checkpoint `4fabbeb` returned NO-GO for three failure-path defects. Corrections
and regression checks pass; focused independent scheduling and native failure
re-reviews returned GO. Distribution admission remains pending. A2 has not
started. No public author API,
native editing/composition acceptance, packaged backend, or full catalog is claimed.

Baseline: AppKit scaffold/design `48a0f1e2917354f3326ea0ee0a7b6ec348462ca5`,
core Pyrolyze `858887b340273bca04272105263844636551b202`.
All new probes are private implementation experiments, not an alternate author
library. Source fixtures are compiled by the current compiler; no handwritten
lowered component bodies or shared runtime changes were introduced.

## Environment And Inventory

Python 3.12.12, macOS 26.6.2, arm64, SDK 26.4, PyObjC 12.2.2. Dependencies
were installed into this member's isolated `.venv`, not the live workspace
environment. Core, YIDL/Lifecycle, and Grip sources resolve to this GWZ lane.
Astichi 1.1.3 and frozendict 2.4.7 were used. Pytest is 9.1.1.

`tools/inventory_appkit.py` is an offline SDK-header tool, not an import path.
It rejects unclassified interface declarations and superclass conflicts. It
reproduces 316 public classes, all available, 55 view-family and six window-family
classes; 599 interface declarations include 282 categories and one duplicate
class declaration. The structured output matches `AppKitPublicInventory.json`.
Every class has a classification and reason. All classes outside the curated
milestone are explicitly unsupported, not advertised as mounted definitions.

## Seams Proved

| Contract | Evidence and boundary |
| --- | --- |
| Type and constructor admission | Real PyObjC classes pass Python type checks; unmodified shared engine creates button/view/stack/text targets with default constructors and frame keywords; host uses ordered window initializer keywords |
| Placement adaptation | Backend-local `_apply_child_mount_states` handles stack arrangement and visible detachment; shared identity matching and property application remain in use |
| Author execution | `tests/fixtures/native_form.py` is authored source compiled through `load_transformed_namespace`; control bodies have their own compiler-generated component contexts |
| Main-thread ownership | `MainThreadBoundary` rejects worker evaluation and recursive synchronous mutation; holds notification delivery until the outer render/apply boundary completes |
| Grip ingress | Supported explicit `use_grip` lookup returns a real Drip-backed ref, wrapped before subscribe; worker delivery cannot increment lifecycle subscription revision or enqueue invalidation during a paused attempt; queued main-thread ingress and the serialized flush automatically publish the mounted reader's new value |
| Subscription lifetime | Delivery checks the live subscription generation; cleanup invalidates ingress before unsubscribe, and queued retired notifications cannot mutate or revive the graph |
| Native callback ownership | Engine strongly owns bridge records and native instances; native targets use weak engine references and per-connection tokens, not the generic engine-capturing dispatcher |
| Deferred events | Bridge queues genuine events and resolves latest callback/token at delivery; setter-generated feedback is suppressed by a per-object write guard |
| Reentry and closure | A real native target invoked during placement cannot recursively enter reconciliation; callback requests for update/close settle deterministically with no disposed-node callback |
| Submission completion | Shared admission/close lock, ordered queue and Futures; undispatched work settles on close without another dispatcher tick; late callbacks are inert; posting and apply errors settle explicitly |
| Native apply failure | Fail closed: disconnect and dispose all tracked mounted objects, clear the content root, report the error, and require a successful render/rebuild retry |
| Native dispatch | A worker queues through actual `AppHelper.callAfter`; a pumped native run loop executes the callback on the main thread |

Native application is not atomic rollback. The reactive graph may already have
accepted a candidate when native application fails. Rebuilding an older native
tree with handlers rebound to the candidate would be inconsistent. The chosen
A1 recovery clears that partial native tree; the next successful render builds
from the current accepted runtime result. Native identities are not preserved
across this failure path. No rejected render candidate is deliberately applied.

### Planned Seams (Proved)

The [layout mounts design](AppKitLayoutMountsDesign.md) adds two engine
override points and extends existing ones. The
[layout mounts plan](AppKitLayoutMountsPlan.md) implements them. The
seam-map review, folded into the family's round-1
[Safety review](AppKitLayoutMountsPlan-ReviewSafety.md) at `pyrolyze-appkit`
`b48ee05` and core `988395f`, traced every core call path and proved each row
below. They do not change the proved rows above.

| Seam | Kind | Planned use | Status |
| --- | --- | --- | --- |
| `_resolve_child_mount` | New override; private core method in core `src/pyrolyze/backends/mountable_engine.py` | Validates `views` stack parameter values. The error names the child kind. Relies on every selector-resolution path calling it: `_flatten_native_mount_attachments` and the prepared list in `_try_incremental_mount_children` (both core `src/pyrolyze/backends/mountable_engine.py`), `direct_sync_children` (same file), and Direct create-time resolution (`_resolve_mount_point_for_create` in core `src/pyrolyze/runtime/direct.py`). | Proved by the seam-map review (every resolution path validates before the stack changes; Direct create-time resolution always takes the no-selector branch) |
| `direct_remount_node` | New override; public Direct seam in core `src/pyrolyze/backends/mountable_engine.py` | Defers a remounted child's hugging and compression arrival until after its `on_mount` has run, using a per-node mark set. | Proved by the seam-map review (only caller `_update_native_fiber`; parent sync, container, nested and root remounts and the raising path traced) |
| `_apply_child_mount_states` | Existing override (proved above for placement) | Gains stack values and size constraints, applied after placement. | Extension proved by the seam-map review (all three core callers; arrangement changes outside the override are always followed by the parent's apply) |
| `_apply_mount_props`, `_apply_changed_props` | Existing overrides of core `src/pyrolyze/backends/mountable_engine.py` methods | Gain size-prop validation and records. | Extension proved by the seam-map review (size props have no setter, so core never applies them itself) |
| `dispose`, `dispose_all` | Existing AppKit engine methods in `src/pyrolyze_appkit/native_host.py`; not core methods | Gain deactivation of backend constraints and removal of layout and size records. | Extension proved by the seam-map review (records cleared in `finally`; leftover constraints only on detached views) |

## Manifest And Role Mapping

The experiment uses `_proof_manifest.py` for explicit descriptors, separated
from native bridging and authored fixtures. Proposed author facade signatures
remain an A1 review obligation; private fixture helpers are not public exports.

| Role | Native target | Construction/property/attachment proposal | Proof status |
| --- | --- | --- | --- |
| Window | NSWindow | Host-owned ordered contentRect/styleMask/backing/defer initializer; one content view | Constructed, content root and disposal exercised |
| View | NSView | frame constructor; one native view child in initial scope | Constructor admitted; full root composition remains canonical A2 work |
| Row | NSStackView | frame plus horizontal orientation; ordered NSView children | Private role/signature and horizontal native configuration tested |
| Column | NSStackView | frame plus vertical orientation; ordered NSView children | Canonical compiled form and retained ordering exercised |
| Push button | NSButton | title setter/getter; on_click takes no payload | Native click, latest callback, callback failure and disconnection exercised |
| Toggle | NSButton | switch type, two-state configuration; checked and event payload are bool | Private descriptor/signature, false state, callback and remount checks pass |
| Label | NSTextField | noneditable/nonselectable configuration; string value | Private role/signature and native configuration tested |
| Text entry | NSTextField | value setter/getter; on_edit receives current string | Delegate payload, feedback suppression and stale delivery exercised; composition remains A4 |

No wrapper class per control, new accessor enum, compiler recognition change,
or model extension was necessary for these probes. Supporting bridge class
`_Target` is a PyObjC NSObject, not a new language binding or mounted widget.
The current proof root uses native autoresizing; it creates no constraints to
remove. This is not evidence for future constraint-based placement recovery.

## Commands And Results

From this repository, using its isolated environment:

```sh
.venv/bin/python -m pytest -q
.venv/bin/python tools/inventory_appkit.py
git diff --check
```

Result: 13 passed, no skips or failures. Includes fresh-process ordinary import
without AppKit/objc, six narrow scheduler probes, two subscription ingress probes,
and three real native engine/dispatch probes. Cold import stays native-free.
Inventory equality was separately checked with the standard JSON parser.
No timing speedup claim follows from the test durations.

From core, using this lane's AppKit environment, the shared-engine/mount/import
selection produced 27 passes and one missing-PySide6 dependency failure. Repeating
all three files with the existing prepared core dependency environment and this
lane's `src` first in the import path produced 28 passes. That second run reused
dependencies only; it did not install or modify the live environment. No full
core-suite result is claimed for this documentation/prototype checkpoint.

## Remaining Gates

### Independent Contract Review

The read-only checkpoint review found three blockers, independent of the
unfinished role definitions:

- Failed dispatch of a runtime flush can leave its posted flag set and strand
  subsequent reactive updates. A queue-only recovery test does not prove this
  integration recovers.
- Native cleanup stops at the first exception; a failed teardown can defeat
  fail-closed recovery. Fence callbacks before cleanup, attempt all teardown,
  and contain/report deferred shutdown failures.
- Closing during active work settles pending completions before the active
  submission has a terminal result. Close admission immediately, but preserve
  the specified completion order without requiring another dispatcher tick.

The review also requires an actual queued render, rather than a queued append,
and native application driven by Grip publication before claiming full host
integration. Re-review the corrected contracts before A1 acceptance.

### Correction Evidence

- `flush_poster()` retains a failed dispatch for main-thread retry without
  changing runtime flags. The original failed submission remains observable.
  Real Grip/compiled-reader probes verify subsequent updates and native
  publication recover.
- Cleanup fences all connection tokens before attempting disposal, attempts
  every tracked object, clears accepted/node state, and attempts root clearing
  independently. Failed disconnects keep bridge ownership until cleanup retry.
  Deferred shutdown reports failures rather than unwinding through Cocoa.
- Pending close completions wait for the active queued Future's terminal
  outcome; admission closes immediately. Settlement needs no later native tick.
- `submit_operation()` is an explicit private queued entry for guarded host
  methods. A real queued render changes native controls while recursive
  synchronous mutation remains rejected.
- A compiled Grip reader automatically publishes to native text after
  main-thread flush. Rejected reactive attempts do not publish their candidate.

Combined command from this repository:

```sh
PYTHONPATH=src:../pyrolyze .venv/bin/python -m pytest -q
```

Final result after review corrections: 63 passed, no skips. The additional path supplies core's offline
generation tools, which are not exposed by its editable package mapping.
Without those tools the generator test module can skip; that skipped run is
not generation acceptance. The 28 selected core regression checks also pass.
These results are not a full core-suite or packaged native-backend result.

Scheduling re-review found that cancellation of a retained internal flush could
still strand invalidations. Runtime-owned flush Futures now reject cancellation;
ordinary submissions remain cancellable. The compiled Grip probe attempts
cancellation while that retained Future is genuinely pending. The focused
independent scheduling re-review returned GO with 21 passing checks.

Native re-review found root-count validation and the Grip proof's direct engine
application outside failure cleanup. Both now route through guarded
`publish_committed()`, including root validation. Direct and queued two-root
probes fence rebound handlers; a Grip content-setter fault clears native state
and allows a rebuild. These cases fail with the unprotected publication path
and pass with the correction. The focused native re-review returned GO for
the original findings. Neither focused verdict accepts the full backend.

The eight role definitions now have explicit private signatures and native
configuration checks. Grouped generation remains separate: the existing
generator keys kinds by native class, while several roles share a class. The
backend-local curated emitter now keys definitions by role and reuses existing
grouping, inventory validation, lazy resolution, and import admission. Its
generated authored classmethods remain compiler-owned; no native wrapper
classes or shared compiler/model changes were required. Distribution archive
validation and a stable public facade remain pending.

An unpacked core wheel supports generated-source loading/admission/compiler
execution, but does not include offline `pyrolyze_tools`. Regeneration currently
requires checkout-provided tools. Do not rely on an installed core wheel to
supply a future AppKit build hook. The AppKit source archive does not yet include
the generation CLI; distribution admission remains a separate gate.

Before A2: independently review this seam map and fault probes; fix final
role/property signatures, prove the curated grouped-source generator and build
admission integration, and decide whether optional queued element submission is
exposed publicly. The current Future-based boundary is a tested private mechanism,
not that API decision. Full application-context Grip integration is not claimed
by the explicit lookup-path proof. Editing focus/composition, native lifetime
observation, general replacement recovery, and visible GUI acceptance remain at
their planned gates. No public backend implementation or release is accepted.

This record accompanies the local contract-probe checkpoint; nothing was pushed.
The inherited core `uv.lock` remains untouched. No other lane's source or
configuration was changed. Committing this checkpoint is not A1 acceptance.

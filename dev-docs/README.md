# Developer Documentation

Status: pure-Python scaffold plus private A1 contract experiments. The
[contract check record](AppKitA1ContractChecks.md) documents executable results
and the provisional seam map. Public backend and GUI acceptance remain pending.

The [AppKit native backend plan](AppKitNativeBackendPlan.md) is the controlling
plan for this repository. The [review checkpoint](AppKitNativeBackendPlan-Checkpoint.md)
records design-only acceptance after the dual review loop. The next gate is A1's
native compatibility and thread-isolation proof, not a completed backend.

The scaffold follows Astichi's Hatchling, source-layout, pytest, and editor
configuration conventions, without native build hooks or platform wheel jobs.
The initial package import does not import PyObjC or initialize a native app.

The Cocoa dependency version range and supported Python/macOS combinations are
provisional until the first compatibility proof. No public package publication,
license choice, or CI/release acceptance is claimed by scaffolding.

Before the first release, run the native suite on macOS as described in
[MacOSReleaseRun.md](MacOSReleaseRun.md).

The [layout mounts analysis](AppKitLayoutMounts.md) proposes which AppKit
layout behaviors become `mount(...)` parameters. It is analysis only and does
not authorize implementation.

The [layout mounts design](AppKitLayoutMountsDesign.md) turns that analysis
into a detailed design for the stack parameters and the size props. It is
backend-local; beyond an optional `doc` field on core descriptors (core
`pyrolyze` 0.1.3, an owner amendment) it needs no change to core PyRolyze. It
adds two engine override points, recorded in the A1 seam map. The design was
accepted after a dual review ([checkpoint](AppKitLayoutMountsDesign-Checkpoint.md)).

The [layout mounts family plan](AppKitLayoutMountsPlan.md) phases the
implementation of that design. Phases L0 to L3 are implemented; the
[family checkpoint](AppKitLayoutMountsPlan-Checkpoint.md) records the evidence
and the state of the family's acceptance review.

The [demo catalog additions](AppKitDemoCatalogAdditions.md) record the kinds
added for the grip-py-demo AppKit demos, with their props, events and known gaps.

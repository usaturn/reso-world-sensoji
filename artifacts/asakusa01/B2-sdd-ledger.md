# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-B2/docs/superpowers/plans/2026-10-11-asakusa01-b2-kawato-post.md

Spec: /workspaces/reso-world/.worktrees/asakusa01-B2/docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r3)
Code: /workspaces/reso-world/worlds/asakusa01-B2 (branch si/B2, base main 07f3665). Plan commit 08bf153 (docs/asakusa01-B2).

## Pre-flight scan

| Rows | Produces / consumes | Found |
|---|---|---|
| Task 1 ↔ Task 2 | T1 consumes mass `kawato-post`, collider `col-kawato-post`, `data["parking"]`; T2 produces them | names agree (`plaza.POST_ID`, `f"col-{POST_ID}"`, `parking`) |
| Task 1 ↔ Task 3 | T1 `@register("plaza")` needs `plaza` in BUILD_TARGETS; T3 adds it to SECTORS/_MODULES | agree; T1 tests fail until T3 (plan states it) |
| Task 2 ↔ Task 3 | T2 mass `sector="plaza"` must match T3's SECTORS entry so blockout leaves it out | agree |
| Task 4 ↔ Tasks 1-3 | T4 builds sector `plaza`, manifest over SECTORS | agree; expected [6,7120,8112,5,5] matches the run |
| Task 5 ↔ Task 4 | T5 reports T4 numbers and the review | agree |
| Task 1 self | tests use POST_ID, OWNER, LANTERN_FACING and parts lantern-paper, crest, gable-disc, gable-crest, board-crest, board | all exist in plaza.py |
| Task 2 self | diff only | consistent |
| Task 3 self | expects 97 passed | matches |
| Task 4 self | commands only | consistent |
| Task 5 self | docs/comment | consistent |
| Rubric vs plan | intermediate commits of T1/T2 leave failing tests (plan-stated) | not a rubric defect; noted |

## Rulings

- Ruling: Tasks 1-3 keep the controller's commits e4a7f13..c793e2d (made under the plan's original Native choice before the user invoked SDD) and are not re-dispatched to implementers — the plan text was extracted and shown identical to the commits, so re-implementation buys nothing — cost if wrong: these tasks had no independent implementer; the task review below still gates them.
- Ruling: Tasks 1-3 are reviewed as one unit (combined brief task-1-3-brief.md, one task reviewer on sonnet) — Task 1's tests only pass with Tasks 2-3, and Tasks 2-3 are one-hunk shared-file edits — cost if wrong: a less focused review of each task.
- Ruling: the opus whole-branch review dispatched at 05:27 (diff main...si/B2, read-only) is the final review; findings from it and from the task review go through one fix dispatch and one scoped re-review — cost if wrong: the final review saw the pre-fix diff; the scoped re-review covers the fix diff.
- Ruling: Task 4 (plan commands: build, export, manifest, validate, previews) and Task 5 (report, Issue comment) are run by the controller, as in stages 1-4a — cost if wrong: none to the code; command results are recorded in the report.
- Ruling: only fatal findings enter the fix loop — Critical, and Important that break the world (walk-through, blocked paths, intersections, sunk/floating crests), the build/export/manifest, the tests, or the merge; other Important and all Minor are deferred with a ruling — per the user's standing rule (fix only fatal review findings) and Issue #76 ("致命的な指摘を直す"), which outrank the skill — cost if wrong: a real non-fatal defect reaches the integrator, listed in B2-report.md.
- Ruling: the plan's Status is updated to name Subagent-driven (the user's invocation) — state change only, no re-approval.

## Progress

Task 1-3: implemented (commits e4a7f13..c793e2d, controller); task review pending
Task 4: Steps 1-3 done by the controller before SDD (build/export/validate/previews ok); Step 4 = final review (running)
Task 1-3: review (sonnet): Spec ✅, quality Approved, Critical 0, Important 0
Task 1-3: minor (deferred): lantern bottom 1.905 m above ground vs HEADROOM 1.9 — 5 cm margin; the test catches a larger lantern
Task 1-3: minor (deferred): tests/test_plaza.py `_overlap` duplicates similar helpers in other test files
Task 1-3: complete (commits 07f3665..c793e2d, review clean)
Final review (opus, diff main...si/B2 at c793e2d): Ready with fixes — Critical 1, Minor 5
- F1 Critical: west bargeboard (X -24.83..-24.65, Y 3.75..4.18 at Z 1.17..1.93) cuts into nakamise bldg-outer-w01's AC `in-ac1-3` (X -25.0..-24.70, Y 3.50..4.05, Z 1.17..1.93); the clearance test only compares with layout mass boxes, not neighbours' fittings 30 cm proud of them
- F2 Minor: camera plate floats 2-12 cm off corner post1 (fittings.camera tilts the plate 25°)
- F3 Minor: pent struts end ~3.5 cm below the pent soffit
- F4 Minor: wall-top beam barely shows under the eave soffit (5.7 cm) and rafters cross it
- F5 Minor: collider = mass box, so an invisible wall stands 0.6 m in front of the recessed door
- F6 Minor (integrator): layout.py `"parking": _parking()` and sectors.py lines conflict with si/B1, si/C2
- Ruling: F1 enters the fix (fatal: visible intersection with a neighbour) — shift KAWATO_POST and KAWATO_PARKING 0.3 m east, and strengthen the clearance test to compare with the nakamise and gate parts — cost if wrong: none; the reviewer computed 0 overlaps at +0.2/+0.3 m.
- Ruling: F2 and F3 enter the same fix dispatch — visibly detached geometry, the same class as floating crests in the fatal list — cost if wrong: a slightly larger fix diff.
- Ruling: F4 deferred to stage 7 (looks only; the beam is under the eave by design) — cost if wrong: a beam hardly seen.
- Ruling: F5 deferred — the plan decided the mass box as collider; the door is not enterable; the integrator's walk check will tell — cost if wrong: a visitor feels a wall 0.6 m before the door.
- Ruling: F6 reported to the integrator in B2-report.md (unavoidable shared-line conflicts) — cost if wrong: none.
Final review fix wave: 3 addressed (F1, F2, F3), 0 open; commits c793e2d..25d31db (cd001e9 layout, 25d31db plaza+tests); scoped re-review (sonnet): all findings addressed, new breakage none
Final review: minor (deferred, controller observation): Roof column count depends on the float width (8.0 → 7.999…, round(5.4999)=5 instead of 6) after the shift — the house has 5 tile columns per slope instead of 6 (2,744 → 2,664 triangles); harmless
Task 4: rebuilt after the fix — plaza [6, 7028, 8164, 5 coloured, 5 AO], export ok 8,164, validate ok (issues 0), mesh 126, colliders 67; previews b2-plaza-west, b2-front, b2-lantern (pre-fix), b2-west-gap (bargeboard clear of the AC)

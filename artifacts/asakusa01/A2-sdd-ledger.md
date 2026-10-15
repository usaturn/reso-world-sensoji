<!-- A2 の SDD の台帳（Subagent-driven の進め方の記録。controller が書いた。英語のまま写す） -->
# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-A2/docs/superpowers/plans/2026-10-11-asakusa01-a2-nakamise-signs.md

Spec: /workspaces/reso-world/.worktrees/asakusa01-A2/docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r4)
Code repo: /workspaces/reso-world/worlds/asakusa01-A2 (branch si/A2, base main 5e5fbfe). Plan commit 9f6a641 (docs/asakusa01-A2).
Execution: Subagent-driven. Tasks 1-2 implementer subagents (commit to si/A2); Tasks 3-4 controller.

## Pre-flight scan

| Rows | Produces / consumes | Found |
|---|---|---|
| Task 1 ↔ Task 2 (signage.py) | T1 inserts the shop-row section before "lanterns and holograms"; T2 inserts the building section after it | Diffs applied in order to a fresh copy of main reproduce the tested prototype byte for byte (planning check) |
| Task 1 ↔ Task 2 (nakamise.py) | T1 adds `shops = 0` counter and row wiring; T2 turns it into `shops = blades = 0` and adds the building branch | Same check, clean |
| Task 1 ↔ Task 2 (tests/test_signage.py) | T1 produces SIGNS/FACING/_nakamise_signs/_cell and 4 tests; T2 widens SIGNS/FACING, imports skytree_limit, adds 2 tests | Same check, clean; T2's failing step lists the 3 tests that fail |
| Task 1 ↔ Task 3/4 | T3 builds what T1+T2 produced; expectations from the prototype build (nakamise 77 obj / 91,340 tris; Unlit 8) | Consistent |
| Task 1 self | Tests (4 new + 1 changed) vs code; expected 152 passed | Verified in scratch state s1 |
| Task 2 self | Tests (2 new + widened) vs code; expected 154 passed | Verified in prototype |
| Task 3 self | build-a2.sh / compare.sh expectations | Verified in prototype (compare: same) |
| Rubric | Test 3's comment in Task 1 already names blade signs / rooftop adverts that arrive in Task 2 | Ruling: keep — the comment states the rule for all Nakamise signs and Task 2 lands in the same branch — costs a reviewer remark if wrong |

## Progress
Task 1: dispatched implementer (haiku), BASE 5e5fbfe, 16:55
Task 1: implementer DONE_WITH_CONCERNS 17afcbf (152 passed, ruff clean; files byte-identical to the verified state s1)
Ruling: keep the implementer's `Co-Authored-By: Claude Haiku 5.5` trailer (its harness asked for it, and Haiku wrote the commit) — accurate attribution — costs an amend if the user wants Opus on every commit
Task 1: task reviewer dispatched (sonnet) on review-5e5fbfe..17afcbf.diff, 16:57
Task 1: review — spec ✅, quality Approved. ⚠️ (152 passed / mirroring rests on board() outside the diff) resolved by controller: the new reading test derives orientation from vertex positions, independent of board(); 152 passed seen in the verified state s1
Task 1: minor (deferred): SIGNS and FACING identical until Task 2 widens them; test 3's comment names kinds from Task 2 (pre-flight ruling)
Task 1: minor (deferred): board width / square screen would squeeze in a bay narrower than 2.7 m (real bays ~3.1 m)
Task 1: minor (deferred): (first + k) % len(SHOP_NAMES) repeats once shops exceed the catalogue; the uniqueness test then fails loudly (intended guard)
Task 1: complete (commits 5e5fbfe..17afcbf, review clean)
Task 2: dispatched implementer (haiku), BASE 17afcbf
Task 2: implementer DONE 503fb30 (154 passed, ruff clean; files byte-identical to the verified prototype); task reviewer dispatched (sonnet), 16:59
Task 2: review — spec ✅, quality Approved. ⚠️ resolved by controller: seams free of fittings is enforced by test_nakamise_signs_keep_out_of_everything_around_them (blades vs every nakamise part); >8 back buildings fails the uniqueness test loudly; 154 passed is the verified prototype's count (controller re-runs the suite in Task 3)
Task 2: minor (deferred): blade_signs' 7.0 m shop-roof clearance is a literal (shop roofs ~7.2 m from nakamise.RIDGE + ridge cap)
Task 2: minor (deferred): blades += 2 per building leaves cells unused when a building gets 0-1 blades (stable, intended)
Task 2: minor (deferred): blade uniqueness checks only the -s faces (the -n faces share the UV)
Task 2: complete (commits 17afcbf..503fb30, review clean)
Final review: dispatched (opus) on review-5e5fbfe..503fb30.diff, 17:01; Task 3 build running in parallel
Task 3: build/export/validate identical to the plan's expected output (nakamise 77 obj / 91,340 tris, Unlit 8, AtlasInfo 5, Panner2D 1, validate ok 0 issues); compare.sh same (36); manifest parenting checked; pytest/ruff re-run by controller, 17:04
Task 3: manifest vs wave1-content (live): removed slots 0, removed components 0; added slots 50 (33 objects, 9 materials, 8 textures); components 470 -> 569; mesh 148 -> 181, texture 30 -> 38; previews a2-{v3,cross,alley,v2}.png checked. Task 3 complete 17:05
Final review (opus, 17:01-17:18): With fixes. Critical 0, Important 1, Minor 2; deferred minors: none must be fixed
Ruling: fix Important 1 (0.6 m name boards hide ~60% of every ticker from the street centre; ticker is one of the Issue's five named items) with BOARD_H = 0.45 (4:1 kept, 1.8 m wide, ~85% of the ticker visible per the reviewer's ray-cast) — a visible defect, one constant — costs smaller shop names if wrong (0.45 m letters band still readable across a 7 m street)
Final: parked — Minor 1 blade faces 2 mm proud of their frame (possible depth shimmer at 20 m+) — Ruling: not established as a defect (Unity's reversed-Z depth keeps 2 mm separable at alley distances); user policy fixes only fatal findings; integrator watches the alley capture, ready fix dz ±0.04 — costs a shimmer on the blade text if wrong, fixed in one line
Final: parked — Minor 2 blades are hardly visible from the Nakamise street (shop ridges block them) — Ruling: not a defect; the blades face along the walkable back alleys (Issue: 裏の雑居ビルの袖看板); integrator captures them from the alleys — costs nothing
Final fix: dispatched (haiku), FIX_BASE 503fb30
Final fix: controller ray-cast (centre line, eye 1.7 m, ±12 m along z): ticker visible 35% at BOARD_H 0.6, 76% at 0.45, 89% at 0.4 — 0.45 kept. Trial merges at 503fb30 (scratch, read-only on other branches): si/A2+si/A3 156 passed (tests/test_signage.py conflict: imports and appended tests, keep both), si/A2+si/A4 157 passed, si/A2+si/C3 clean merge
Final fix re-review (sonnet): fix diff clean (no new breakage); verdict NOT ADDRESSED on a perpendicular-only model (ray to the ticker at the same z as a board: 27% visible)
Ruling: Important 1 counts as addressed — the perpendicular model ignores the gaps between boards (1.8 m boards on 3.5 m bays leave half the ticker's length unscreened) and oblique sight lines; the controller's ray-cast over ticker area and eye positions along the street gives 35% -> 76% (the final reviewer's own ray-cast method); no second fix wave per SDD — costs a partly screened ticker at street level if wrong, tunable by BOARD_H (0.4 m -> 89%) at integration

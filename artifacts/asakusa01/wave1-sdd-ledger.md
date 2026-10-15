# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-11-asakusa01-wave1-integration.md

Plan commit: abd401e (docs/asakusa01-nova-asakusa). Spec: docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r3). Code repo: /workspaces/reso-world/worlds/asakusa01 (local git, main 07f3665 at start). Started 2026-10-11 15:35 JST.
Child issue texts: issues/<n>.md in this workspace (snapshot 15:20 JST).

## Pre-flight scan

| Pair / task | Produces vs consumes | Found |
|---|---|---|
| A0 ↔ B1/B2/C2 | A0 build.py seeds by name (wear_seed); new sectors built after merge use it | no conflict; colours of new objects differ from child builds (not tested) |
| A0 ↔ C2 | A0 moves overhead cable bundles; C2 drone clearance test checks overhead | C2 reviewer's 3-way trial with A0 passed (141) — recheck at Task 7 pytest |
| A1 ↔ B1 | materials.py MATERIALS: A1 after bldg_shutter, B1 at end | merge-tree: clean |
| A1 ↔ C1 | materials.py same spot (after bldg_shutter) | expected conflict at Task 6, keep both |
| A1 ↔ C2 | pipeline.py build_world_manifest calls; tests/test_pipeline.py | expected conflict at Task 7, keep both |
| A1 → all sectors | signs textures required before any sector build | Task 2 adds AGENTS.md step; Task 8 bakes signs |
| B1 ↔ B2 | layout.py build_layout return dict; sectors.py SECTORS/_MODULES tail | merge-tree: conflict in layout.py, sectors.py (Task 4) |
| B1 ↔ B2 walk tests | B2 adds col-kawato-post; B1 test_fair walk fill duplicates test_layout | recheck at Task 4 pytest |
| B1/B2 ↔ C1 | layout.py masses / build_layout / validate_layout backdrop section | C1 reviewer's trial merge passed 135; recheck Task 6 |
| B3 | no shared files | clean |
| C1 ↔ C2 | traffic tests check clearance & budget with backdrop | recheck Task 7 |
| Each task text | merge + pytest count + review focus; counts 93/106/111/119/119/136/148 additive from child reports | consistent |

Ruling: merges and trivial conflict resolution (keep both sides) are done by the controller; each merge diff is reviewed by a fresh sonnet task reviewer; fatal findings go to a fix subagent on main — Why: merges are mechanical and the child sessions are finished; the user asked for SDD-form review of the merged diffs — Cost if wrong: a resolution mistake reaches review instead of being caught by an implementer's self-review.
Ruling: report file per merge task is written by the controller (merge log: commands, conflicts, resolution, pytest/ruff output) — Why: no implementer subagent — Cost if wrong: reviewer sees controller's claims; it verifies them against the diff anyway.
Ruling: C1 (#79) and C2 (#80) stay open after wave 1 (comment only); A0/A1/B1/B2/B3 close after the live apply — Why: their later waves are tracked in the same issues — Cost if wrong: two issues the user expected closed stay open.

## Tasks
Ruling: task reviews run in the background while the next merge proceeds; reviewers read files at the reviewed commit via git show — Why: reviews are read-only and wall-clock dominates — Cost if wrong: a fatal finding is fixed on a later main (one extra fix commit).
Task 1: minor (deferred): lights.py ~40 bare ValueError when every bay closed (fixed seeds never hit it)
Task 1: minor (deferred): tests/test_vcolor.py ~52 reversed-order assert trivially true
Task 1: complete (commits 07f3665..05c22ed, review clean)
Task 2: minor (deferred): controller report claim "uv sync implicit" unverified (no impact)
Task 2: complete (commits 05c22ed..50fd8d2, review clean)
Task 3: minor (deferred): test_fair.py WALKABLE/flood fill duplicates test_layout.py; fixed walk sample coordinates (known in B1 report)
Task 3: complete (commits 50fd8d2..e4b5b7c, review clean)
Task 4: complete (commits e4b5b7c..66737cf, review clean)
Task 5: minor (deferred): assets/meshy/tools/process.sh, process_all.sh default WS to an absolute path (MESHY_WS overrides)
Task 5: minor (deferred): K-19 only in B3-report.md (not README/meshy-log)
Task 5: complete (commits 66737cf..8d4073a, review clean)
Task 6: minor (deferred): surfaces.py three blank lines before far-scenery block; skytree_limit next() without default (pre-existing)
Task 6: complete (commits 8d4073a..041bb87, review clean)
Task 7: minor (deferred): no test runs real traffic_drivers() with unlit_materials together (targets disjoint)
Task 7: complete (commits 041bb87..c295dde, review clean)
Task 8: complete (offline build: 148 objects, 301,466 tris, mesh 148, texture 30, colliders 77, lights 11, Spinner 4, Wiggler 8, validate ok; log artifacts/asakusa01/wave1-build.log)
Task 9: pretouch diff with stage4a-content: 0 changes (779 no-ops) — world is still stage 4a
Task 9: diff creates 300 / updates 9 / deletes 1 (slot provider_mat_material_Asakusa01_slum_0f4f5a32 = Reso_386F, 1 PBS_Metallic, no children, unreferenced) — matches C1's prediction; creates/updates match A0/B1/B2/C1/C2 expectations
Task 9: apply --prune: slots created 64 / updated 2 / deleted 1, components added 100 / updated 103, assets imported 136; re-apply all 0; diff 0 (981 no-ops); resoloop test ok (13)
Task 9: complete (live ws://localhost:65098/, owner root Reso_381E)
Task 10: drivers live: Spinner skylane-tree-low _speed (0,16,0), yaw +15..17 deg/s (bearing increases: +Z->+X, nose-first as C2 assumed); Wiggler drone-01 _offset unit quat, _magnitude (8,25,8), drone yaw ~19 deg swaying
Task 10: captures 16/16 ok (qa/wave1-*.jpg, mean luma 58-100, none black). Seen: V1 drones before Kaminarimon; V2/V3/V4 street LEDs, lanterns, drones; V5 & fair-north stalls with LED lines/lanterns, tarp not floating; plaza-west/front crest readable, red LED, cyan scanner, gap to outer building clear; V6 slum + neon + ring lanes; V7 Tokyo Tower gap; alley brackets separate; skytree-tele airbus rings visible.
Ruling: skylane-ring-in passing in front of the Sky Tree in V2 is accepted — Why: it is moving traffic (transient), the V2 wedge rule targets static boxes — Cost if wrong: stage 7 (D) moves the ring lane radius/height.
Ruling: airbuses around the Sky Tree are dots at V2's standard FOV (C2 Important 1) — left for stage 7 (D) with the capture skytree-tele as reference — Cost if wrong: one more traffic tweak later.
Task 10: complete
Final review (opus, 15:50-16:06): With fixes (no code). I-1 Task 10 rulings not in Spec r4/report; I-2 no wave-1 content copy, no save record; m-1 B2 parking contains viewpoint (-20,eye,-5) (B4 hazard); m-2 Spec status line lacks r4; m-3 signage.py/signs.py catalogs become de facto shared files.
Ruling: the final-review fixes are records only (Spec r4 lines + status, project AGENTS.md shared-file rule, wave1-report, wave1-content copy, save request) and Task 11 is controller-owned, so the controller writes them and a scoped sonnet re-review checks the fix diff — Why: no code changes; a fix subagent would only re-read the same records — Cost if wrong: record wording slips past review.
Ruling: m-1 is not fixed on main now; it goes to B4 (#78) as a hand-over note — Why: it only bites when B4 turns the car into a layout mass, and the viewpoint move belongs with that change — Cost if wrong: B4 hits an explicit validate error and fixes layout.py itself.
Ruling: A0/A1/B1/B2/B3 are closed after the live apply and captures; B1/B2 walk checks are requested from the user together with the world save, and walk problems go to stage 7 (#82) — Why: the user's instruction closes child issues once wave 1 is on the live world, and walking needs the user — Cost if wrong: a walk problem is tracked in #82 instead of the closed child issue.
Final fix re-review (sonnet): I-1 ADDRESSED, I-2 ADDRESSED (save pending the user), m-1 DEFERRED-WITH-RULING (add a line to #78), m-2 ADDRESSED, m-3 ADDRESSED; new minors N-1 (Spec status split), N-2 (which file to diff), N-3 (save record slot) fixed by the controller (Spec 4th r4 commit, wave1-report.md) without another loop — the final wave allows one re-review only.

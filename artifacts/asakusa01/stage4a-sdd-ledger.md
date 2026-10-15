# SDD ledger — plan: docs/superpowers/plans/2026-10-11-asakusa01-stage4a-overhead-fittings.md

Spec: r3 (approved). Plan committed 3d5cb56; approved under the user's standing instructions (推奨案で最後まで / 確認なし).
Code root: /workspaces/reso-world/worlds/asakusa01 (untracked). Prototype verified: base (78) -> s1 (79) -> s2 (84) -> work (87); plan blocks reproduce work exactly (fromplan == work).

## Preflight
| Pair / task | Finding |
|---|---|
| T1-T3 | both touch nakamise.py (T1 downspouts in building(), T3 LED children in nakamise_assemblies) and test_sectors.py (T1 drops blockout, T3 adds overhead) — sequential hunks, chain verified |
| T2-T3 | T3 consumes fittings.* and materials from T2 — consistent |
| T1 self | RED = 1 failure (downspout test), GREEN 79; dirt band has no test (texture look, Task 6 capture) |
| T2 self | RED = collection error (fittings/lights), GREEN 84 |
| T3 self | RED = collection error (overhead), GREEN 87 |
| T4 | controller tool run: textures re-baked (facade dirt), 7 sector builds, exports, manifest |
| T5-T7 | live/controller |
Ruling: snapshot-diff reviews; implementers haiku (complete verified code), task reviewer sonnet; Task 4 run by the controller — cost if wrong: extra fix rounds
Ruling: no walk check (colliders unchanged; overhead clearance tested); world save at the end of the issue run — cost if wrong: an unsaved world until the user saves

## Progress
Task 1: implemented (matches prototype s1 exactly; 79 passed; ruff ok)
Task 1: review — Spec ✅, quality approved; minors parked: the downspout test would pass with no downspouts (20 exist), a picked span without a seam gets no downspout (by design), five buildings have no lip on the top slab line (stage 3 behaviour)
Task 1: complete (no fix round)
Task 2: implemented (matches prototype s2 exactly; 84 passed; ruff ok)
Task 2: review — Spec ✅, quality changes requested: Important I-1 the eave-LED test measured the eave line's span, never the LED's (fix round 1, resumed implementer). Minors parked (5)
Task 2: fix round 1/5 dispatched (LED extent assert); prototypes s4/s2, s4/work, s5 updated to match
Task 2: fix round 1 done — the project matches the updated prototype s2 exactly; 84 passed
Ruling: the one-line test assertion of fix round 1 is re-reviewed by the controller (identical to the reviewer's suggested fix, verified against the prototype) instead of a re-review subagent — cost if wrong: a weak assert stays
Task 2: complete (after fix round 1)
Task 3: implemented (matches prototype work exactly; 87 passed; ruff ok)
Task 3: review — Spec ✅, quality changes requested: I-1 five alley cables pass through the shop rows' back roof overhangs (eaves reach |x| 9.1 at ~5.0 m); I-2 the wall test only checks layout boxes, so it misses roofs and facade parts. Minors: M-1 lantern wires stop 9 cm short of the eave beams; M-2 the pillar cables pass through the gate's wall/screen panels each turn; M-3 cable ends hit windows/ACs/lips on the back buildings; M-4 brackets placed along the cable direction, not the wall normal; M-5 no change
Ruling: fix round 1 takes I-1, I-2 and M-1..M-4 (all in overhead/fittings/gate, prototype-verified: 89 passed; the two new tests fail on the current code) — street cables anchor on window-column centres between a window top and the next lip, alley cables below the shop eaves and the first slab, lantern wires end 5 cm into the eave beams, pillar cables swing over the open side only, brackets on the wall normal; nakamise.window_columns factored out (no behaviour change) — cost if wrong: one more fix round
Task 3: fix round 1 applied (project matches the prototype; 89 passed; ruff ok)
Task 3: re-review of fix round 1 — I-1, I-2, M-1, M-2, M-4 addressed; M-3 partial; NEW Critical C-1: street cables went 8 -> 0 (the anchor band started at 9.5 m but every pair's top is 10.4-10.6 m, so the band list was empty); m-1 zb drew a new random number per candidate
Ruling: fix round 2 = band from 9.0 m (second storey, 9.2 m) under top - 0.8, sag 0.8-1.4 (lowest point 7.59 m mid-street; the parts test proves the bundles clear the shop roofs), one draw for zb's target, and a presence test (every facing pair gets street cables, every row alley cables — fails on the round-1 code) — cost if wrong: one more round
Task 3: fix round 2 applied (project matches the prototype; 90 passed; ruff ok)
Task 3: re-review of fix round 2 — C-1 and m-1 addressed; new Important: the presence test counted ">= pairs" (4) while 8 exist, so missing pairs could pass; Minor: names only
Ruling: fix round 3 = per-pair / per-row presence check by the bundles' bracket positions (fails on the round-1 bug) — cost if wrong: none (test only)
Task 3: fix round 3 applied (project matches the prototype; 90 passed)
Ruling: round 3 (test only) re-reviewed by the controller: per-pair/per-row check verified to fail on the round-1 bug and to pass now — cost if wrong: a weak test
Task 3: complete (after fix round 3)
Task 4: complete (controller; rebuilt after fix round 2 — overhead now 36 objects, 36,616 triangles; gate 15,526 after the pillar-cable change; validate ok; mesh 120, texture 18, Light 11; deviations from the plan's expected numbers recorded for the report)
Task 5: complete (controller; diff creates 305 / updates 3 (provider slots of bldg_metal, bldg_glass, neon_red relocate to riverside, which now uses them first) / deletes 0; apply ok; re-apply 0; deletes-only 0; test ok)
Task 6: complete (captures 10/10; LED lines visible in daylight, lanterns, shop lights, Kaminarimon cables)
Final review (opus): Ready — 0 Critical / 0 Important / 8 Minor (full text copied to the project as artifacts/asakusa01/stage4a-final-review.md)
Ruling: M-1 (shop lights behind shutters), M-2 (vertex-colour seed from the assembly order), M-3 (overhead clearance test granularity) and M-4 (duplicate cable anchors) become the first task of stage 4b; M-5, M-6, M-7 stage 7; M-8 written into the stage4a report's hand-over — cost if wrong: the minors stay live until 4b is applied
ALL TASKS COMPLETE — stage 4a report written (artifacts/asakusa01/stage4a-report.md). Session stopped here at the user's request (2026-10-11 04:3x)

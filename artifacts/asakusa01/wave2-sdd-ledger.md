# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-11-asakusa01-wave2-integration.md

Plan commit: ffa6fcd (approved e42a21d, docs/asakusa01-nova-asakusa). Spec: docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r4 approved). Code repo: /workspaces/reso-world/worlds/asakusa01 (local git, main 5e5fbfe at start). Started 2026-10-11 17:49 JST.
Child issue sources: completion reports + integrator notes on #72 #73 #74 #79 #81 (read 17:45 JST). Heads: A2 c2ce31e, A3 b51e297, A4 300a528, C3 8f83238, C1 c279d1b (all based on 5e5fbfe, worktrees clean).

## Pre-flight scan

| Pair / task | Produces vs consumes | Found |
|---|---|---|
| A2 ↔ A3 | tests/test_signage.py imports, constants, tail tests | expected conflict at Task 2; both children give the same resolution (keep both, single import block) |
| A3 ↔ A4 | signs.py `from ...signage import` line; textures() additions | expected conflict at Task 3 (import line only); one import statement or ruff F811 |
| A4 ↔ C3 | materials.py MATERIALS tail | expected conflict at Task 4, keep all three entries |
| A3/A4/C3 ↔ C1 | signs.textures(): C1 changes the return to `out | far_ads.textures()` | children report auto-merge; C1 lines must stay last (Task 5) |
| A3 ↔ A4 geometry | nakamise-holo box (Z 19.8, y 5.9-7.1) vs holo-garland-01 wire (Z 19.86) | A4 avoided the box; A3 test_floating_holograms_touch_nothing checks all sectors -> recheck at Task 3 pytest |
| A2 ↔ A4 geometry | nakamise-*-ticker vs garland wire end (2 cm bbox gap) | A2/A4 trial merge 157 passed; recheck Task 3 |
| C1 ↔ all | giant-advert visibility test uses every sector's part bboxes (except traffic) | children's 5-way trial 168 passed; recheck Task 5 |
| A3 ↔ layout | layout.py PLAZA_GUIDE + mass plaza-guide-stand (gate sector builds it) | only A3 touches layout; B4 hand-over noted |
| Build (Task 6) | signs must be baked after all merges (A3/A4/C3/C1 add textures; missing -> FileNotFoundError) | Task 6 bakes surfaces + signs first |
| Each task text | merge + pytest count + review focus; counts 154/156/159/165/168 additive from child reports (148+6, +2, +3, +6, +3) | consistent |
| Task 6 totals | objects 205 = 148+33+6+8+10; tris 317,614 = sum of per-sector values | arithmetic checked |

Ruling: merges and conflict resolution (keep both sides) are done by the controller; each merge diff is reviewed by a fresh sonnet task reviewer in the background; fatal findings go to a fix subagent on main — Why: same as wave 1; child sessions are finished; merges are mechanical — Cost if wrong: a resolution slip reaches review instead of an implementer self-review.
Ruling: the per-merge report file is written by the controller (merge log: commands, conflicts, resolution, pytest/ruff output) — Why: no implementer subagent — Cost if wrong: the reviewer verifies the claims against the diff anyway.
Ruling: only the 7 changed sectors are rebuilt; precinct/fair/plaza/traffic keep their wave-1 exports — Why: A2 observed tangent jitter on rebuild (2-3 vertices) that would re-import unchanged meshes; #69 step 4 says "変わったセクタをビルド" — Cost if wrong: an unchanged sector silently depends on a shared-file change; the live diff/test would show it and those sectors get rebuilt.
Ruling: all five wave-2 issues (#72 #73 #74 #79 #81) close after the live apply and captures — Why: wave 2 is the last wave of each — Cost if wrong: an issue the user expected open is closed (reopenable).

## Tasks
Ruling: task reviews run in the background while the next merge proceeds — Why: reviews are read-only and wall-clock dominates (same as wave 1) — Cost if wrong: a fatal finding is fixed on a later main (one extra fix commit).
Task 1: minor (deferred): signage.py function-local import (circular-import avoidance, commented)
Task 1: minor (deferred): live counts (nakamise 77 obj / 91,340 tris) not pinned by tests — checked in Task 6/7
Task 1: ⚠️ pytest 154 / ruff — resolved: controller ran them (154 passed, ruff ok); live expectations go to Task 7
Task 1: complete (commits 5e5fbfe..6f39659, review clean)
Task 2: ⚠️ live counts (+15 slots, +23 components, +10 assets; gate 10/15,978) — checked in Task 6/7
Task 2: complete (commits 6f39659..cac68f9, review clean)
Task 3: ⚠️ live counts (+10 slots, +19 components, +9 assets; overhead 44/48,112) — checked in Task 6/7
Task 3: complete (commits cac68f9..be88b58, review clean)
Task 4: ⚠️ live counts (+14 slots, +30 components, +12 assets; riverside 16/2,644) — checked in Task 6/7
Task 4: complete (commits be88b58..496dec0, review clean)
Task 5: minor (deferred): commit f9dd91b message says "11 far towers" (final is 10 after d59c6c4) — history only
Task 5: minor (deferred): tests/test_backdrop.py Pillow subprocess imports SECTORS without using it
Task 5: minor (deferred): test_giant_adverts_hang... ADS name check copies the ADS list (also checks the placed objects exist)
Task 5: ⚠️ live counts (+12 slots, +30 components, 6 textures; backdrop 14/19,004) — checked in Task 6/7
Task 5: complete (commits 496dec0..7480e90, review clean)
Task 6: build 7 sectors 17:57-17:59 (log artifacts/asakusa01/wave2-build.log, EXIT=0): riverside 16/2,644, backdrop 14/19,004, gate 10/15,978, hozomon 7/32,246, hondo 6/37,066, nakamise 77/91,340, overhead 44/48,112 (all match child reports); signs 21, textures 30; validate ok issues 0; mesh 205, texture 51, BoxCollider 78, Light 11, UnlitMaterial 21, Panner2D 4, AtlasInfo/UVAtlasAnimator/TimeIntDriver 13 each, Spinner 4, Wiggler 8 (all as planned)
Task 6: offline compare vs wave1-content: slots +101 (=50+15+10+14+12), components +201 (=99+23+19+30+30), assets +78 (=41+10+9+12+6), removed 0; changed components 2 (backdrop-ring-a/b MeshRenderer, C1); root limits/assets lists
Task 6: finding — 3 shared material providers (crane, far_plant, led) move from sector-backdrop/backdrop-blender_providers to sector-riverside/blender_providers, because C3's ship/buoys now use them and pipeline dedups shared providers into the first sector that uses them (riverside)
Ruling: accept the 3 provider re-parents (expected live: slot updates of parent, not deletes); if the live diff shows them as delete+create instead, inspect before any prune — Why: material component identity is kept and renderers reference by key; C3's claim "no changes to existing" missed this — Cost if wrong: 3 materials re-created in the live world (renderers re-bound; visible only as a brief reload).
Task 6: complete
Task 7: live ws://localhost:65098/ (session アサクサ01, same as wave 1); resoloop 0.1.0-preview.17.fork.20261009.g84c7932; doctor ok (flux-sdk/managed-data/log warnings as before)
Task 7: pretouch diff with wave1-content: 0 changes (981 no-ops) — world is still wave 1
Task 7: diff wave 2: create 401 (slots 101, components 201, assets 99), update 2 (MeshRenderer backdrop-ring-a/b: Mesh, Materials), relocate 3 (providers crane/far_plant/led -> riverside, stable keys), delete 0
Task 7: asset creates 99 = 78 new + 21 re-imports: nakamise 16 (A2 AO, as predicted), backdrop-ring-a/b 2 (C1), kaminarimon-lantern & hondo-lantern (vertex colour only: AO under A3's bands, 276/1893 and 348/1897 verts), kaminarimon (27 colour + 1 tangent) — A3's "no change to existing" counted components only
Task 7: apply (no --prune; deletes 0): slots created 101 / updated 3 (relocations) / deleted 0, components added 201 / updated 23 (21 mesh re-imports + 2 renderers) / deleted 0, assets imported 99
Task 7: inspect (first-time components): ticker Panner2D _speed (0.04,0) _repeat (1,1) _target = TextureOffset field Reso_1EC8E (value moved 0.368 -> 0.978); ad_square_1 Grid (4,2) frames 8 Scale 0.333 Repeat 8; holo_text Additive/ZWrite Off/Front; band_kaminarimon Opaque Panner (0.03,0); holo_garland Additive/ZWrite Off Panner (0,0.05); ad_river_wide Grid (2,4) frames 8 Scale 0.222 (4.5 s); far_ad_tall_3 Grid (4,2) Scale 0.333 — all as expected; Frame values 4/5/7 (animating)
Task 7: re-apply all 0; diff afterwards 0 (1361 no-ops); resoloop test ok 13/13
Task 7: complete
Task 8: captures 20/20 ok (qa/wave2-*.jpg, mean luma 55-96, none black); observations in artifacts/asakusa01/wave2-live-results.md. No obvious defect (no mirrored text, nothing black, scroll/frames animating by value). Note for stage 7: a garland streamer hangs in front of the Sky Tree's lower shaft in V2 (additive, tower shows through)
Task 8: complete
Final review (opus, 18:08-18:19): With fixes (no code). I-1 stage-7 (#82) hand-over missing from records before closing the 5 child issues (V2 garland vs Sky Tree / nakamise-holo, garland motion unverified by eye, flicker constants, A2 BOARD_H, C3 margin, A3 ground-ring 9 cm, Rokku white LED panel); M-1 V2 garland over the Sky Tree shaft (stage 7); M-2 B4 note on providers inaccurate (props at the end of SECTORS keeps providers; meta parent same-sector only; AO per sector re-imports neighbours); M-3 7-sector ruling's cost-if-wrong reasoning invalid (old exports diff as no-op) — record that the 4 skipped sectors' assemblies match between 5e5fbfe and 7480e90; M-4 C3 ship/buoys share far_plant/crane/led (stage-7 tuning must give them new keys first); M-5 roof-ads-e and ring-b-029/-072 not written in the capture notes. Triage: all deferred minors stay deferred; rulings judged sound (24 with M-3 caveat).
Ruling: the final-review fixes are records only (wave2-report stage-7 hand-over and B4 corrections, live-results lines, Spec r5 incl. V2 and shared far materials, #82/#78 comments) and Task 9 is controller-owned, so the controller writes them and a scoped sonnet re-review checks the fix diff — Why: no code changes; same as wave 1 — Cost if wrong: record wording slips past review.
Final fix re-review (sonnet): I-1, M-1..M-5 all ADDRESSED; no new Critical/Important. Minors: N-1 "A4 の確認 2・3" should be 2・8 (fixed before posting #82); N-2 past tense / unfilled sections (filled after posting and cleanup); N-3 ticker position wording differs between report ("上の壁の前") and Spec r5 ("軒の梁の下") with the same values (left as is).
Task 9: docs branches merged (520b345); Spec r5 13690f9; records on world main 7723c6d; #82 stage-7 hand-over (issuecomment-6107546905), #78 B4 hand-over (issuecomment-6107547851); #72 #73 #74 #81 #79 commented and closed; worktrees 10 and branches 10 removed after ancestry checks; previews / C1 sdd-C1w2 / reviews copied to si-archive; wave2-content copy for the next pre-touch check; Meshy originals kept. Comment timestamps first written as 18:40 JST were corrected to 18:22 JST (actual).
Task 9: complete (save request to the user pending)

# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-11-asakusa01-wave3-integration.md

Plan commit: 2823519 (approved c9a7bf3, docs/asakusa01-nova-asakusa). Spec: docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r5 confirmed). Code repo: /workspaces/reso-world/worlds/asakusa01 (local git, main b0a0536 at start). Started 2026-10-11 19:59 JST.
Child issue sources: completion reports + notes on #78 (issuecomment-6108170941, -6108159542, -6108308362) and #80 (issuecomment-6108235802), read 19:58 JST. Heads: B4 cb1d256, C2 48864b2 (both based on b0a0536, worktrees clean). merge-tree main↔si/B4 clean, si/B4↔si/C2 clean; docs branches docs/asakusa01-B4 fb44685 / -C2 709becf based on the docs tip, merge-tree clean.

## Pre-flight scan

| Pair / task | Produces vs consumes | Found |
|---|---|---|
| B4 ↔ C2 | C2 contains B4 4358d91, f363f25, 3ad5603 (merged as 9446e3a, b610b40); B4 later adds b9f6e46, 09ca766, 83324c8, cb1d256 | merge-tree clean; C2 needs 83324c8 (sector-scoped sharing) else test_props fails 1 — order B4 → C2 |
| B4 ↔ C2 pipeline.py | B4 share_meshes + SHARED_MESH_SECTORS=("props",); C2 adds "traffic" | C2's change sits on 3ad5603; 83324c8 changes the key to (sector, geometry) — check after Task 2 that "traffic" stays and test_the_world_manifest_shares_one_mesh_among_a_lanes_cars passes |
| B4 ↔ C2 build.py | B4 place_meshy; C2 cut_mesh + meta["empty"] → Empty + reopen check excluding Empties | C2 built on B4 f363f25; B4 later commits do not touch build.py? verify in Task 2 review |
| B4 test_props ↔ C2 rename | HANGING_PREFIX "drone-" vs C2's skydrone-NN | dead check after Task 2; C2's drone sway test covers props — ruling below |
| B4 ↔ other sectors | props appended at the end of SECTORS/_MODULES; layout PROP_ROOMS adds 8 colliders; viewpoint (-20,eye,-5) → (-13,eye,-5) | B4 says other 11 sectors' assemblies equal main; Task 3 re-checks the 10 skipped sectors against b0a0536 |
| C2 ↔ live | wave-1 traffic objects (12) are replaced | prune of exactly 12 slots expected (Task 4 checks the list) |
| Build (Task 3) | signs must be re-baked (holo-prices → 22) before any sector build | Task 3 bakes surfaces + signs first |
| Task 1 text | pytest 183 = 168 + 15 (test_props) | consistent with B4 report |
| Task 2 text | pytest 185 = 183 + 2 (C2's new tests) | consistent with C2 report (170 = 168 + 2) and C2 final review trial merge (185) |
| Task 3 totals | objects 341 = 205 − 12 + 96 + 52; tris 669,600 = 317,614 − 10,560 + 47,392 + 315,154; colliders 86 = 78 + 8 | arithmetic checked |

Ruling: merges are done by the controller; each merge diff is reviewed by a fresh sonnet task reviewer; fatal findings go to a fix subagent on main — Why: same as waves 1 and 2; child sessions are finished; merges are mechanical and conflict-free — Cost if wrong: a merge slip reaches review instead of an implementer self-review.
Ruling: the per-merge report file is written by the controller (merge log: commands, pytest/ruff output) — Why: no implementer subagent — Cost if wrong: the reviewer verifies the claims against the diff anyway.
Ruling: only props and traffic are built, on merged main (B4's props-v1 export is not copied); the other 10 sectors keep their wave-2 exports after their sector_assemblies are compared with b0a0536 — Why: both sectors become all-new slots live (no re-import jitter risk) and the export then matches the merged code; old exports diff as no-op, so the skipped sectors must be proven unchanged — Cost if wrong: a skipped sector silently misses a shared-file change (the comparison is the guard).
Ruling: test_props HANGING_PREFIX "drone-" (dead after C2's rename) is not fixed in this wave; hand to stage 7 (#82) — Why: not fatal; C2's test_drones_sway_clear_of_the_world_and_of_each_other covers props vs drones; user policy fixes fatal findings only — Cost if wrong: a dead branch in a test stays until stage 7.
Ruling: #78 and #80 close after the live apply and captures — Why: wave 3 is the last wave of both — Cost if wrong: an issue the user expected open is closed (reopenable).

## Tasks
Task 1: merge 3a4ca4d (no conflict); pytest 183, ruff ok (log task-1-merge-log.md)
Task 1: minor (deferred): tests/test_props.py facing test re-derives facing_to_blender_z as a rotation matrix (still catches sign errors via props.front)
Task 1: minor (deferred): tests/test_props.py HANGING_PREFIX "drone-" dead after C2 (pre-ruled → #82)
Task 1: minor (deferred): shared StaticMesh lives on the first copy's slot; adding the same kind earlier in order moves it and creates prune candidates (B4 known, record)
Task 1: minor (deferred): tests/test_props.py relies on masses[0] being the ground mass (implicit)
Task 1: minor (deferred): signs.py import split over two statements (style)
Task 1: ⚠️ live counts (~141 slots, MeshRenderer 52, props 52/315,154) and shared StaticMesh behaviour live — checked in Task 3/4
Task 1: complete (commits b0a0536..3a4ca4d, review clean)
Task 2: merge b236fb0 (auto-merged pipeline.py; SHARED_MESH_SECTORS = ("props", "traffic")); pytest 185, ruff ok (log task-2-merge-log.md)
Task 2: minor (deferred): build.py Empty branch lacks the duplicate-name (.001) check (C2 known; manifest build would stop)
Task 2: minor (deferred): build.py `models` dict keys mix str and tuple
Task 2: minor (deferred): test_props HANGING_PREFIX "drone-" dead (pre-ruled → #82)
Task 2: ⚠️ live counts (12 slot deletes, 106 slots, 109 components, 11 imports) and the Blender build — checked in Task 3/4
Task 2: complete (commits 3a4ca4d..b236fb0, review clean)
Task 3: sector_assemblies + used MATERIALS hash, b0a0536 vs b236fb0 (assembly_hash.py): the 10 skipped sectors SAME (riverside 16, backdrop 14, gate 10, hozomon 7, hondo 6, precinct 3, nakamise 77, overhead 44, fair 10, plaza 6); traffic 12 → 96, props new 52
Task 3: build 20:06-20:10 (log artifacts/asakusa01/wave3-build.log, EXIT=0): textures 30, signs 22; props 52 obj / 314,818 → 315,154 tris (coloured 8 = AO 8), traffic 96 / 47,392 (coloured 0); export ok (warnings: submeshes>16, props >50k tris, >8 materials — advisory); validate ok issues 0; mesh 229, texture 118, BoxCollider 86, Light 11, UnlitMaterial 22, Spinner 4, Wiggler 8 (all as planned). Totals: 341 objects, 669,600 tris (Spec 6.7 60-80万)
Task 3: offline compare vs wave2-content (manifest_diff.py → manifest-diff-wave2-wave3.txt): slots 433 → 668, +247 (B4 141 + C2 106), −12 (exactly drone-01..08, skylane-ring-in/out, skylane-tree-high/low), re-parented 0; components +280 (MeshRenderer 136, StaticMesh 36, StaticTexture2D 67, PBS_Metallic 20, BoxCollider 8, Wiggler 8, Spinner 4, UnlitMaterial 1), −36 (C2 wave 1: StaticMesh 12, MeshRenderer 12, Wiggler 8, Spinner 4), changed 0; assets +103 (texture 67, mesh 36), −12 (mesh), changed 0. No provider moves.
Task 3: complete
Task 4: live ws://localhost:65098/ (session アサクサ01, same as waves 1-2); resoloop 0.1.0-preview.17.fork.20261009.g84c7932; doctor ok (Resonite 2026.9.18.82, ResoniteLink 0.13.1.0; flux-sdk/managed-data/log warnings as before)
Task 4: pretouch diff with wave2-content: 0 changes (1361 no-ops) — world is still wave 2
Task 4: diff wave 3: create 630 (slots 247, components 280, assets 103), update 0, rename 0, delete 12 (exactly drone-01..08, skylane-ring-in/out, skylane-tree-high/low under Asakusa01_Traffic; each "covers 1 managed Slot"); inspected drone-01 (Reso_1D6FC: StaticMesh, MeshRenderer, Wiggler, 0 children)
Task 4: apply --prune --yes 20:12-20:13: slots created 247 / updated 0 / deleted 12, components added 280 / updated 0 / deleted 0, assets imported 103 (no re-import of existing meshes)
Task 4: inspect: airlane-ring-in-01 renderer → StaticMesh Reso_206AD on airlane-ring-in-00; props-e3-0-maneki-neko-1 renderer → Reso_209BE on props-e1-0-maneki-neko-1 (manifest has 100 such shared refs = traffic 80 + props 20); airlane-tree-low Spinner _speed (0,16,0), 16 children; skydrone-01 Wiggler _magnitude (8,25,8) _speed (0.35,0.25,0.3), 2 children; holo_price UnlitMaterial Additive / ZWrite Off / Front
Task 4: re-apply all 0; diff afterwards 0 (1931 no-ops); resoloop test ok 14/14 (one test more than wave 2)
Task 4: complete
Task 5: captures 14/14 ok 20:15-20:17 (qa/wave3-*.jpg, mean luma 45-106, none black; extra cameras post-front, plaza-east, shop-e3, skytree-tele via wave3_capture_manifest.py). Observations in artifacts/asakusa01/wave3-live-results.md. No obvious defect. Stage-7 notes: goods on counters barely visible from the street centre (V3/V4), price tag readable only near (V2 ¥800), rickshaw shaft direction not judgeable in a still
Task 5: complete
Final review (opus, 20:21-20:32): With fixes (no code, no live change). I-1 weight feel (Spec 10) not asked in the Task 6 save request — the heaviest wave (tris 317,614 → 669,600, MeshRenderer 205 → 329, textures 51 → 118, export warnings); M-1 "18 店" is 13 shops / 18 items (live-results:40, Spec r6 1); M-2 shared StaticMesh holder = first copy in exporter name order, crosses places (props-kadomatsu-e holds the Nakamise kadomatsu; e1-3 mask rack holds the fair's; airlane-tree-high-00 holds both tree lanes' 28; airlane-ring-in-00 both rings' 40) — list it in r6/#82 and tell the user; M-3 HANGING_PREFIX (as ruled); M-4 sector budget headroom props ~5,000 / traffic ~2,600; M-5 props.shops copies the shop-name selection; M-6 capture notes miss vendor back, V4/V5 drones, car textures; M-7 manifest_diff ignores transforms/cameras; resoloop test 14/14 is structural only. Triage: all deferred minors stay deferred; rulings sound (closing #78/#80 conditional on I-1 answer or "未確認" + stage-7 hand-over on #82).
Ruling: the final-review fixes are records only (live-results 13 shops + not-judged items, Spec r6 1/4 corrected with the holder list, wave3-report with the stage-7 hand-over, #82 comment incl. weight "未確認" until the user answers, the save request asks the weight feel and names the holder slots not to delete) and Task 6 is controller-owned, so the controller writes them and a scoped sonnet re-review checks them — Why: no code or live changes; same as waves 1-2 — Cost if wrong: record wording slips past review.
Ruling: #78/#80 close after #82 carries the hand-over with weight "未確認（保存の依頼で質問中）" — Why: the reviewer's condition; the user answers later together with the save — Cost if wrong: a weight problem found later reopens the stage-7 priorities, not the closed issues' code.
Final fix: records committed (world df767ef, Spec r6 docs 8dab365); scoped re-review (sonnet, 20:31-20:32): I-1, M-1..M-7 and hand-over 1-9 all ADDRESSED (17/17); no new Critical/Important. Minors: report said re-review done before it ran (true now); M-3..M-7 cross-references imprecise (fixed); save request in past tense (request made in the integrator's report to the user at ~20:50); final review time 20:21-20:32 vs review text 20:19-20:35 (records now 20:19-20:29 = dispatch to file write); #82 item 4 location wording (fixed).
Task 6: docs branches merged (22fbac7); Spec r6 8dab365; records on world main df767ef; wave3-content copy; C2/B4 worktree artifacts → si-archive; #82 stage-7 hand-over (issuecomment-6108580401) with weight "未確認"; #78 (issuecomment-6108580569) and #80 (issuecomment-6108580924) commented and closed; worktrees 4 and branches 4 removed after ancestry checks (docs branches with -D after merge-base --is-ancestor against docs/asakusa01-nova-asakusa); Meshy originals kept
Task 6: complete (save / weight / Spec r6 confirmation requested from the user)

# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-22-asakusa01-r11-river-road-forest.md

Workspace: /workspaces/reso-world/tmp/agents/asakusa01-r11.v3rdph/sdd (briefs, reports, review packages). Code worktree: /workspaces/reso-world/worlds/asakusa01-r11 (si/r11).

## Pre-flight scan (2026-10-22)

| Pair / task | Shared file or interface | Finding |
|---|---|---|
| T1 -> T2 | materials `army_emblem`/`road_sign`/`forest_a`/`forest_b` (T1) name images baked by T2 | Blender builds before T2 would raise FileNotFoundError; pytest does not load images. Builds run only in T10. OK |
| T1 -> T5..T9 | material keys | T1 defines every key; consumers use them verbatim. OK |
| T1 (self) | tests use `_doc_with_material`/`_component`/`_material_key` | Not in test_pipeline.py; the file's pattern is `_add_signs(bundles)` + `build_world_manifest`. Ruling 1 |
| T2 -> T3 | `mayoiga.KINDS` (layers, size) | T3 Interfaces do not list it, but `_forest()` needs kinds per layer and sizes. Ruling 2 |
| T2 -> T8 | `mayoiga.uv_rect/content/atlas_of/KINDS` | Signatures agree. OK |
| T2 (self) | `fit_into_slot` test values | 100x100 into 1024x1536 -> 1024x1024 bottom-centred: x0 0, x1 1024, y0 512, y1 1536. Consistent. OK |
| T3 -> T4 | mass `passage` | Same keys. OK |
| T3 -> T5 | `data["roadway"]` | Same keys; far road x ranges include the intersection X -460..-440. OK |
| T3 -> T7 | `data["bridge"]` | Deck Z -8..-170, south road Z -760..-170. OK |
| T3 -> T8 | occluders `forest-l4-<n>` | Registered in T3 but backed by geometry only in T8: `test_sectors` occluder-backing check would fail between T3 and T8 although T3 Step 5 expects all green. Ruling 3 |
| T3 -> T9 | backdrop groups with `"r11": True`, `_far_parts` | Until T9 new groups fall through to plain `rail` slabs (`<id>-body`, PART rule holds); backdrop stays < 50k. OK |
| T3 -> T6 | `LEVEE_X`, `layout.stream("flotsam")` | `stream()` is generic. OK |
| T5 -> T7 | road height at the bridge ends | T7 test compares with the layout road top. OK |
| T3 (self) | tests use `layout.KERB_CAR`, `data["viewpoints"]` as (x, y, z) | Both exist. OK |
| T4 (self) | building bounds equal footprint | Rooftop fittings may overhang; assertion is on X only. Implementer checks; if roof parts overhang X today, compare with the pre-change bounds instead (Ruling 4) |
| T5 (self) | tunnel clearance test allows only `barrier*` parts | Ceiling LED at >= 4.5 m, portal posts outside Z -8..-2. OK |
| T11 Step 2 | snapshot path | Snapshot taken in Task 0 at the session dir instead of artifacts/asakusa01/r11-content/. Ruling 5 |

Ruling 1: T1 tests keep the plan's names and assertions but are written in test_pipeline.py's existing style (bundles fixture, `_add_signs`-like helper, `build_world_manifest`, `_components`) — the plan said to create helpers if missing — costs nothing if wrong (test-only).
Ruling 2: `layout._forest()` imports the pure `mayoiga` catalogue for kinds per layer and size ranges; weights: equal among kinds whose `layers` include the layer, `tree` and `banyan` weight 2 in layer 2; `pelican-flower` cards hang (bottom 8-14 m above ground) — the plan left weights open — if wrong, the forest mix differs and is retuned after captures.
Ruling 3: forest-l4 occluders are registered by T8 (a minimal `layout.py` change inside T8), not T3; T3's sightlines already close with ring-b — Global Constraint "layout.py only in T3" is relaxed for this one addition — if wrong, only the sightline test's south reach changes.
Ruling 4: T4's footprint assertion compares the X extent of the built parts with the X extent before the change (same building without passage) rather than the mass footprint — avoids a false failure from roof overhangs — costs nothing if wrong.
Ruling 5: pre-touch snapshot is /workspaces/reso-world/tmp/agents/asakusa01-r11.v3rdph/asakusa01-before.json (copied from main's content/asakusa01/asakusa01.json, the #94 manifest last applied) — if wrong, the pre-touch diff is re-run against a rebuilt main manifest.

Task 0: complete (worktree /workspaces/reso-world/worlds/asakusa01-r11 on si/r11 from 0f5faed; uv sync; surfaces+signs baked; 209 passed; 10 user images + spike renderer copied to assets/mayoiga/)
Task 1: dispatched (implementer sonnet, BASE 0f5faed)
Task 1: implementer DONE_WITH_CONCERNS (c1f25c6; 218 passed); review dispatched
Task 1: review Approved (spec ✅). ⚠️ resolved by controller: oil-water iridescent share 10.2% (<=15%), dark mean albedo; water sheet faces up so ground projection applies; Reflection confirmed by controller before dispatch.
Task 1: minor (deferred): test_pipeline.py:6 separate `materials` import placement (cosmetic)
Task 1: minor (deferred): test_unlit_key_too_long_is_refused relies on the guard scanning all MATERIALS (global scope)
Task 1: minor (deferred): Sidedness "Double" untested (no material uses it)
Task 1: complete (commits 0f5faed..c1f25c6, review clean)
Task 2: dispatched (implementer sonnet, BASE c1f25c6)
Task 2: implementer DONE_WITH_CONCERNS (commit 2961764; treeline right-edge floating leaf clumps accepted; assets 79MB as plan mandates)
Ruling 6: treeline-b floating leaf clumps at the right edge get their alpha cleared in a reproducible step (prepare.py keep-box or equivalent), not a 57-min re-render — floating blobs read as wrong at layer 3 even far away — cost if wrong: strip b is ~10% narrower
Task 2: review — spec ✅, quality Approved; 5 Minor (task-2-review.md)
Ruling 7: Task 2 review #1 (content touching slot edges) — fix now: prepare fits every card with a 16 px transparent margin inside its slot — neighbour/wrap bleed at far mips would draw thin lines on card edges — cost if wrong: cards ~3% smaller in their slots
Task 2: minor (parked): #2 pelican hanging height is Task 3's name-based rule (Ruling 2); #3 rafflesia/hydnora/stapelia bank placement is Task 3's call (bank z −170..−150 overlaps layer 1); #4 treeline a/b share seeds 1–8 — check repetition in captures; #5 prepare.py duplicates slot sizes and leaves stale cards/ files
Task 2: fix round 1 dispatched (resume implementer: Ruling 6 + Ruling 7)
Task 2: fix round 1 done (3992e0a; treeline-b cut at x 3515 leaves a vertical crown edge — accepted, check in captures)
Prep: sdd/decisions.md = plan 決めたこと 1–18 (lines 21–70), handed to implementers from Task 3 on
Task 2: re-review — both findings addressed, no new issues (task-2-rereview.md)
Task 2: complete (commits c1f25c6..3992e0a, review clean after fix round 1)
Ruling 8: rafflesia/hydnora/stapelia (layer-1 ground kinds) may also stand on the bank strip Z −170..−152 inside the footprint — Spec 12.6 says "岸と手前の層の地面" and KINDS has no bank layer — cost if wrong: a few flower cards move back 10–40 m
Task 3: dispatched (implementer opus, BASE 3992e0a)
Task 3: implementer NEEDS_CONTEXT — V6 forest hidden by river ads 13.2% (> 0.10); even a continuous 45 m wall gives 8.7–10.1%; moving ADSHIP Z −44→−60 gives 5.8%
Ruling 9: keep the ad ship where it is (Spec 12.3 line "広告船とブイ（r5 の 4）は今のまま") and set V6_HIDDEN_MAX to 0.15 for the forest target — the hidden area is unchanged in absolute terms; only the denominator shrank because the forest (≈10° elevation) is lower than the slum (≈20°); record the deviation from 12.7's "1 割以下" in the spec's r11 notes at Task 12 — cost if wrong: the ship covers a bit more of the forest from V6; moving it later is a one-constant change in riverside.py
Ruling 10: accept Task 3's three recorded deviations: river-ends start at X ±1482 (1.9 m clear of the road end), glass corridor Z −74..−38 (stays on the deck slope), near cards pushed south inside their band until the view angle ≤ 20° — each follows from a test the plan pins — cost if wrong: small geometry nudges
Carry to Task 7: deck-clearance test must follow 決めたこと 9's ramps (water +6 only over Z −38..−128; above water elsewhere), not "+4 m over Z −15..−150"
Carry to Task 8: layout card `bottom` already includes the 0.3 m sink (and pelican's hang); do not add it again
Task 3: fix round — resume implementer with Ruling 9
Task 3: implementer DONE_WITH_CONCERNS (ec9bebe; 229 passed; concerns carried: T7 deck test, T8 bottom, T7 pier tops 1.5 m below deck top, T8 forest-l4 occluders)
Ruling 11: Task 8 places the card so the plant's content bottom is at `card["bottom"]` exactly (Task 3 defines it as content bottom = ground − 0.3, pelican = hang height); the Task 8 brief's "card["bottom"] + 0.3（地面）" is superseded — 決めたこと 10 says the card is sunk 0.3 m — cost if wrong: plants stand 0.3 m lower/higher
Ruling 12: Task 7's deck test checks deck top ≥ water_level + 6 − 0.05 over Z −128..−38 and deck top > water_level everywhere over the river, plus the 0.05 m match with the roads at both ends — the brief's "+4 m over Z −15..−150" contradicts 決めたこと 9's ramps (Z −15 is only ≈1.4 m above water) — cost if wrong: none for geometry, the test is narrower
Carry to Task 7: pier tops sit 1.5 m below the deck top in layout; build the deck 1.5 m thick (or extend piers) so there is no gap; tower legs outside the deck come down to the checkpoint pier
Task 3: review — spec ❌ (決めたこと 4 levee lift missing, unrecorded), quality Needs fixes; 1 Important + 7 Minor (task-3-review.md)
Ruling 13: review #1 (levee crosses the bridge, blocks the deck ramp up to 0.7 m) — Task 6 (owner of riverside.py) cuts the levee body and parapet at `data["bridge"]["x"]`, the bridge deck (1.5 m deep) fills the gap; layout keeps one body/parapet box so nakamise/colliders are untouched — cost if wrong: a 20 m gap in a levee 450 m from the site
Ruling 14: review #2 (levee not lifted by ring_height, 決めたこと 4) — accept as a deviation: one levee box stays at its height; at X ±1480 its top is still 0.34 m above the far road and the parapet 1.4 m above that; segmenting it for a ≤0.85 m lift seen from ≥450 m adds parts for no visible gain — record in the report — cost if wrong: the far levee reads slightly low against the road
Ruling 15: review #6 (constant-copy assertion `road["street"]["z"] == [-8.0, -2.0]`) — keep: plan-mandated and the same test asserts the gate/crosswalk/bollard/car relations — cost: one line of value-copy
Task 3: fix round 1 dispatched (resume implementer: #3 per-row neighbours, #4 tests for _trim and layer-4 overlap, #5 dedupe aspect, #7 sort key, #8 docstring)
Carry to Task 6: cut levee body/parapet at data["bridge"]["x"] + test that no levee part overlaps the bridge X range above ground (Ruling 13)
Task 3: fix round 1 done (b235dff; 231 passed; cards gain field row = bank|l1..l4; layer-4 west end now reaches X −435)
Task 3: re-review — #3 #4 #5 #7 #8 addressed, #2 recorded, only `forest` differs from ec9bebe (task-3-rereview.md)
Task 3: minor (parked): #6 constant-copy assertion (Ruling 15); no tests for stop-line/stud positions (constants)
Task 3: complete (commits 3992e0a..b235dff, review clean after fix round 1)
Task 4: dispatched (implementer sonnet, BASE b235dff)
Task 4: implementer DONE (8308f03; 232 passed; 29 other buildings unchanged by hash)
Task 4: review — spec ✅, quality Approved; 4 Minor + 1 Info (task-4-review.md)
Task 4: minor (parked): no test pins draw order (reviewer re-checked by hand); in_void guards only the street face; `pas` locals fragile; duplicate nakamise import line; outer-w01 loses all downspouts (cosmetic)
Task 4: complete (commits b235dff..8308f03, review clean)
Task 5: dispatched (implementer sonnet, BASE 8308f03)
Task 5: implementer DONE_WITH_CONCERNS (2088fb8; 236 passed; roadway 8,988 tris)
Ruling 16: accept Task 5's far-road lift ramp (0.06 at r=40 → 0.11 at r≥150 over ring_height) — ring_height is 0.05 inside r=150 while the site street is Y 0.11, so plain ring+0.11 leaves a 5 cm step at X ±40; beyond r=150 it equals layout.road_top so the bridge still meets it — cost if wrong: none visible
Carry to Task 10 previews: check the tunnel mouth sign against the facade signs above the void
Task 5: review — spec ❌ (far cars face across the road), quality Needs fixes; 1 Important + 3 Minor (task-5-review.md)
Task 5: minor (parked): frame-s/kerb-s coplanar same material; far centre line 5 mm z-fight risk at several hundred m (check captures); north road no side face for the 4 cm step
Task 5: fix round 1 dispatched (resume implementer: #1 far car heading + test)
Task 5: fix round 1 done (e379639; cars along X, but north lane west-bound = right-hand traffic)
Task 5: fix round 2 dispatched (controller found: left-hand traffic puts west-bound cars in the south lane; swap + assert lane side)
Task 5: fix round 2 done (e987eeb; 238 passed)
Task 5: re-review — both addressed, no new issues (task-5-rereview.md)
Task 5: complete (commits 8308f03..e987eeb, review clean after fix rounds 1–2)
Task 6: dispatched (implementer sonnet, BASE e987eeb; carries Ruling 13 levee cut)
Task 6: implementer DONE (69f4275; 240 passed; flotsam 1,248 tris; levee cut at bridge X)
Task 6: review — spec ✅, quality Approved; 5 Minor (task-6-review.md)
Task 6: minor (parked): `len(flot.parts) == 22` value-copy test (fold into final review fixes); no flotsam-vs-piers test (coordinates far apart); flotsam_parts rebuilds ship/buoy meshes for bounds; spot() unbounded while; full-height levee cut faces under the bridge (check in previews)
Task 6: complete (commits e987eeb..69f4275, review clean)
Task 7: dispatched (implementer opus, BASE 69f4275; carries Ruling 12 + pier/deck depth note)
Task 7: implementer DONE_WITH_CONCERNS (1f0258f; 247 passed; bridge 6,744 tris; meta refine=50 on checkpoint/traffic/cameras)
Ruling 17: the south armoured vehicle keeps layout's heading 0 (faces north toward the gate from the south-bound lane) — reads as a guard vehicle facing the queue — cost if wrong: one vehicle turned around
Carry to Task 9/10: triangle budgets must be counted after build.refine (vertex-coloured objects are subdivided to 1.5 m unless meta refine overrides) — check roadway/forest/flotsam counts post-refine
Note: sectors.resource_report counts triangles BEFORE build.refine; decision 17 defines the budget on the build report, so Task 9 tests the report numbers and also reports post-refine counts of r11 assemblies (wear-family materials get refined)
Task 7: review — spec ✅ (cable count 16 = 4 per side per cable plane, accepted), quality Approved; 5 Minor (task-7-review.md)
Task 7: minor (parked): FAR_REFINE 50 leaves the tower's big faces with corner-only wear (check previews; 6–10 m if flat); `rect = _rect` alias; extras beyond Produces (searchlights, radar, masts) within budget; test duplicates build's refine condition; boom crosses the gate's west lane (intended)
Task 7: complete (commits 69f4275..1f0258f, review clean)
Task 8: dispatched (implementer sonnet, BASE 1f0258f; carries Rulings 3, 11)
Task 8: implementer DONE_WITH_CONCERNS (b324d56 layout occluders, 2ba08ae forest; 256 passed; forest 5,326 tris, bank 5,012)
Ruling 18: layer-4 occluders are the axis-aligned hull of each card's lower 60% instead of a 2 m slab — test_every_occluder_is_backed_by_geometry needs boxes inside the assembly bounds and a quad has no depth; layer 4 is a continuous band so the larger hull does not open a false sightline — cost if wrong: sightline tests are slightly optimistic behind layer 4
Controller finding for Task 8: bank-row cards (rafflesia/hydnora/stapelia on Z −170..−152) are buried 0.15–1.0 m in the mud (content bottom 0.19–0.34 vs mud top 0.41–1.33) — bank-row cards must stand on the mud surface sunk 0.3 m (amends Ruling 11 for row "bank")
Task 8: review — spec ✅, quality Approved; 5 Minor (task-8-review.md). #1 (facing test shares g.face_normal) is the same helper the live-verified river screens use — accepted
Task 8: minor (parked): Bank.top bilinear vs triangulated mud (cm); rocks may overlap; occluder test checks ids only; bank south-edge step (check previews)
Ruling 19 (amends Ruling 11): any card standing inside the bank footprint (X −435..650, Z −170..−150) puts its content bottom at the mud top at its x/z − 0.3 m when that is higher than `card["bottom"]` (hanging cards excepted) — the mud rises up to 1.2 m and buried hydnora/stapelia lose up to a third of their height — cost if wrong: a few cards stand ≤ 1 m higher
Task 8: fix round 1 dispatched (resume implementer: Ruling 19 + test)
Task 8: fix round 1 done (c48516b; 257 passed)
Task 8: re-review — Ruling 19 addressed, no new issues (task-8-rereview.md)
Task 8: complete (commits 1f0258f..c48516b, review clean after fix round 1)
Task 9: dispatched (implementer sonnet, BASE c48516b)
Task 9: implementer DONE (bc69532; 258 passed; r11 frame 24,682 / 45,616, post-refine est. 26,170; old backdrop 27,206 / 50,000; trailer says Sonnet 5.5 — left as is, it names the model that wrote it)
Task 10 prep: assembly_hash.py differs for every sector because MaterialSpec gained fields (repr changes); a scratch variant hashing assemblies + pre-r11 material fields shows gate/hozomon/hondo/precinct/overhead/fair/plaza/traffic identical to main at bc69532 → build only riverside backdrop nakamise props roadway bridge forest (hash2-main.json / hash2-r11.json in the session dir)
Task 10 prep: artifacts/asakusa01/r11-build.sh written in the main checkout (copy of issue94-build.sh with the 7 sectors and r11-validate.json)
Task 9: review — spec ✅, quality Approved; 3 Minor (task-9-review.md): weak lower bound in the towers test, comment on what counts as old backdrop, lost dojo comment
Task 9: complete (commits c48516b..bc69532, review clean)
Task 10: final whole-branch review dispatched (opus)
Task 11 prep (read-only live): ws://localhost:54710/ connected (Resonite 2026.9.18.82, Link 0.13.1.0). Pre-touch diff of the unchanged main manifest: 0 creates/deletes, 1 update = root AI_GeneratedContent.Source (resoloop tool-version marker), 2019 no-ops → no drift in the world (diff-pretouch.json)
Task 10: final review — Ready to merge: With fixes; 0 Critical, 1 Important (kerb-n leaves X −12..12 in front of the gate open), 4 Minor (final-review.md)
Ruling 20: final-review fix dispatch covers Important #1 (kerb-n continuous X −25..25 + test) and Minors: lone slum-42-08 east of the forest (drop slum boxes east of the south road across the river, widen the footprint test to all backdrop groups), bridge X literals in roadway → layout constants, value-copy count asserts (roots 30, rocks 24, flotsam 22, far cars 8, r11 group-name list) → behaviour or removed. Parked: key-length guard covers unlit only (the silent-PBS failure only hits unlit specs)
Task 10: verify before apply: exported tex_forest-a/b PNGs keep alpha (color type 6, same alpha as artifacts/asakusa01/signs/forest-*.png)
Task 10: final fix dispatched (fresh implementer sonnet, BASE bc69532)
Task 10: final fix done (6855ab1, f7fe9d2, 5b55d2c; 259 passed; only slum-42-08 removed)
Task 10: final re-review — all 4 addressed, no new issues (final-rereview.md); branch review clean
Task 10: merged si/r11 into main (a11ae16, --no-ff); 259 passed on main; r11-build.sh started
Task 10: build EXIT=0 (7 sectors); totals report 689,457 / Blender 791,973 (≤ 850k); UnlitMaterial Cutout ×2 (AlphaCutoff 0.5, Front); existing unlit unchanged (3 far-ad unlit removed, army_emblem/road_sign/forest_a/forest_b added); exported tex_forest-a/b RGBA with alpha identical to the source atlases; validate ok
Task 10: offline previews v6/v8 rendered (artifacts/asakusa01/preview/r11-v6.png, r11-v8.png): composition OK (forest across the river, ring-b towers above it as Spec 12.3 says, bridge + checkpoint + cables in v8); Blender preview ignores cutout alpha, so card edges are judged in live captures
Task 11: diff r11: create 186 / update 12 / recreate 1 (renderer backdrop-ring-a: material list shrank) / delete 7 = backdrop-bridges + 3 far-ad material providers + 3 far-ad texture providers (as expected); mesh URL updates for 6 Meshy props + black car + skytree = re-export tangent jitter (same as #94/wave 4) → apply with --prune --yes
Task 11: state checkpoint copied to the session dir (state-before-apply.json) before apply
Task 11: apply #1 stopped at REQUEST_TIMEOUT on asset.texture.import (30 s default; 1 asset imported, 0 world writes) → retry the same apply with --timeout 300 (checkpointed, safe)
Task 11: apply #2 failed ASSET_IMPORT_FAILED: published resoloop 0.1.0 sends container paths to ImportTexture2DFile; RESOLOOP_HOST_PATH_MAP is only in the fork (usaturn/resoloop#12, 84c7932+). Ruling 21: install the fork build (scripts/resoloop-fork.sh install main = origin/main 39db994, contains #12) per docs/resoloop-fork-workflow.md — the published version cannot import textures from the container; reverted by install_resoloop.bash — cost if wrong: one tool reinstall
Task 11: apply #3 ok 10:34:54–10:35:49 (fork 39db994): slots +57 / updated 2 / deleted 7; components +79 / updated 17 / deleted 1; assets imported 50
Task 11: converged — re-apply 0 writes, diff 0 (no-op 2163), deletes-only 0, resoloop test 17/17; live: forest_a/b Cutout 0.5 Front, water Panner2D speed (0.004, 0.0015) drives TextureOffset (moving), col-outer-w01/e01 sizes unchanged (15×27.3×22.1, 15×22×19.7)
Ruling 22: river roughness 0.08 → 0.55 (controller fix, 210c4ec, merged da8d72c) — r11 captures V6/V9 showed the river pale blue-grey from sky mirroring at grazing angles; live trial at smoothness 0.45 read near black — cost if wrong: less oily sheen from above
Task 11: riverside rebuilt (r11-fix-build.sh EXIT=0); diff after the fix 0 (the live trial value equals the new manifest); final captures r11-final-{v6,v8,v9,overview}.jpg
Task 12: report/timing committed (3b61852); docs branch b00a037 (plan completed, spec r11 deployment record; not pushed)

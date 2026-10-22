# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-22-asakusa01-r13a-promenade-park-landmarks.md
Setup: worktree /workspaces/reso-world/worlds/asakusa01-r13a (si/r13a from main 2b02480); uv sync; surfaces+signs baked; 263 passed. Budget ledger 480 min. Spec r13 approved (content 1cb0cad, record 969fded).
Pre-flight table:
| pair / task | shared | finding |
| T1→T2,T4,T7 | materials promenade/far_roof/lawn/gravel/pond | T1 produces keys; consumers use them by name — ok |
| T2,T4,T5,T6,T7,T8 | layout.py | sequential; disjoint functions (promenade/colliders; avenue/park; forest bank; yarol lot; dojo lot; hanayashiki) — ok |
| T1,T5,T6,T7,T8 | materials.py, signs.py | append-only (new keys / new atlases at the end) — ok |
| T6,T7,T8 | sectors.py | append southbank, dojo, hanayashiki in this order — ok |
| T2,T3,T4,T8 | backdrop.py | riverfront parts (T2), roofs (T3), park parts (T4), drop hanayashiki item (T8) — T3 must cover T2's riverfront midrise and T4's park-rim via the shared builders; T4/T8 run after T3 and inherit roofs — ok |
| T5→T6 | forest exclusion X −440..−400, Z −200..−150 | T5 implements, T6 places Yarol at X −432..−408, Z −186..−172 inside it — ok |
| T7 | dojo lot vs mosque reserve (Z 215–255) | lot Z ≤ 212 — ok |
| T2 self | viewpoints | lookouts are cameras only (Spec 13.2-7); sightline closure checked from extra promenade points — ok |
| T4 self | park removes boxes of every group inside | must not change boxes outside (filter after generation) — ok |
Scan clean; no rulings needed before Task 1.
Task 1: dispatched (implementer sonnet, BASE 2b02480)
Task 1: implementer DONE (7a1475c, 4323677; 274 passed). Existing `far_roof` (plain lid colour) replaced by the baked `roof` surface (its old definition removed)
Task 1: review dispatched (sonnet) in parallel with Task 2 (sonnet, BASE 4323677)
Task 1: review — spec ✅, quality Approved; 3 Minor (long comment line; lawn and roof patterns repeat at 8 m — check in captures) (task-1-review.md)
Task 1: complete (commits 2b02480..4323677, review clean)
Task 2: implementer DONE (bfc5893; 279 passed; +5,676 tris → 694,815): new sightline points at X ±250/±436 slipped past the river-end towers' south end → added `river-ends-south` (Z −175..−330, new stream) beyond X ±1480
Ruling 1: accept `river-ends-south` as an interim closer for phase A; phase B removes it together with `river-ends` when the river-vista cards and the slum cards close those sightlines (Spec 13.3 川の先) — cost if wrong: a few more towers at the river ends until phase B
Task 2: review dispatched (sonnet) in parallel with Task 3 (sonnet, BASE bfc5893)
Task 2: review — spec ✅, quality Approved; 5 Minor (task-2-review.md)
Task 2: minor (to fix in the final fix): col-parapet collider only 1.1 m high over 876 m (raise to 2.5 m like the rails); col-fence-n-* 10 cm thick (thicken northwards to 0.5 m). Parked: sightline test retypes {100,250,436}; 4 cm granite band on the river face of levee-top; duplicate layout import in test_riverside
Task 2: complete (commits 4323677..bfc5893, review clean)
Task 3: implementer DONE (65564c5; 280 passed; backdrop triangles unchanged; parts 1,362 → 1,997; _slab returns walls + -top quad)
Task 3: review dispatched (sonnet) in parallel with Task 4 (opus, BASE 65564c5)
Task 3: review — spec ✅, quality Approved; 3 Minor (task-3-review.md): real backdrop report count 30,806 at both SHAs (no growth; 16,988 was a fan count); roof quad's own face-area check folded into the wall+roof check; backdrop vertices +23%
Task 3: complete (commits bfc5893..65564c5, review clean)
Task 4: implementer NEEDS_CONTEXT (no changes): the Skytree keepout (160 m) covers park-rim X 35..355 → bearings 1.4°–14.4° open to the horizon in a backdrop-only ray check (36 rays); one ring-b box straddles the park edge; camera `north` at (0, eye, 120) sees only the hondo
Ruling 2: rim towers that the Skytree keepout forbids go just outside it behind the Skytree (Z ≈ 1,550–1,650), taller (option A) — keeps the north closed without crowding the Skytree's foot — cost if wrong: a few towers behind the Skytree
Ruling 3: boxes straddling the park edge are trimmed to the edge (X −438 / Z 1,250), not dropped, as r11 trimmed boxes at the south road — cost if wrong: one trimmed box
Ruling 4: add a backdrop-only ray test (bearings 300°–60°) that the north closes — the existing sightline test passes only because the hondo/hozomon hide the north at eye level — cost: none
Ruling 5: camera `north` moves up: position (0, 70, 150), bearing 0, elevation −8, fov 70 (sees the avenue and the park over the hondo) — cost if wrong: another camera position
Task 4: resumed with Rulings 2–5
Task 4: implementer DONE (55261a6; 290 passed; 82 boxes removed, 2 trimmed, 420 outside identical; park-rim 18 (6 behind the Skytree); park+avenue 10,454 tris; backdrop+skytree car 48,378 / 50,000; total 702,773; lawn undulation min ring+0.15, mean +0.75)
Task 4: review dispatched (sonnet) in parallel with Task 5 (sonnet, BASE 55261a6)
Task 4: review — spec ✅, quality Approved; 6 Minor (task-4-review.md): old park circle (R12_PARK/PARK_CLEAR) still clears boxes X ≈ −506..−462 (keeps them identical; revisit in phase B); lawn mean +0.75 (accepted: literal ±0.6 around +0.15 would sink below the ring); `startswith("backdrop-park")` also catches park-rim in a test; backdrop 48,378 / 50,000; park-rim overlap only vs neighbours; sheets skip-list in closed-solid check
Ruling 6: accept the lawn height (min ring+0.15, mean +0.75) — keeps the lawn above the ground ring everywhere — cost if wrong: the lawn sits 0.6 m higher than the decision text
Task 4: complete (commits 65564c5..55261a6, review clean)
Task 5: implementer DONE (11bca27; 292 passed; bank 117 → 137 cards, rafflesia 37% → 2.9%; 23 parachute vines hang (17%); 6 l1 cards + 1 l2 tree touching the Yarol lot dropped; l1 ids renumber)
Task 5: review dispatched (sonnet) in parallel with Task 6 (sonnet, BASE 11bca27)
Task 5: review — spec ✅, quality Approved; 5 Minor (task-5-review.md): parachute 17% of the bank row (lower to 0.5 if too many in captures); one wide l2 tree dropped near X −400; long docstring lines; PARACHUTE_MIN_HANG duplicates the range start
Task 5: complete (commits 55261a6..11bca27, review clean)
Task 6: implementer DONE (f0a7d73; 299 passed; southbank-yarol 456 tris): storefront 12 m tall on a 10 m building, neon overlaps it by 1.8 m; facade faces north while the site is at bearing ~68° from Yarol
Ruling 7: Yarol turns its storefront to yaw 35° (between the west lookout, due north of it, and the site at ~68°, so it reads along the whole promenade); building 14 m tall so the 12 m storefront sits on the wall; the roof neon stands above the roof edge (no overlap); lot enlarged inside the forest-free zone as needed — cost if wrong: the facade is 35° off face-on from the lookout
Task 6: fix round 1 dispatched (resume implementer: Ruling 7) before review
Task 6: fix round 1 done (0c2233c; 299 passed; yaw 35 about (−420, −179); 14 m; lot X −438..−402, Z −197..−161)
Task 6: review dispatched (sonnet) in parallel with Task 7 (opus, BASE 0c2233c)
Task 6: review — spec ✅, quality Approved; 5 Minor (task-6-review.md)
Task 6: minor (for the final fix): neon bottom 0.1 m below the parapet top (raise above the parapet; test against the parapet); test retypes YAROL_* values (read from layout); stale "faces north" comments. Parked: neon glow halo mostly cut by Cutout (check captures)
Task 6: complete (commits 11bca27..0c2233c, review clean)
Plan update (60acdb4): Tasks 10 (cards helper, park + dojo trees) and 11 (slum cards, south towers removed, adverts re-hung) added before Task 9; decisions 11–13 appended to decisions.md
Task 7: implementer NEEDS_CONTEXT (uncommitted; 308 passed / 1 failed; dojo 14,474 tris): removing 5 northbank boxes on the new lot opens 9 low NW rays in test_far_boxes_close_the_north_over_the_park; camera `dojo` per decision 9 sees only outer-w10's wall
Ruling 8: boxes overlapping the dojo lot are trimmed to the lot edge (Ruling 3's rule), and the dojo's walls and hall count as far occluders — keeps the NW horizon closed — cost if wrong: trimmed boxes hug the dojo wall
Ruling 9: fill the remaining hole west of the park (X −600..−440, Z 1,030..1,300, left by Task 4) with park-rim towers (park-rim is new in this branch, its draws may change) — cost if wrong: one or two more towers at the park's NW corner
Ruling 10: camera `dojo` = position (−22, 35, 140), bearing 310, elevation −20, fov 60 — cost: none
Task 7: resumed with Rulings 8–10
Task 7: implementer DONE (a93a0ee; 311 passed; dojo 14,474 tris; 2 boxes trimmed + 3 removed at the lot; 7 dojo occluders; park-rim-w0..w3 fill the NW; camera dojo per Ruling 10)
Task 7: review dispatched (sonnet) in parallel with Task 8 (opus, BASE a93a0ee)
Task 7: review — spec ✅, quality Approved; 1 Important + 4 Minor (task-7-review.md)
Ruling 11: accept `northbank-08-03` (X −82.8..−66.1, Z 89.8..108.3, 22.65 m) that now appears where the placeholder dojo was reserved — an ordinary block behind the 23 m outer buildings; no stream changed (all other boxes equal) — cost if wrong: one more far block west of the precinct
Task 7: minor (parked): occluder coords unrounded; trimmed 07-05/07-06 stand 0.2 m behind the wall (check camera dojo); unlit white banners may glow in shade; REFINE 3.0 coarse wear (check captures)
Task 7: complete (commits 0c2233c..a93a0ee, review clean with Ruling 11)
Task 8: implementer DONE_WITH_CONCERNS (8872b6f; 321 passed; hanayashiki 16,228 tris; world 733,501): with decision 10's tower (drum top 65 m) nothing of Hanayashiki is visible from the walkable site (needs ~92 m at the tower, 65 m only from the SW corner); camera `east` moved to (40, 60, 128) bearing 86, elevation −14, fov 55; tower put at the deck's NW (SW bent the coaster to r 1.7 m)
Ruling 12: raise the neon tower so the drum's top is about 95 m (the drum shows over the outer buildings from most of the site, a landmark like the Skytree over the Hozomon); keep air-lane clearance and V2/V7; add a test that the drum is seen from several site viewpoints — the user asked for Hanayashiki and it must be visible — cost if wrong: taller than the real Bee Tower (N◎VA exaggeration)
Ruling 13: accept camera `east` (40, 60, 128), bearing 86, elevation −14, fov 55 and the tower at the deck's NW — cost: none
Task 8: fix round 1 dispatched (resume implementer: Ruling 12) before review
Task 8: fix round 1 NEEDS_CONTEXT (no change): at the NW spot a 95 m drum is seen from 1/29 viewpoints (130–140 m needed for 5–6); at the deck SW (122, 101–104) 95–98 m gives 5–6 but the coaster through (130, 95) kinks (r ≈ 3 m); Nakamise street points never see it; lanes/V2/V7 do not limit
Ruling 14 (replaces Rulings 12–13's tower spot): tower at the deck's south-west, drum top ≈ 98 m (seen from ≥ 5 of the 29 viewpoints); the coaster no longer has to pass through the old placeholder points — re-route it as a smooth loop over the deck around the tower — decision 10's "今の軌道の 2 点を通る" was only a placeholder reference — cost if wrong: a different coaster path
Task 8: fix round 2 dispatched (resume implementer: Ruling 14)
Task 8: fix round 2 done (e144439; 322 passed; tower (123, 104), drum top 98 m, seen from 6/29 viewpoints; coaster loop min radius 9.8 m; camera east (35, 55, 150) bearing 108, elev −2, fov 62; 16,152 tris; world 733,425)
Task 8: review dispatched (sonnet) in parallel with Task 10 (opus, BASE e144439)
Task 8: review — spec ✅, quality Approved; 4 Minor (task-8-review.md): signs.py imports the hanayashiki sector lazily; drum test targets points on a cylinder; camera east framing to check at captures; podium refine 4.0 (check wear/AO time)
Task 8: complete (commits a93a0ee..e144439, review clean)
Task 10: implementer DONE_WITH_CONCERNS (ab67dbd; 332 passed; cards.py generic module; park_a Double; 300 crossed trees + 65 treeline strips; dojo 6 cards; world 730,891): park looks sparse from the air (preview task-10-aerial.png); south treeline sawtooth near the ends; two V7 strips lowered to 21–22 m; suite 100 s
Ruling 15: park trees ≈ 1,200 (dense groves over ~60% of the lawn, open lawns ~40%), dojo garden ≈ 14 trees — the user asked for a lush park; 300 trees read as sparse — and the park's trees get their own budget line (≤ 6,000 triangles, like the r11 frame) excluded from the old backdrop's 50,000 — cost if wrong: +≈3,600 triangles
Task 10: fix round 1 dispatched (resume implementer: Ruling 15) before review
Plan update (4e6a9e7): Tasks 12 (river vistas replace river-ends + river-ends-south) and 13 (Hanayashiki haunted house + panda neon) after Task 11; decisions 14–15 appended
Task 10: fix round 1 done (2682887; 333 passed; 1,200 park trees (40 willows), treeline ≤ 30° off the edge, 14 dojo trees; park cards 4,928 / 6,000 own line; world 734,521); overhead crown cover 22% — reads as woods from oblique views; accepted
Task 10: review dispatched (sonnet) in parallel with Task 11 (opus, BASE 2682887)
Task 10: review — spec ✅, quality Approved; 5 Minor + 1 ⚠️ (task-10-review.md)
Task 10: minor (for the final fix): memoize the park layout in build_layout (deepcopy) to win back ~10–15 s of the test run. Parked: no test for the cards "width" size branch (Task 12 may add); prepare helpers duplicated with mayoiga's (deliberate); ~45 MB PNGs (as the forest); `_line_strip` silent skip; dojo trees vs V2/V7 — check at integration
Task 10: complete (commits e144439..2682887, review clean)
Task 11: implementer NEEDS_CONTEXT (no change): with low cards only, 0° rays close (231 now open, all closable by ≥ 6 m cards; one due-south ray from the west lookout slips through X −470..−435 south of Z −780) but 3° rays cannot (18 m cards close up to 0.68°, 35 m up to 1.45°; closing 3° needs 61–119 m)
Ruling 16: option A — over bearings whose horizon (0°) is closed by slum cards, the 3° sightline may see sky (a low slum under open sky is what the user asked for; the check's purpose is that no ray reaches the ground disc's edge); let cards centred in the districts reach their ends into the strip X −470..−435 south of Z −780 to close the west lookout's due-south ray — cost if wrong: sky visible above the south at 3°+ (intended)
Task 11: resumed with Ruling 16
Task 11: implementer DONE_WITH_CONCERNS (8d9b2ee; 340 passed, suite ~250 s; 6,971 slum cards = 13,942 tris; old backdrop 30,050 → 27,014; total 745,427; adverts re-hung on ring-a-019, ring-a-063, ring-b-078 (north), visible from promenade points (added to the advert test); behind-district rows run across the strip X −470..−435 south of Z −780 (45 cards centred in it) to close the west lookout's 181–184°)
Ruling 17: accept the behind-district rows crossing the strip (they touch neither the road, the forest nor Yarol) and the advert test using the promenade points (the promenade is walkable now) — cost if wrong: one-line change in SLUM_ROWS
Task 11: review dispatched (sonnet) in parallel with Task 12 (opus, BASE 8d9b2ee)
Task 11: review — spec ✅, quality Approved; 5 Minor (task-11-review.md): long docstring line; no test pins slum cards to Z ≤ −160; recheck the relaxed bearings 100–260° after Task 12; suite ~250 s mostly from ~7,000 card occluders; Cutout overdraw unmeasured (check live)
Task 11: minor (for the final fix): bring the test run back down (memoize build_layout's park/slum work; register slum occluders per row segment instead of per card if that keeps the sightline closure)
Task 11: complete (commits 2682887..8d9b2ee, review clean)
Task 12: implementer DONE_WITH_CONCERNS (bd68a98; 346 passed; vistas cropped at row 568 (reaches Z +7..+9 so the levee and road meet the painted bank wall), centres Z −87/−86, haze strong-ish; triangles 745,427 → 743,263; live prune will include backdrop-river-ends)
Ruling 18: accept sky above the riverfront mid-rises at 3° on bearings 89°/271° (the horizon is closed; sky over mid-rise buildings is natural) and the crop at row 568 — cost if wrong: none
Task 12: review dispatched (sonnet) in parallel with Task 13 (sonnet, BASE bd68a98)
Task 12: review — spec ✅ (⚠️ haze Alpha sorting vs water: check live), quality Approved; 5 Minor (task-12-review.md): haze over the last 5 m of road/levee (tune live); slum cards 1–2 m from the cards' ends; test recomputes promenade_viewpoints per loop + uses private _by_bearing (final fix); dead RIVER_ENDS_* kept for stream stability; bank positions read by eye
Task 12: complete (commits 8d9b2ee..bd68a98, review clean)
Task 13: implementer DONE (6d11908; 347 passed; hanayashiki 16,182 + deco 66 tris; pandas face the site ~30° off west; trailer Sonnet — accepted)
Final review: dispatched (opus) on main..6d11908 in parallel with Task 13's review
Task 13: review — spec ✅, quality Approved; 4 Minor (task-13-review.md): widen the atlas-check window only for the panda (river cards' ±120 px spills out of their slots) — final fix; no test that sign-obake stands in front of the storefront; hana_deco excluded from the closed-solid check (fine); small panda on posts 3.25 m over the landing — check live
Task 13: complete (commits bd68a98..6d11908, review clean)
Plan update (4a5ab7f): Task 14 (arcologies NW beyond Tokyo Tower, central removed) — dispatched after the final review returns (the final reviewer is reading the worktree)
Final review: With fixes — 0 Critical, 1 Important (I-1: test_every_occluder_is_backed_by_geometry 104 s, cache bounds per owner), 12 Minor (final-review.md); expected live deletes: col-barrier-w/-e, backdrop-hanayashiki, backdrop-river-ends, backdrop-slum, backdrop-park, material tree; r13a-build.sh must include riverside; textures must be re-baked before the build
Ruling 19: the 850k cap stays on the build report (pre-refine, as decision 17 of r11 defined it; now 743,293); still cut the avoidable post-refine growth: Hanayashiki podium refine 10 and drop its hidden downward faces (M-1) — cost if wrong: coarser wear on the podium
Task 14: dispatched (implementer sonnet, BASE 6d11908) before the final fix (one fix dispatch after Task 14's review covers the final review + parked minors)
Task 9 prep: artifacts/asakusa01/r13a-build.sh (7 sectors incl. riverside; bakes surfaces and signs first)
Task 14: implementer DONE (6d49c35; arcologies at 291.5–324°, 2,290–2,430 m, Iwayato 310°; central dropped from the output (kept generated for keepouts); far_arcology/arcology surface unused, left; full suite not re-run after the sheets fix)
Task 14: review — spec ✅, quality Approved; 348 passed (287 s); 4 Minor (task-14-review.md): central still generated for keepouts (no effect today); heiron's card edge reaches Tokyo Tower's bearing (move to ~297–298°, final fix); haze bake untested; far_arcology/arcology surface unused (append-only)
Task 14: complete (commits 6d11908..6d49c35, review clean)
Final fix: dispatched (opus, BASE 6d49c35) — I-1, M-1..M-12, Task 6/12/13/14 parked minors
Final fix done (6d49c35..8f6535c, 9 commits; 354 passed in 169 s; occluder test 104.5 → 1.39 s; pre-refine 743,059, post-refine 856,711 (podium 19,604 → 7,128); heiron 297.5°; river-a/hanayashiki-deco atlases resized). M-6: only north-road-w010 returned — no group generates boxes in X −560..−438, Z 291..650, so it stays bare from the air
Ruling 20: fill the bare strip west of the north road (about X −600..−462, Z 291..650) — low city blocks if the V7 limit there allows ≥ 15 m, otherwise a grove of park tree cards on lawn; new stream; sightlines/V2/V7 green — the user looks at the world from the air (rooftop complaint) — cost if wrong: one more small group
Final fix: follow-up dispatched (resume fix implementer: Ruling 20)
Final fix follow-up done (874b427; 355 passed, 181 s; west-infill 136 blocks 15.1–31.8 m in X −620..−438, Z 240..1,030; pre-refine 745,399, post 859,051; old backdrop 29,188 / 50,000). Scoped re-review dispatched (sonnet)
Task 9 prep (read-only live): ws://localhost:54710/ connected; pre-touch diff of main (r12) manifest = 0 (no-op 2145); resoloop fork 0.1.0-preview.17.fork.20261016.g39db994 still installed
Final re-review: all addressed, no new Critical/Important (final-rereview.md); branch review clean
Task 9: merged si/r13a into main (da039c3); changed sectors = riverside backdrop roadway forest southbank dojo hanayashiki (others identical)
Task 9: 355 passed on main (185 s); r13a-build.sh started
Task 9: build EXIT=0 (7 sectors); totals pre 745,399 / post 859,051; new unlit: river_vista/arcology_a/forest_c/slum_a/yarol*/hana_deco Cutout 0.5 Front, park_a Cutout Double, river_haze Alpha ZWrite Off; exported RGBA alpha kept
Task 9: diff r13a create 295 / update 19 (relocations of wa_black, glow_white, kerb, slum-block tex, far_slum; recreate renderers named/ring-b; colliders) / delete 11 = backdrop-central, -hanayashiki, -park, -slum, -river-ends, col-barrier-w/-e, materials tree + far_arcology (+ its 2 textures) — all expected → apply --prune --yes; state copied
Task 9: apply 20:52:35–20:53:43: slots +92/±7/−11, components +134/±23/−2, assets 71; converged (re-apply 0, diff 0 no-op 2396, deletes-only 0); resoloop test 20/20
Task 9: captures r13a-{v6,v7,v8,v10,lookout-w,lookout-e,north,northwest,east,dojo,overview}.jpg: park/pond/groves, dojo, Hanayashiki tower+coaster, slum skyline, bank plants, bridge/promenade read as intended. Issues: camera `northwest` (−35, prom, −12) sees only a wall; from an elevated trial camera (−30, 70, 120) bearing 305 elev 3 fov 50 the arcologies stand behind Tokyo Tower but only as tall as the ~200 m ring towers in front, partly hidden — they do not read as megastructures; from the promenade the riverfront blocks hide the NW sky
Ruling 21: raise the arcology cards ×1.8 (Iwayato 1,080 m, Iwasaki 990, Heiron/Terraware 900, Shin-Tokyo-Denryoku/Chihaya 810, CFC 720; real 1–1.5 km arcologies 3–4 km away) so they rise well above the ring towers, keep the Tokyo Tower gap; camera `northwest` = (−30, 70, 120), bearing 305, elevation 3, fov 50 — the user asked for megastructures visible in the distance — cost if wrong: taller cards (no triangles added)
Task 9: Ruling 21 fix e3cfd29 merged 7568e10; backdrop rebuilt; diff = 2 mesh re-imports (arcology, skytree jitter); applied; converged; resoloop test 20/20; captures r13a-final-{northwest,dojo}.jpg
Task 9: records — r13a-report.md, ledger copy r13a-sdd-ledger.md

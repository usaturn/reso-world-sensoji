# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-nova-asakusa/docs/superpowers/plans/2026-10-11-asakusa01-wave4-integration.md

Plan commit: 8dfa225 (approved by the standing instruction, docs/asakusa01-nova-asakusa). Spec: docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r6 confirmed). Code repo: /workspaces/reso-world/worlds/asakusa01 (local git, main 28b57ed at start). Started 2026-10-11 22:11 JST.

Child issue sources: #82 completion report issuecomment-6109311501 (read 22:12 JST), D-report.md / D-review.md in worlds/asakusa01-D. Head si/D 2c50925 (based on 28b57ed, worktree clean). merge-tree main↔si/D clean. Docs branch docs/asakusa01-D 9decd6d (2 commits on f08e7d7).

## Pre-flight scan

| Pair / task | Produces vs consumes | Found |
|---|---|---|
| Task 1 ↔ Task 2 | merge brings signs.textures() +2 rows, far_ads.CAMPAIGNS +2, new facade-paint params | Task 2 must bake signs (22 → 26 images) and surfaces before any build; plan says so |
| Task 2 ↔ Task 3 | 5 sectors rebuilt; 7 keep wave-3 exports | Task 2 assembly-hash check guards the 7; Task 3 checks diff counts against D's expectation (creates: 2 objects + providers, deletes 0, relocate 1) |
| Task 3 ↔ Task 4 | capture copy of the manifest with extra cameras | capture copy must be regenerated if Task 4 fixes anything (plan says redo Task 2/3 for that part) |
| Task 1 text | pytest 195 = 185 + 10 | consistent with D report |
| Task 2 text | objects 343 = 341 + 2; tris 683,908 = 669,600 + 14,308 (sum of D's per-sector deltas: 0 + 208 + 14,004 + 24 + 72 = 14,308) | arithmetic checked |
| Task 5 ↔ Task 6 | final review before close of #82 | #82 closes in Task 6 after live + review |

Ruling: the merge is done by the controller; its diff is reviewed by a fresh sonnet task reviewer; fatal findings go to a fix subagent on main — Why: same as waves 1–3; D's session is finished and already had an opus review (Ready) — Cost if wrong: a merge slip reaches the final review instead.
Ruling: the per-merge report file is the controller's merge log — Why: no implementer subagent — Cost if wrong: the reviewer verifies the claims against the diff anyway.
Ruling: build only backdrop, precinct, nakamise, overhead, props on merged main (D's worktree exports not copied); the other 7 keep wave-3 exports after an assembly-hash comparison with 28b57ed — Why: export matches merged code; old exports diff as no-op so skipped sectors must be proven unchanged — Cost if wrong: a skipped sector silently misses a change (the hash is the guard).
Ruling: D review Minors M-1..M-7 are not fixed unless the captures show them as fatal — Why: user policy (fix fatal findings only) — Cost if wrong: small visual overlaps stay for the user to point out.

## Tasks
Task 1: merge 5a0bdc9 (no conflict; tree identical to si/D); pytest 195, ruff ok (log task-1-merge-log.md); review task-1-review.md (sonnet) Spec ✅, Approved
Task 1: minor (deferred): overhead.street_cables draws one more rng.choice in the cables stream, shifting later draws of that stream (intended redo of 4a M-7; only the street cables, which are rebuilt and tested)
Task 1: minor (deferred): tests/test_garlands.py imports a private helper from tests/test_backdrop.py
Task 1: minor (deferred): PROPS_BUDGET comment carries a triangle figure that goes stale
Task 1: minor (deferred): props_assemblies looks shop masses up by name and raises a bare KeyError if renamed
Task 1: minor (deferred): precinct.py docstring wraps one line short (cosmetic)
Task 1: ⚠️ pytest/ruff trusted from the controller run (controller ran them: 195 passed, ruff ok)
Task 1: complete (commits 28b57ed..5a0bdc9, review clean)
Task 2: assembly hash 5a0bdc9 vs b236fb0 (= 28b57ed code): SAME fair, gate, hondo, hozomon, plaza, riverside, traffic; CHANGED backdrop, nakamise, overhead, precinct, props (52 → 54). facade-paint is used only by bldg_paint → nakamise. Image hashes before bake saved (si-archive/wave4-reviews/images-before-bake.sha256)
Task 2: bake 22:15:52–22:16:23 (before the builds; corrected from "22:27" per final review M-1) — signs 22 → 26 (far-ad-rokku-tall/-wide, holo-goldfish, incense-smoke new), textures changed only facade-paint albedo/normal (bldg_paint → nakamise only); all other images byte-identical
Task 3: live ws://localhost:65098/ (same session, already open); resoloop 0.1.0-preview.17.fork.20261009.g84c7932; doctor ok (flux-sdk/managed-data/log warnings as before); pre-touch diff with wave3-content: 0 changes, 1931 no-ops (diff-wave4-pretouch.json)
Task 2: wave4-build.sh 22:15:52–22:22:59 (builds 22:16:25–, exports –22:22:46) EXIT=0. Builds: backdrop 14/19,004, precinct 3/36,000, nakamise 77/105,344, overhead 44/48,136, props 54/315,226 (coloured == ao.baked each). Exports ok (warnings same kinds as wave 3). validate ok, issues 0. World 343 objects, 683,908 tris (= D report). Assets mesh 231 / texture 122; UnlitMaterial 26, Light 11, BoxCollider 86, Spinner 4, Wiggler 8
Task 2: manifest diff vs wave3-content: slots 668 → 678 (+10, −0), re-parented 1 (wa_paper provider overhead → nakamise); components +22 (StaticTexture2D 4, UnlitMaterial 4, AtlasInfo/UVAtlasAnimator/TimeIntDriver 3 each, StaticMesh 2, MeshRenderer 2, Panner2D 1), −0; changed MeshRenderers 11 (backdrop-named, gojunoto-antenna, bldg-outer-w04, nakamise-e1..e4/w1..w4: material lists) (si-archive/wave4-reviews/manifest-diff-wave3-wave4.txt)
Task 2: complete (no code commits; build + offline checks match D's report)
Task 3: diff (diff-wave4.json): creates 85 (slots 10, components 22, assets 53), updates 12 (11 renderers + 1 slot relocate wa_paper), deletes 0, no-ops 1872. Asset imports 53 = 6 new (4 tex, 2 mesh) + 47 re-imports: nakamise 26 (shop rows 8, bldg 16 = top windows 10 + tint only 2 + AO only 4, blades 2 AO only), overhead 10 (cables 8, lanterns-02, holo-garland-02), gojunoto 2, backdrop-named, facade-paint 2, props Meshy 6 (black-car, e3-3-vendor-droid, fujin, raijin, rickshaw-1, tout: export tangent jitter; no StaticMesh create/delete, owners unchanged)
Task 3: apply 22:23:51–22:24:52 (no --prune): slots created 10 / updated 1 / deleted 0; components added 22 / updated 58 / deleted 0; assets imported 53
Task 3: inspect: holo_smoke UnlitMaterial Additive/ZWrite Off/Front + Panner2D _speed (0,-0.05) (offset moving); holo_goldfish UnlitMaterial Additive + AtlasInfo 4x4/16 + UVAtlasAnimator + TimeIntDriver (frame advancing); wa_paper PBS_VertexColorMetallic Reso_1C8D4 now under Asakusa01_Nakamise/Blender_Providers, referenced by nakamise-e1 and lanterns-01 renderers; maneki-neko e1/e3 still share StaticMesh Reso_209BE (as wave 3)
Task 3: re-apply all 0; diff after 0 changes / 1969 no-ops; resoloop test ok 14/14
Task 3: complete
Task 4: wave4-capture.json (10 base + goldfish, jokoro, rokku, pagoda-top); 14 captures 22:27–22:29 all ok, mean luminance 48–96. V2 trunk clear of lanterns/garland (vs wave3-v2), thin street cables cross (D M-2). Goldfish holo visible over tub, smoke ribbon over jokoro, Rokku screens (CASINO, IDOL LIVE), antenna dishes + aviation lights visible. No missing/inverted/black objects → no fixes. Motion (smoke direction, goldfish, lattice flicker M-5, smoke fold M-6, lantern vs board M-1) left to the user's walk
Task 4: complete (no fixes)
Task 5: final review dispatched 22:31 (opus, background); Task 6 in parallel: docs merge 2f20c83, Spec r7 42bf53b, wave4-report.md draft, wave4-live-results.md, wave4-content/ copy (22:35)
Task 5: final review (opus, 22:31–22:47) wave4-final-review.md: With fixes — Critical 0, Important 1, Minor 3; no code or live fixes
Task 5: I-1 offering box (Spec 4.1/5.2) never built and nobori decision (4a) missing from Spec 11 — Ruling: record both in r7 item 7 (417b149) and ask the user whether to build the offering box; do not build it in this wave — Why: user policy fixes fatal findings only; the reviewer says 8.3 is not blocked; building is a new design item the user should choose — Cost if wrong: the user asks for it and a one-sector follow-up build/apply is needed
Task 5: M-1 records (bake time, bldg 16 + blades 2, AO-only re-imports in r7 item 9, 10 buildings got windows) — fixed in ledger, wave4-live-results.md, Spec r7 (417b149), wave4-report.md
Task 5: M-2 shared-mesh inspect was on maneki-neko (no re-import) — wave4-live-results.md now states the re-imported owners (vendor droid, rickshaw) kept their StaticMesh and the evidence
Task 5: M-3 smoke thin — smoke density/width added to the user's checks (wave4-report.md)
Task 5: triage: ledger deferred minors 5 and D-review Minors 7 — none to fix before closing (D M-7 fixed-count test noted for next touch)
Task 6: cleanup 22:46 — worktrees worlds/asakusa01-D and .worktrees/asakusa01-D removed, branches si/D (2c50925) and docs/asakusa01-D (9decd6d) deleted after ancestor checks; main content intact; nothing to archive from D's worktree (its Cycles previews were in D's session scratchpad)
Task 5: scoped re-review (sonnet) si-archive/wave4-reviews/final-rereview.md: all findings ADDRESSED; 2 low new issues in wave4-report.md (old build time on :25, r7 SHA on :5) fixed
Task 6: plan completed in docs branch; world records committed

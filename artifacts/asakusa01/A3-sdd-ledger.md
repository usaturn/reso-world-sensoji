# SDD ledger — plan: /workspaces/reso-world/.worktrees/asakusa01-A3/docs/superpowers/plans/2026-10-11-asakusa01-a3-gate-hondo-signs.md

Plan commit: 254ea14 (docs/asakusa01-A3). Spec: docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md (r4, same doc worktree).
Code: world local Git (no remote), branch si/A3, worktree /workspaces/reso-world/worlds/asakusa01-A3, base main 5e5fbfe.
Note: worlds/asakusa01 is now a local Git repo, so the normal commit-based SDD applies (not the snapshot method of stage 1).
Started 16:31 JST (着手), plan written 16:52, SDD start 16:53.

## Pre-flight scan

| Rows | Produces / consumes | Found |
|---|---|---|
| T1 -> T2 | T1 produces signage.ATLASES["holo-sponsors"], signage.SPONSORS (3), material "holo_sponsor"; T2 hozomon.sponsor_parts consumes all three | names and arity match |
| T2 -> T3 | T2 produces gate.sign_assemblies(m, stand) returning [post, guide, nakamise]; T3 replaces the whole function with band prepended (T2 body verbatim inside) | consistent |
| T1 / T2 / T3 share tests/test_signage.py | T1 edits the cell test tuple; T2 adds imports (build_layout, SECTORS, sector_assemblies) + FLOATING/HOLO_CLEARANCE + one test; T3 appends one test using those imports and math (already imported) | consistent |
| T1 self | test extension -> AttributeError RED; Steps 3-4 code; Step 7 expects 148 (no new test function) | consistent |
| T2 self | RED = empty set assert; layout commit alone leaves test_every_layout_mass_is_built_exactly_once failing (documented in plan); final 149 = 148 + 1 | consistent |
| T3 self | RED = KeyError; final 150 | consistent |
| Global constraints | no random streams, shared-file commits split, holos named, no .resoloop/ change | no conflicts |

No rulings needed before Task 1.

## Tasks
Task 1: implementer sonnet 16:53-16:56, commits 44a0df2 48804d5 (148 passed, ruff clean); review dispatched (sonnet) on review-5e5fbfe..48804d5.diff
Task 1: review (sonnet, 16:57) Spec ✅, Approved, no Critical/Important
Task 1: minor (deferred): _orbit satellite ring[20] sits on the planet's right edge, barely visible (cosmetic)
Task 1: minor (deferred): sponsor_holos text = (h, w - pad) tuple reads poorly; two named edges would be clearer
Task 1: minor (deferred): Box alias defined mid-file instead of beside RGB
Task 1: complete (commits 5e5fbfe..48804d5, review clean)
Task 2: BASE 48804d5; implementer sonnet dispatched 16:57
Task 2: implementer done 16:58, commits 5a02840 61e6de1 (149 passed, ruff clean); review dispatched (sonnet)
Task 2: review (sonnet) Spec ✅, Approved, no Critical/Important
Task 2: minor (deferred): hozomon.py module docstring still says "stage 4 adds the sponsor holograms near them" (stale)
Task 2: minor (deferred): layout.py plaza-guide-stand masses.append line ~121 chars (ruff selection F,E9 does not check E501; plan text verbatim)
Task 2: minor (deferred): gate_assemblies next(...) raises bare StopIteration if the stand mass is ever dropped (layout always creates it)
Task 2: complete (commits 48804d5..61e6de1, review clean)
Task 3: BASE 61e6de1; implementer sonnet dispatched 16:59
Task 3: implementer done 17:01, commit 5240bde (150 passed, ruff clean); review dispatched (sonnet); Task 4 build started in parallel
Task 3: review (sonnet) Spec ✅, Approved, no Critical/Important
Task 3: minor (deferred): test_lantern_bands inner face is exactly the waist radius (passes on the 1e-6 tolerance); a comment would explain the flush fit
Task 3: minor (deferred): band placement repeats the lantern's own arithmetic (gate y0 + HEAD - 0.4; hondo _lantern_beam called twice); the test catches drift
Task 3: minor (deferred): hondo.py import grouping (fittings, signage) beside (shapes, wa)
Task 3: complete (commits 61e6de1..5240bde, review clean)
Final review: opus dispatched 17:02 on review-5e5fbfe..5240bde.diff
Controller: Task 4 build/export/validate 17:01-17:02 (matches plan: gate [10,10102,15978], hozomon [7,18706,32246], hondo [6,15406,37066]; validate ok, mesh 154 tex 34, Unlit 4, Panner2D 2, Light 11); previews re-rendered 17:03. Merge-tree: A2 conflicts in tests/test_signage.py, A4 in signs.py (import line + textures()); C1/C3 clean. A4 3c3fd1d garlands: 0 contacts within 5 cm of A3 holos (read-only probe).
Final review (opus, 17:00-17:12): Ready to merge: Yes. Critical 0, Important 0, Minor 7. Own checks: A3 alone 150 passed; A3 + C1 + C3 + A2 + A4 merged in a temp clone 168 passed (A2/A4 trivial conflicts resolved keeping both); mutation checks detected.
Final: Ruling: no fix wave — no Critical/Important; the owner's policy fixes fatal findings only — cost if wrong: a minor stays until stage 7 or the integrator
Final: minor (deferred): test_floating_holograms margin to ground-ring is 9 cm (RING_SLOPE 0.00065 makes it fail falsely); exclude ground-ring/site-ground if stage 7 touches the ring
Final: minor (deferred): merge conflicts — A2 tests/test_signage.py (imports, constants, tail tests), A4 signs.py import of signage (A3 rewrapped it) + textures(); keep both and merge the import into one statement (two imports → ruff F811)
Final: minor (deferred): A4 holo-garland-01 at Z 19.86 hangs under the NAKAMISE hologram (0.64 m gap); check V2 composition and Additive legibility against the sky
Final: minor (deferred): the guide's lower panel (1.45-2.05 m) is at head height beyond the stand's collider (walk-through hologram)
Final: minor (deferred): from the spawn the south-facing guide is seen ~72° off-axis (V1 45°); kept for the ↑ direction
Final: minor (deferred): hozomon.py module docstring stale (Task 2 carry-over)
Final: minor (deferred): tell B4 the guide hologram's occupied range (layout holds only the stand box)

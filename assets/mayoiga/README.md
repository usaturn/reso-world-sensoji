# Mayoigamori card images (asakusa01 r11)

- `source/`: the originals.
  - 10 images made by the user with ChatGPT on 2026-10-22 (banyan, bat-flower, cape-sundew, cobra-lily, dolls-eyes,
    hydnora, pelican-flower, rafflesia, stapelia, titan-arum), following `docs_draft/2026-10-22-asakusa01-mayoiga-chatgpt-prompts.md`.
  - 5 images rendered in Blender by `tools/forest_cards.py`: `tree`, `pitcher`, `flytrap` (1024 x 1536), `treeline-a`
    (seed 11), `treeline-b` (seed 23) (4096 x 1024).
- `cards/` and `cards.json`: the sources fitted into atlas slots by `tools/prepare.py` (committed output).
- `modeling/asakusa01/mayoiga.py` is the catalogue; `mayoiga_bake.py` bakes `forest-a` / `forest-b` (4096 x 4096).

Rebuild:

    B=worlds/asakusa01/.resoloop/blender-system-python    # or any Blender 4.x
    $B -b --factory-startup --python assets/mayoiga/tools/forest_cards.py -- asset=tree out=<dir> samples=64
    # asset=pitcher | flytrap | treeline (seed=11 -> treeline-a, seed=23 -> treeline-b; the treeline takes about an hour)
    # copy the PNGs (not the .json) into source/ as tree.png, ..., treeline-a.png, treeline-b.png
    uv run python assets/mayoiga/tools/prepare.py
    uv run python -m modeling.asakusa01.signs

`prepare.py` leaves every `source/` file as rendered. It clears the alpha right of x 3515 of `treeline-b` (floating leaf
masses beyond the last trunk's crown; `CLEAR_RIGHT`) and keeps a 16 px transparent margin on all four sides of each slot.

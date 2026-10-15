# asakusa01 B3: Meshy の操作の記録

Issue #77（親 #69）。Plan: create-reso-world の `docs/superpowers/plans/2026-10-11-asakusa01-b3-meshy-generation.md`（ブランチ `docs/asakusa01-B3`）。

- 作業領域: `/workspaces/reso-world/worlds/asakusa01-meshy/`（Git 外。原本の GLB・operation.json・journal・描画。消さない）
- wrapper: ワールド同梱の `.agents/skills/meshy-resoloop/scripts/meshy.py`（meshy-cli 0.4.0）。ResoLoop 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1
- モデル: `meshy-6`。料金は 2026-10-11 05:10 JST に公式（https://docs.meshy.ai/en/api/pricing）で確認: preview 20、refine（2K/4K）10。`latest` は meshy-7.1 で同額
- 予算: 上限 900（Spec D-6）。残高の照会（`balance`）は利用者の指示が無いので行っていない。下表のクレジットは公式料金からの計算
- 生成物の権利: 利用者は Meshy の有料プラン（2026-10-11 に利用者が回答）。規約は `assets/meshy/TERMS.md`

## 利用者の承認

| 時刻（JST） | 承認した内容 | 件数・クレジット | 承認後の残り |
|---|---|---|---|
| 10-11 05:14 | `fujin-preview`（試しの 1 種）。あわせて convert の culling の損失を了承、プランは有料と回答 | 1 件・20 | 880 |
| 10-11 05:18 | A: `fujin-refine`、B: 残り 19 種の preview | 20 件・390 | 490 |
| 10-11 12:13 | C: 14 種の refine、D: 5 種の preview のやり直し（`-preview-r2`）。E: wrapper の convert の代わりに `finish.py` で変換（法線マップの `uv_map` を既定の UV に戻す） | 19 件・240 | 250 |
| 10-11 12:22 | F: やり直し 5 種の refine | 5 件・50 | 200 |
| 10-11 13:25 | 穴の多い 3 種（人形焼き・門松・ジャンクパーツ）に Blender の Voxel Remesh を使う（課金なし） | — | 200 |

## 形の確認（preview）

| 対象 | 判定 | メモ |
|---|---|---|
| fujin | 可 | 角のある鬼、肩に風袋のような布、腕の機械の関節、岩の台座 |
| raijin | 可 | 太鼓は背中の輪ではなく腰回りに並ぶ。撥を持つ |
| vendor-droid | 可 | 浴衣・鉢巻き、顔はバイザー |
| tout-droid | 可 | 看板を掲げる機械の体。法被は目立たない |
| rickshaw-droid | 不可 → r2 | 自転車型の輪タクになった（ドロイドが引く人力車ではない） |
| drone | 可 | 4 枚羽根、脚、カメラ |
| aircar | 不可 → r2 | 後ろに車輪が 1 つ付いた崩れた形 |
| black-car | 可 | セダン。長さの向きが X（正面は -X）なので yaw 90 |
| maneki-neko | 可 | |
| mask-rack | 可 | 枠にお面が並ぶ |
| bokken-stand | 可 | 樽型ではなく板型の陳列。店先の壁に沿って置ける |
| okoshi-display | 可 | 段の上に箱、下に袋 |
| ningyoyaki-display | 可 | 波形の背板の付いた陳列台 |
| kadomatsu | 不可 → r2 | 竹が 2 本で斜めの切り口が無い |
| jokoro | 可 | 屋根付きの香炉と台座 |
| omikuji-kiosk | 可 | 屋根付きの箱型の機械 |
| prize-shelf | 不可 → r2 | 屋根付きの屋台まるごとになった（B1 の屋台と重なる） |
| goldfish-tub | 不可 → r2 | 水槽の両脇に大きな塊 |
| stall-griddle | 可 | 屋根付きのたこ焼きの屋台車 |
| junk-pile | 可 | パレットの木箱にジャンク |
| rickshaw-droid（r2） | 可（妥協） | 幌付きの 4 輪の車。自転車型ではなくなったが 2 輪の人力車ではなく、ドロイドは座席の陰で目立たない |
| aircar（r2） | 可（妥協） | 車輪の付いたスポーツカー型（"no wheels" は守られず）。スカイツリーの周りの遠くを飛ぶので許容 |
| goldfish-tub（r2） | 可 | 低い台の上の水槽に金魚とポイ |
| prize-shelf（r2） | 可 | 小さな屋根の付いた 4 段の棚に景品 |
| kadomatsu（r2） | 可 | 藁の籠に高さ違いの竹 3 本と枝。切り口の斜めは弱い |

## 不具合と手当て

- wrapper の `convert` が、法線マップ付きの GLB をすべて `tangent_normal_active_uv_required` で拒否する。Blender 5.0.1 の glTF 取り込み（`io_scene_gltf2/blender/imp/material_utils.py`）が Normal Map ノードに必ず `uv_map = 'UVMap'` を入れ、wrapper（`meshy_blender.py` の `adapt_material`）は `uv_map` が空であることを求めるため。`fujin-refine` で確認。create-reso-world の `scripts/meshy_blender.py` も同じ検査。既存の fixture テストには法線マップが無いので見つかっていなかった。起票は利用者の指示を待つ
- 手当て（10-11 12:13 に利用者が承認）: `assets/meshy/tools/finish.py` が wrapper の `preflight`・`adapt_material` をそのまま使い、`uv_map` が有効な UV と同じ名前の Normal Map だけ空に戻す
- Meshy の albedo は GLB の中で JPEG。Blender の `Image.save()` は packed の画像を元の形式のまま書くので、画素を新しい画像に写してから保存する（albedo は JPEG 品質 95、ほかは PNG）

- 1 回目の仕上げ（Decimate だけ）では、小物（5,000 三角形、元の約 0.4%）に暗いひび割れが出た。原因は形の隙間: glTF は UV の継ぎ目ごとに頂点を分けて持つので、Meshy のメッシュは UV の島ごとの破片（屋台の調理機材で縁の辺 110,504 本）として取り込まれ、Decimate で島の縁が別々に縮む。取り込みの `merge_vertices` は法線の違う頂点を結合しないので効かない。同じ位置の頂点を 1e-6 で溶接すると縁の辺は 0 になる（削減後も 1 つの閉じた形）
- 削減後に Meshy の UV を残すと文字やロゴがにじむので、削減した形に新しい UV（Smart UV Project）を付け、元の高ポリから Cycles の selected-to-active で albedo・metallic・roughness・emission（Emission シェーダ経由）と接空間の法線を焼き直す。glTF 由来のカスタム法線は削減後に消し、40° で平滑化する。比較の描画は屋台の調理機材で 5 通り行った（Decimate だけ、新しい UV、元の UV で焼き直し、頂点の結合の指定、溶接） 発光マップは、焼いた最大値が 32/255 未満（Meshy の元がほぼ黒）の 14 種では捨てた。発光マップが残るのは人形焼き・招き猫・エアカー・金魚すくい・客引きドロイド・お面の陳列の 6 種（Plan の K-18）

- 人形焼き・門松・ジャンクパーツは形の穴（トンネル）が多く、溶接後の Collapse がそれぞれ 5,094・5,198・43,174 三角形で止まる（穴の数は門松で約 400、ジャンクパーツで約 4,200。比率を下げても平面の溶解を重ねても変わらない）。利用者の承認を得て、この 3 種だけ削減の前に Blender の Voxel Remesh（高さの 0.8%・0.8%・1.5%）で穴を閉じた

## 操作の一覧

`uv run --no-project python assets/meshy/tools/meshy_log.py` の出力（10-11 13:56 時点）。

| 送信（JST） | operation | 種類 | task ID | 状態 | download | クレジット | 累計 | 残り |
|---|---|---|---|---|---|---|---|---|
| 10-11 05:15:15 | `fujin-preview` | text | `01a12774-9b74-755e-a854-63b6f6593b31` | SUCCEEDED | completed | 20 | 20 | 880 |
| 10-11 05:18:58 | `fujin-refine` | refine | `01a12778-03eb-7209-afa5-577132bdeb48` | SUCCEEDED | completed | 10 | 30 | 870 |
| 10-11 05:19:00 | `raijin-preview` | text | `01a12778-08f6-761c-a491-0902a7bbe21e` | SUCCEEDED | completed | 20 | 50 | 850 |
| 10-11 05:19:02 | `vendor-droid-preview` | text | `01a12778-13a5-71f7-b14e-4c4ea6fd4383` | SUCCEEDED | completed | 20 | 70 | 830 |
| 10-11 05:19:05 | `tout-droid-preview` | text | `01a12778-1e57-7556-bab9-e36cbc39dc43` | SUCCEEDED | completed | 20 | 90 | 810 |
| 10-11 05:19:08 | `rickshaw-droid-preview` | text | `01a12778-293e-7740-aae4-c28f0d93f442` | SUCCEEDED | completed | 20 | 110 | 790 |
| 10-11 05:19:11 | `drone-preview` | text | `01a12778-366c-768d-9438-6a50522cd3a6` | SUCCEEDED | completed | 20 | 130 | 770 |
| 10-11 05:19:14 | `aircar-preview` | text | `01a12778-42af-7079-a513-ddd2a13a5c53` | SUCCEEDED | completed | 20 | 150 | 750 |
| 10-11 05:19:18 | `black-car-preview` | text | `01a12778-4ef1-772b-a7e2-570bf3f44a8e` | SUCCEEDED | completed | 20 | 170 | 730 |
| 10-11 05:19:21 | `maneki-neko-preview` | text | `01a12778-5add-70ef-a96b-b5a097f15926` | SUCCEEDED | completed | 20 | 190 | 710 |
| 10-11 05:19:24 | `mask-rack-preview` | text | `01a12778-66c8-7613-abe2-8e2e60f61e0f` | SUCCEEDED | completed | 20 | 210 | 690 |
| 10-11 05:19:27 | `bokken-stand-preview` | text | `01a12778-7301-710d-9fd8-9d90697ef002` | SUCCEEDED | completed | 20 | 230 | 670 |
| 10-11 05:19:29 | `okoshi-display-preview` | text | `01a12778-7d84-71ce-ac69-6fa921e02c94` | SUCCEEDED | completed | 20 | 250 | 650 |
| 10-11 05:19:32 | `ningyoyaki-display-preview` | text | `01a12778-88ba-70ec-9fd3-fb362268d193` | SUCCEEDED | completed | 20 | 270 | 630 |
| 10-11 05:19:36 | `kadomatsu-preview` | text | `01a12778-9764-752d-9a15-d6a1eb84778a` | SUCCEEDED | completed | 20 | 290 | 610 |
| 10-11 05:19:39 | `jokoro-preview` | text | `01a12778-a38f-7319-9a1b-4363e9095571` | SUCCEEDED | completed | 20 | 310 | 590 |
| 10-11 05:19:42 | `omikuji-kiosk-preview` | text | `01a12778-aebc-7494-83a2-7ef2bfb90fe0` | SUCCEEDED | completed | 20 | 330 | 570 |
| 10-11 05:19:45 | `prize-shelf-preview` | text | `01a12778-b903-72f3-b303-6c7114beff89` | SUCCEEDED | completed | 20 | 350 | 550 |
| 10-11 05:19:48 | `goldfish-tub-preview` | text | `01a12778-c442-72cb-b906-b5f9bf9f885f` | SUCCEEDED | completed | 20 | 370 | 530 |
| 10-11 05:19:50 | `stall-griddle-preview` | text | `01a12778-cf19-72bb-b32e-edbe01b681da` | SUCCEEDED | completed | 20 | 390 | 510 |
| 10-11 05:19:53 | `junk-pile-preview` | text | `01a12778-daa6-76a1-86b8-723f565c63b8` | SUCCEEDED | completed | 20 | 410 | 490 |
| 10-11 12:13:33 | `raijin-refine` | refine | `01a128f3-945e-7118-80f8-9e1b6432e1cf` | SUCCEEDED | completed | 10 | 420 | 480 |
| 10-11 12:13:35 | `vendor-droid-refine` | refine | `01a128f3-9b02-7222-8eed-d8d440c894c3` | SUCCEEDED | completed | 10 | 430 | 470 |
| 10-11 12:13:37 | `tout-droid-refine` | refine | `01a128f3-a1a7-74fb-9b0a-afbd51438323` | SUCCEEDED | completed | 10 | 440 | 460 |
| 10-11 12:13:38 | `drone-refine` | refine | `01a128f3-a875-767f-98c8-7ed7f149af03` | SUCCEEDED | completed | 10 | 450 | 450 |
| 10-11 12:13:40 | `black-car-refine` | refine | `01a128f3-af33-7556-9aef-ad7dac464e6a` | SUCCEEDED | completed | 10 | 460 | 440 |
| 10-11 12:13:42 | `maneki-neko-refine` | refine | `01a128f3-b5b6-741d-94bb-f37c2e494291` | SUCCEEDED | completed | 10 | 470 | 430 |
| 10-11 12:13:44 | `mask-rack-refine` | refine | `01a128f3-bc44-738c-8a75-fd8de738e1e3` | SUCCEEDED | completed | 10 | 480 | 420 |
| 10-11 12:13:45 | `bokken-stand-refine` | refine | `01a128f3-c324-7095-88d5-fe4afaf12d11` | SUCCEEDED | completed | 10 | 490 | 410 |
| 10-11 12:13:47 | `okoshi-display-refine` | refine | `01a128f3-ca04-72ae-9c13-d2af7b19cd51` | SUCCEEDED | completed | 10 | 500 | 400 |
| 10-11 12:13:49 | `ningyoyaki-display-refine` | refine | `01a128f3-d0c6-71b2-8c84-0a94d9f30e35` | SUCCEEDED | completed | 10 | 510 | 390 |
| 10-11 12:13:50 | `jokoro-refine` | refine | `01a128f3-d771-727b-a9d1-b086e0460e8d` | SUCCEEDED | completed | 10 | 520 | 380 |
| 10-11 12:13:52 | `omikuji-kiosk-refine` | refine | `01a128f3-de19-75e9-be10-1642bc173e1b` | SUCCEEDED | completed | 10 | 530 | 370 |
| 10-11 12:13:54 | `stall-griddle-refine` | refine | `01a128f3-e49f-7799-8ffb-bbb3d662bb10` | SUCCEEDED | completed | 10 | 540 | 360 |
| 10-11 12:13:56 | `junk-pile-refine` | refine | `01a128f3-eb5a-77ca-9934-140ce3f035e3` | SUCCEEDED | completed | 10 | 550 | 350 |
| 10-11 12:13:57 | `rickshaw-droid-preview-r2` | text | `01a128f3-ef7a-703f-af9b-38808e7e37ee` | SUCCEEDED | completed | 20 | 570 | 330 |
| 10-11 12:13:59 | `aircar-preview-r2` | text | `01a128f3-f955-7293-ab96-b441be60d478` | SUCCEEDED | completed | 20 | 590 | 310 |
| 10-11 12:14:02 | `goldfish-tub-preview-r2` | text | `01a128f4-02ba-75e9-bbe0-32c4622f7b97` | SUCCEEDED | completed | 20 | 610 | 290 |
| 10-11 12:14:04 | `prize-shelf-preview-r2` | text | `01a128f4-0d0b-7700-8315-5ec3e92f5fcb` | SUCCEEDED | completed | 20 | 630 | 270 |
| 10-11 12:14:07 | `kadomatsu-preview-r2` | text | `01a128f4-1655-71cf-a6c2-a4cdbf5e13f0` | SUCCEEDED | completed | 20 | 650 | 250 |
| 10-11 12:22:49 | `rickshaw-droid-refine` | refine | `01a128fc-0ebe-7614-8d92-ae172ad0a327` | SUCCEEDED | completed | 10 | 660 | 240 |
| 10-11 12:22:51 | `aircar-refine` | refine | `01a128fc-15ba-7278-bef1-a16fbba51208` | SUCCEEDED | completed | 10 | 670 | 230 |
| 10-11 12:22:53 | `goldfish-tub-refine` | refine | `01a128fc-1ccf-710b-b4b6-2215f108df0c` | SUCCEEDED | completed | 10 | 680 | 220 |
| 10-11 12:22:54 | `prize-shelf-refine` | refine | `01a128fc-23d7-70a8-87cf-8fa2b2fb4347` | SUCCEEDED | completed | 10 | 690 | 210 |
| 10-11 12:22:56 | `kadomatsu-refine` | refine | `01a128fc-2abd-7399-a338-7f8201607136` | SUCCEEDED | completed | 10 | 700 | 200 |

合計 45 件、700 クレジット（上限 900、残り 200）

## 送った prompt（text の操作）

| operation | prompt |
|---|---|
| `fujin-preview` | A full-body temple guardian statue of Fujin, the Japanese wind god, reimagined as a cyborg: muscular green-skinned demon with a fierce face and small horns, holding a huge billowing wind bag over his shoulders, standing in a dynamic pose on a low rock base. Mechanical joints at the shoulders, elbows and knees with exposed metal pistons and cables, glowing cyan eyes. Painted lacquered wood and aged bronze finish, Japanese Buddhist sculpture style with cyberpunk prosthetics. |
| `raijin-preview` | A full-body temple guardian statue of Raijin, the Japanese thunder god, reimagined as a cyborg: muscular red-skinned demon with a fierce face and small horns, a ring of taiko drums on a frame behind his back, holding two drumsticks, standing in a dynamic pose on a low rock base. Mechanical joints at the shoulders, elbows and knees with exposed metal pistons and cables, glowing amber eyes. Painted lacquered wood and aged bronze finish, Japanese Buddhist sculpture style with cyberpunk prosthetics. |
| `vendor-droid-preview` | A humanoid shop vendor android standing upright, slender robot body with white ceramic plates and visible mechanical joints, wearing a traditional indigo Japanese yukata with a red obi sash and a twisted white hachimaki headband, a smooth face with a friendly LED visor, hands open in a welcoming gesture. Tourist souvenir street vendor in a cyberpunk Tokyo, full body. |
| `tout-droid-preview` | A humanoid street tout android, sturdy chrome and black robot body wearing a short red happi coat with a white crest pattern, one hand raising a glowing handheld sign paddle, the other hand beckoning, a head with a single horizontal LED eye strip. Cyberpunk Tokyo street barker, full body standing pose. |
| `rickshaw-droid-preview` | A traditional Japanese jinrikisha rickshaw with two large spoked wheels, a black lacquered body, a red padded seat and a folded black hood, pulled by a lean humanoid android runner gripping the two long shafts, the android wears a navy happi jacket and a straw hat and has mechanical legs. Cyberpunk Asakusa tourist ride, one combined object. |
| `drone-preview` | A compact quadcopter drone for a cyberpunk city, four ducted rotors on short arms, a rounded central body with a small LED advertising screen on the front and a camera pod underneath, white and orange livery, clean hard-surface design. |
| `aircar-preview` | A sleek four-seat flying car for a cyberpunk megacity, aerodynamic body without wheels, four vectored-thrust turbine pods at the corners, a dark tinted canopy, glowing blue light strips along the sides, metallic dark grey paint, hard-surface sci-fi vehicle. |
| `black-car-preview` | A long black luxury sedan used by a Japanese crime syndicate, glossy black paint, dark tinted windows, a chrome grille, slightly futuristic cyberpunk styling with thin red light strips, a small round family crest emblem on the doors, four wheels, realistic proportions. |
| `maneki-neko-preview` | A large Japanese maneki-neko beckoning cat figurine, white glazed ceramic body with a red collar and a golden bell, raised left paw, holding a gold koban coin, the eyes are glowing cyan LED lenses and the raised arm has a visible mechanical joint. Cyberpunk shop display ornament. |
| `mask-rack-preview` | A freestanding wooden display board with rows of Japanese festival masks hanging on it: fox, hyottoko, oni and okame masks redesigned as cyborg masks with circuit lines, metal plates and small glowing eye slits. Souvenir stall goods at a temple street. |
| `bokken-stand-preview` | A round wooden barrel rack holding about twelve Japanese wooden practice swords (bokken) standing upright, some are cyber bokken with glowing cyan blade edges and LED inlays. Souvenir shop display. |
| `okoshi-display-preview` | A tiered wooden shop display stand stacked with boxes and wrapped packages of kaminari-okoshi, square Japanese puffed rice crackers, red and gold paper wrapping with labels, small price tag holders. Traditional Japanese souvenir shop goods. |
| `ningyoyaki-display-preview` | A wooden shop counter display with trays of ningyo-yaki, small golden-brown Japanese sponge cakes shaped like pagodas, lanterns and doves, with stacked gift boxes wrapped in paper. Traditional Japanese street confectionery shop goods. |
| `kadomatsu-preview` | A Japanese kadomatsu New Year decoration: three diagonally cut green bamboo stalks of different heights standing in a woven straw base, with pine branches and plum sprigs, tied with straw rope, a thin LED strip wrapped around the bamboo. |
| `jokoro-preview` | A large bronze Japanese temple incense burner (jokoro) on a stone pedestal, an ornate roof-shaped lid with lion finials, four legs, green patina bronze, a cyberpunk retrofit with small exhaust fan vents and cables on the base. |
| `omikuji-kiosk-preview` | A cyberpunk fortune-telling kiosk for a Japanese temple: a red lacquered wooden cabinet shaped like a small shrine with a curved roof, a touchscreen panel, a slot that dispenses paper fortune slips, small LED trims and a palm payment pad. Freestanding machine. |
| `prize-shelf-preview` | A Japanese festival shooting gallery prize shelf: a tiered wooden stepped shelf covered with red cloth, loaded with toys, small robot figures, candy boxes, plush dolls and cyberpunk gadgets as prizes. Freestanding. |
| `goldfish-tub-preview` | A shallow rectangular goldfish scooping tub for a Japanese festival stall, a blue basin on a low wooden stand, glowing orange holographic goldfish in the water, a small control box with cables, paper scoops on the edge. |
| `stall-griddle-preview` | A Japanese festival food stall cooking cart: a takoyaki griddle with round molds on a steel cart, a gas burner, metal containers and sauce bottles, a small digital price display. Stainless steel and black iron, cyberpunk details. |
| `junk-pile-preview` | A heap of cyberpunk junk parts in a wooden crate tray for a lottery stall: broken circuit boards, cables, old cybernetic arms, robot heads, small monitors, gears and metal scraps. Detailed and grimy. |
| `rickshaw-droid-preview-r2` | A Japanese jinrikisha: a hand-pulled two-wheeled passenger cart, not a bicycle and without pedals. Two large spoked wheels side by side on one axle, a black lacquered carriage body with a red padded seat and a folded black hood, two long straight shafts reaching forward to the ground. A lean humanoid android in a navy happi jacket and a straw hat stands between the front ends of the shafts, holding them at waist height, ready to run. Cyberpunk Asakusa tourist ride, one combined object. |
| `aircar-preview-r2` | A sleek four-seat flying car, a closed aerodynamic body like a sports car with no wheels at all, hovering, four round vectored-thrust turbine pods mounted at the four corners of the body, a dark tinted canopy on top, glowing blue light strips along the sides, metallic dark grey paint. Clean symmetrical hard-surface sci-fi vehicle. |
| `goldfish-tub-preview-r2` | A goldfish scooping game for a Japanese festival stall: one shallow rectangular blue plastic tub on a low wooden stand, filled with water and many small orange goldfish visible inside the water, a few paper scoops resting on the rim, a small control box with a cable on one side. Simple and compact, nothing else around it. |
| `prize-shelf-preview-r2` | A freestanding stepped prize shelf for a Japanese festival shooting gallery: three tiers of wooden steps covered with red cloth, no roof and no booth, rows of prizes standing on the steps: toy robots, plush dolls, candy boxes and small gadgets. Compact furniture piece, front view. |
| `kadomatsu-preview-r2` | A traditional Japanese kadomatsu: three thick green bamboo stalks cut at a sharp diagonal at the top, of three different heights, standing together in a round woven straw basket base, surrounded by pine branches and small plum blossom sprigs, bound with straw rope in the middle, a thin glowing LED strip wound around the straw rope. |

refine は texture_prompt を送っていない（preview の prompt を引き継ぐ）。

# Character repair checkpoint: r25

## Brief and invariant scope
Adult East Asian male, clean-shaven, natural stylized proportions, swept/tied black hair and early hide/bast dress. User rejects hair and overall surface quality. Independent static head/shoulder source; do not alter running preview, Unity art or saves. Female, ABC, full body, rig and actions remain required. No subagents. RunningHub overseas Seedream5.5,1K,one unresolved resource,cheapest sufficient.

## Frozen current state
- Source: HeadStudy_r25.blend; source snapshots build/r25-*.py; editable generator build/build_study.py plus dedicated hair/material/cleanup modules.
- Evidence: review/r25/before-after-reference.jpg (r11 vsr25 same diagnostic camera/lights), review-sheet.jpg, portrait-on-paper.jpg, clay,overhead,below,random,scaled wire.
- Actual source: 472536 tris,11 meshes,13 materials; not game-ready.
- Micro QA: structure50µm=True; full1µm=True; original full50µm=False. See actual reports; never merge these into an unqualified pass.
- Thin-wire review corrected display thickness only; original exploded wire diagnostic retained.

## Retained repairs
r20 whole-face pigment from clean-shaven002, measured local lip alignment. r20 shininess/deep grooves rejected. r21 softer hair response. r22 lower temple contour and thinner/asymmetric tail. r23 stopped tail guides before split tips to remove visible web; full-front pigment for brows. r24 softer root coverage. r25 shorter/thinner root fibers after close view revealed comb teeth. Earlier blends/failed views retained.

## Visual ledger — aesthetic acceptance remains false
- Skin and brows: improved pigment/strand detail; inspect actual current images. No visible projection rim in checked side/back. De-lighting approximate, not calibrated albedo.
- Hair: reduced sharp shine and rigid root boundary. FAIL relative to final reference: mass/temple-lock shape and tied-tail silhouette remain too uniform; needs more natural directed clumps.
- Face: continuous source; partial match only. Eye expression, upper lip and cheek/jaw relationships need further shape fitting.
- Hide: warm textured candidate; full garment folds, edge construction and body fit not done.
- UV/game: missing/stacked/zero-area UVs and source density unresolved. No rig,motion,export,Unity/TapTap validation.

## RunningHub resolved
001 /2129973570045140993 rejected whole face (invented beard); forehead microdetail only reused.002 /2129982518664286210 SUCCESS,downloaded,inspected and accepted for limited frontal pigment use. Both1K,sequential0.028 each,total0.056.No third task; no pending paid resource. See facepaint/repaint-002-review.json and private job receipts. No credential exposure.

## Next work
Continue local directed hair-mass and facial-expression refinement against the existing concept before extending this character to full body. Preserve fixed diagnostic views and judge beauty separately from numeric QA. Prepare low-poly UV,bakes and deformation validation only after appearance is convincing. Original game and saves remain untouched.

## 2026-12-08 structure pass active
User authorized the proposed hair/face shape pass. r25 frozen. r26 binds pigment to baseline mesh UV and sculpts restrained eyelid/corner/cheek deltas; 3/4 opened, mild smile improved but likeness is not certified. Next r27 replaces the cap sculpt bands with separately directed broad shallow clumps. No new paid generation.

### r28 critic — reject primary ribbons
Actual threequarter/side/clay renders opened. Hair primary shells read as hard overlapping plates; roots too pointed and lifted. Reject as retained appearance. Mild expression repair preserved provisionally. New pigment reference attribute still produces a bright jaw/cheek streak in side view, unlike r25; isolate material/projection vs geometry before retention. Next repair blends directed ridge guides into scalp and authors a substantial temple sweep. No new paid generation.

### 2026-12-08 r29 checkpoint before requested GitHub upload
- r28 rejected: separate raised clumps read as overlapping hard plates. Diagnostic renders isolate the pale jaw streak to the front pigment rather than bare geometry; object projection also shows painted silhouette influence.
- r29 saves editable swept guide ridges in the shared scalp surface, a separate wider temple lock and a locally generated inset pigment alpha. NumPy-only processing replaces an unavailable SciPy dependency; the retry successfully saved HeadStudy_r29.blend and all seven fixed views. No paid generation.
- Actual r29 threequarter and side images opened. REJECT as replacement for retained r25: the scalp remains too cap-like, loose lock is pointed/flat, and the alpha inset creates an obvious cheek color band. Preserve for diagnosis; not visually accepted or game-ready.
- r29 QA: 476400 evaluated triangles; structural50µm FAIL (15 overlapping coplanar triangle pairs in Hair_LooseTemple); whole assembly1µm PASS with UV/hidden-face warnings. Original whole50µm not run for this rejected candidate. Never carry r25 structural pass forward to r29.
- Retained baseline remains r25. Active generator reproduces the rejected r29 candidate. Next local repair must correct the actual surface/feature pigment construction and lock root; do not claim head appearance completed.
- User explicitly requested pushing this civilization project to https://github.com/JinfanzheQWQ/game.git. Prepare a documented WIP checkpoint, excluding private jobs, caches, downloaded tools and execution logs. Running preview, game code and saves unchanged by this art pass.

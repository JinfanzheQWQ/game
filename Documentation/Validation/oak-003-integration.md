# Oak revision 003 — development candidate

2026-12-07. Uses the existing oak-resource-kit-002 reference. No RunningHub submission or paid generation in this iteration. Generated service images remain restricted to 1K; this local painted game atlas is 512×512.

## Delivered changes

- Replaced polygonal leaf outlines with 316 curved leaf cards and an original locally painted oak-leaf cutout atlas. Added restrained sage/olive/gold pigment variation and longitudinal bark stripes.
- Continuous trunk/branches remain based on the measured graybox. Depth increased 20% after side-view inspection; unseen depth/back/real-world dimensions remain inferred.
- Fixed the missing active-render UV flag that caused Blender to sample the wrong palette region. Both Blender and Unity now read the saved sRGB atlas.
- LODs: 2,700 / 592 / 154 triangles, one shared tree material, 512×512 RGBA atlas. No per-tree GameObject or Update. Model source remains outside Unity.
- Renderer now chooses LOD by each visible tree's projected height (10% / 3.5% thresholds), reuses preallocated matrix arrays, retains dirty-chunk updates, and tests individual tree frusta. Combined bounds cover all LOD shapes.
- Tree atlas/material is separate from the existing stump/timber material, so changing foliage cannot recolor harvesting props. Existing stump/timber assets remain technical placeholders.
- Targeted editor import via SandboxOakArt; no terrain or UI regeneration. Restore point: `.recovery/oak003-before-integration.zip`. The prior preview app remains intact; new candidate uses a separate app path.

## Asset validation

- Blender 5.3: all three LODs pass game-profile QA. Fixed two coplanar leaf intersections by revising distribution and grounded each trunk after reduction.
- Accepted warning: UVs intentionally overlap because all leaves share seven atlas tiles and bark is tiled; this is not a unique-UV lightmap/baking surface. Leaf card boundaries are intentionally open and use double-sided alpha clipping; no collision mesh is derived from foliage.
- Inspected front/side/back/72° overhead, wireframe and 48/24-pixel LOD renders. FBX clean-scene reimport confirms triangle counts, dimensions, one material and one UV map.
- Near bounds 4.379 × 2.707 × 4.553m (Blender X/Y/Z), far height 4.730m: ~3.9% difference remains from expanded canopy core. Shared bounds prevent erroneous culling; transition quality still needs motion/device review.
- Reference-comparison silhouette IoU 0.847; largest normalized width-band difference 0.141. **The skill's final forms target (0.90 / 0.03) is not met.** Upper-crown shape, root spread and bark detail still differ. The source is a single stylized concept, not orthographic measurements. Geometry success does not imply final aesthetic approval.
- This is explicitly a development-preview candidate for engine review, not final art acceptance. Earlier rejected Woodland candidate remains excluded.

## Runtime scope

Actual Unity 2022.3.62f1c1 / URP 14.0.12, macOS Apple M5, editor Play Mode, 600×600m terrain, 120×120 cells, 36 residents, 4,270 independent trees. Existing Play harness advances actual Update/fixed simulation ticks and captures near/middle/overview views. Test saves are now restored afterward so verification does not overwrite the user's v3 save.

See `Runtime/checks.txt`, `Runtime/simulation.txt`, `Runtime/resource-rendering.csv`, and `oak003-play.log` for the latest run. Resource submission timing is a single warmed snapshot per view measured around RenderVisibleResources; it excludes GPU/shadow rendering, terrain/UI and simulation, and is **not FPS or a phone benchmark**. Submitted resource triangles count meshes once, not shadow passes.

Licensing logs contain the pre-existing token refresh/500 warnings; cached Personal entitlement still permits import/Play. Do not describe the entire log as warning-free.

## Remaining

A/B/C actual characters and labor animations, visible shelters/construction stages, falling-tree transition, food/stone object interactions, final terrain/UI look, continuous LOD transition review, WebGL/TapTap device validation. Resident rings and numerical shelter counts are still placeholders, not finished art.


## Latest verified result

- 57 pure-logic checks and 34 actual Unity Play checks pass. No C# compile error, shader compile error or runtime exception found in this run; licensing refresh warnings above remain.
- 120.1993 simulated seconds: 36 residents, 5 settlements, 29 felled/collected trees including 5 fully collected stumps. Camera rotation while paused, zoom, map targeting and save/load state pass.
- Resource snapshots: near 59 trees / 160,336 triangles / 4 batches; middle 173 / 103,452 / 6; overview 1,560 / 242,536 / 37. Submission CPU samples 0.051–0.455ms in this editor run; scope limitations above apply.
- Mac development build succeeded: `Builds/TribeObserver-OakPreview.app`, 247,214,636 bytes. Launch requested with macOS `open`; previous `TribeObserver-Preview.app` preserved.
- Runtime screenshots reviewed at near, middle, initial and overview distances. Far foliage remains simplified and shadows remain visibly coarse; no claim of final visual quality or mobile readiness.

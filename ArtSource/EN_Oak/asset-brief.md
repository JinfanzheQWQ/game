# EN_Oak — representative asset, revision 003

ASSET EN_Oak. Candidate outside Unity; replaces no runtime file until visual gates pass.
CATEGORY environment / harvestable broadleaf oak, instanced woodland.
VIEWS oak-resource-kit-002 is a stylized three-quarter concept, not a metric orthographic drawing. Crop (80,150)-(1110,1230). Estimated reference camera azimuth 0°, elevation 15°, orthographic approximation. Ground near crop y=1050; treetop y=30. Front/back/depth cannot be recovered exactly.
SCALE inferred height 4.5 m, width about 4.2 m, depth about 2.8 m. Original concept has no ruler. World cell remains 5 m.
PROPORTIONS screen-space composition targets, not claims of measured world dimensions: width/height .94; crown top at 1.0; crown widest at .65; crown bottom .40; main fork .48; lower fork .36; trunk width .12 at mid-height; base flare width .32; main crown centered -.08 height units left of root; right wing +.32 height units; left wing -.33; negative-space opening under main crown approximately .12 height units. Reference matte excludes floor shadow; bright edge extraction has uncertainty, especially roots.
PARTS trunk/roots/branches fused into one continuous wood mesh; separate leaf-cluster masses and later foliage shell, rigid, all attached to branch endpoints; origin at ground center. Later felling uses the trunk base pivot, not a looping wind rig in this phase.
SILHOUETTE broad asymmetric crown, high central lobe, lower side wings, two small low branch clusters, curved continuous trunk and grounded roots. No conical crown or tall stack of equal spheres.
MATERIALS later: warm honey brown rough bark, sage/olive broad oak leaves, restrained gold accents. First gate is neutral clay; no camouflage texture.
ARTICULATION static geometry now. Runtime felling/carrying interaction remains a later integration step; no animation claimed.
INFERRED depth/back-side branches, true physical dimensions, reference camera, leaf density, root layout under unseen side. All are provisional and shown from other views.
TARGET Unity 2022.3 URP / FBX; 72° gameplay camera, 48–96 px common tree sizes. Plan near model <=3000 triangles initially (reassess only with runtime evidence), far <=300, one shared material, texture <=1024. Blockout/high source is not an engine-ready delivery.

## Gate policy
Use reference-matched clay and 72° views before materials. Report IoU and ten width bands with matte/camera uncertainty; do not pretend silhouette score measures artistic quality. A failed gate stays candidate-only. User authorized starting and autonomous visual review; no extra per-phase confirmation is imposed.


## Revision 003 development candidate

2700/592/154 triangles; shared 512px locally authored atlas, curved two-sided alpha-clipped leaf cards. All three LODs pass geometry and roundtrip checks. Near bounds 4.379×2.707×4.553m. Final-reference silhouette IoU .847 and max band error .141 do not meet the forms gate; this is an engine-review candidate, not a final signoff. Source back/depth remain inferred. See Documentation/Validation/oak-003-integration.md for deviations and runtime checks.

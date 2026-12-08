# Woodland candidate 002 — visual rejection

2026-12-07. User: “这些建模有点丑怎么办？有什么blender skill可以优化审美的么？”

Reference `ArtSource/Concepts/oak-resource-kit-002.png` remains accepted for reference only. Candidate evidence: `ArtSource/Woodland/Oak-color.png`, `Stump-color.png`, `Timber-color.png`, `oak-wire.png`. Candidate source: `ArtSource/Woodland/Woodland.blend`. Candidate engine files: `ArtSource/Woodland/CandidateExport/`.

Verdict: **visual FAIL; do not promote**. Primary mismatch: canopy remains a pile of rounded primitives instead of organic leaf clusters, trunk/roots have visible assembly character, repeated leaf texture reads as camouflage. Texture tweaks and a few leaf plates did not resolve the primary form mismatch. Geometry/UV/export checks are separate evidence and cannot clear this failure.

Unity export files restored byte-for-byte from the pre-change backup. Previous source/QA preserved in `ArtSource/Woodland/PreviousTechnicalBaseline/`. No new Unity Play check or preview build was run. Existing Mac preview remains the earlier development version. Build/paint/review scripts now target CandidateExport, outside Assets, so another iteration cannot silently replace the runtime art.

Next method: fix reference camera and compare primary silhouette, branch continuity, canopy negative spaces and leaf-cluster scale before texturing. Review a close view and the actual overhead game camera. Only move a candidate into Unity after visual review; technical QA follows independently. No further RunningHub task has been submitted.

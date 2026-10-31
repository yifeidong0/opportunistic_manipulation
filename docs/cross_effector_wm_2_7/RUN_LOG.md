# Phase 2.7 run log (object play started early on idle CPU; branch and page follow after 2.5 / 2.6)
| time | event |
|---|---|
| 08:20 | Object set (12 YCB targets by hull statistics, `configs/oplay/objects_2_7.json`). Play half A (6 objects × 4 effectors × 8000 ticks, parallel 2) launched; half B chained after the 2.5 evaluation (parallel 4). Mesh-object play smoke test OK (dataset manifest records object_spec and hull data). |
| 10:55 | Object play done (48 runs). W-obj training crashed: CUDA OOM in the hull signed distance (mesh hulls have hundreds of facet planes; (B,N,F) product). Fixed: MeshObject de-duplicates coplanar facets into unique planes and evaluates the signed distance in plane chunks. Zero-shot chain had stalled in its wait loop; relaunched directly (parallel 3). W-obj training relaunched, cross-object cells chained behind it. |

> **Update 2026-10-27 13:30.** The rim-skin contact heuristic was replaced for the ball video: it classed the thumb (whose contact runs along
> the rim together with the base of the thumb) as palm and marked fingers lying behind the ball. Contacts are now annotated by eye per finger
> (T, I, M, R, L) on every 8th frame in `configs/gct/ball_contacts_annotated.json`; uncertain cases (a finger at the rim, possibly behind the
> ball) are marked "u" and drawn hollow; only "c" contacts enter the reference (`scripts/gct/ball_overlay.py`; `--rim` keeps the heuristic).

> **Status 2026-10-27 08:45.** First real human video used as a teacher: `video/inhand-reorient.mp4` (ball 6.5 cm, 250 g, 360° turn). Pipeline:
> `scripts/gct/track_ball.py` (circle fit, sphere back-projection of tracked features, Kabsch + RANSAC against keyframes, SIFT loop closure → +363°),
> `scripts/gct/ball_overlay.py` (contacts = skin pressing on the rim, runs ≤ 40° are fingertips; MediaPipe fingertips were wrong on this palm-facing
> view and are not used). The camera faces the palm, so the palm is mapped to the table. Result videos (`scripts/gct/render_result.py`): teacher
> left, student right (three cameras, the most visible one as the main view), orange outline = teacher object pose at the aligned instant, orange dots
> = teacher hand contacts on the student object, blue = robot force, green = fixture force only when touched, V/M/W plots on the DTW-aligned axis.

> **Status 2026-10-25.** Still no real overhead cuboid videos. The primary teacher source became the DexCanvas dataset (MANO replays with
> measured contact forces; importer `src/bdex/contact_redistribution/dexcanvas_import.py`, scan in `results/dexcanvas/scan.csv`). The schema below
> stays the contract for real overhead videos if they arrive. Teacher rule from the user (2026-10-25): only non-prehensile table-top demonstrations
> (pushing, pivoting, reorienting) are used as teachers; in-hand lifted turns are excluded.

# Overhead human-video annotation schema (Track T1)

Status (2026-10-23): **no real overhead cuboid videos exist in this checkout** (`video/` holds the ccom-dev mug /
coffee / headset clips). The importer below is exercised on a *synthetic stand-in clip* rendered from the synthetic
teacher (`scripts/contact_redistribution/run_teacher_import.py`), labelled as such in every output. When real clips
arrive, drop them in `data/contact_redistribution/video_0X.mp4`, write the annotation JSON next to them and run the
same script; nothing else changes. If no scale reference is visible, set `calibration.method = "relative"` and the
record is produced in relative units (no centimetres are invented).

```json
{
  "video": {"name": "video_01", "path": "video_01.mp4", "fps": 30, "width": 1280, "height": 720},
  "calibration": {
    "method": "ruler",                     // ruler | fiducial | known_object | relative
    "reference_px": [[100, 650], [400, 650]], "reference_length_m": 0.30,   // two pixel points with a known distance
    "origin_px": [640, 360], "image_y_down": true                           // world origin pixel; image y axis points down
  },
  "cuboid": {"dims_m": [0.12, 0.10, 0.06], "dims_sigma_m": [0.005, 0.005, 0.02],
             "dims_method": "L, W from the top-face edges at a keyframe where the top face is parallel to the image plane; H from a side view / unknown (sigma large)"},
  "keyframes": [
    {"t": 0.00, "cube": {"center_px": [640, 360], "yaw_deg": 0.0, "corners_px": [[..],[..],[..],[..]]},
     "contacts": [{"id": "thumb", "px": [600, 420], "active": true, "occluded": false},
                  {"id": "index", "px": [700, 300], "active": true, "occluded": false},
                  {"id": "palm",  "px": [640, 360], "active": true, "occluded": true}]},
    ...
  ],
  "notes": "free text: phases seen by the annotator, airborne or on table, uncertainty"
}
```

Rules: 5–10 keyframes per clip at contact onsets/offsets and motion extremes; everything between keyframes is
linearly interpolated and flagged `source = "interpolated"`; fingertip heights on vertical faces and all forces are
`unknown`; the palm is `occluded`. Outputs per video: `teacher_record.json`, `contact_tracks.json/.csv`,
`overlay.mp4`, `diagnostics.json` (reprojection face distance of annotated contacts, coverage, calibration).

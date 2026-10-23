"""Track T1 on the REAL overhead videos: object top-face tracking (colour segmentation + minimum-area rectangle),
fingertip tracking (MediaPipe hand landmarker), contact observations in object-local coordinates, approximate
metric scale from the hand model (no ruler in the clips -> +-40 % uncertainty, flagged), TeacherRecord +
contact_tracks + annotated overlay + diagnostics. Forces, contact heights on side faces, the object height and the
palm underside are UNKNOWN and marked so.

  python track_video.py --video reorient_1.mp4 --name video_01 --object light   # white travel adapter
  python track_video.py --video reorient_2.mp4 --name video_02 --object dark    # black power bank
Outputs: results/contact_redistribution/teacher/<name>/{teacher_record.json, contact_tracks.*, overlay.mp4,
annotation.json, diagnostics.json, phases.json, phases.txt}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from bdex.contact_redistribution.phase_inference import infer_phases, summarize
from bdex.contact_redistribution.schemas import ContactSample, TeacherRecord
from bdex.contact_redistribution.teacher_import import export_tracks
from bdex.contact_redistribution.video import write_mp4
from bdex.geometry import quat_to_mat, yaw_quat

TIPS = {4: "thumb", 8: "index", 12: "middle", 16: "ring", 20: "pinky"}
PALM = [0, 5, 9, 13, 17]
COL = {"thumb": (60, 60, 220), "index": (220, 160, 60), "middle": (90, 190, 60), "ring": (40, 170, 230), "pinky": (60, 120, 200), "palm": (200, 90, 150)}
Z_NOMINAL = 0.15      # airborne in-hand: height above the table unknown, nominal value flagged


def segment(fr, kind, prev=None):
    """Colour segmentation of the object's top face; with a previous rectangle the search is restricted to a window
    around it and the component closest to the previous centre is taken (keeps the bright table out)."""
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    if kind == "dark":
        mask = (hsv[..., 2] < 70).astype(np.uint8)
    else:
        mask = ((hsv[..., 1] < 40) & (hsv[..., 2] > 170)).astype(np.uint8)
    if prev is not None:
        win = np.zeros_like(mask)
        cx, cy = prev["center"]; r = 0.8 * max(prev["size"])
        cv2.rectangle(win, (int(cx - r), int(cy - r)), (int(cx + r), int(cy + r)), 1, -1)
        mask = mask & win
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = [c for c in cnts if cv2.contourArea(c) >= 5000]
    if not cnts:
        return None
    if prev is not None:
        pc = np.array(prev["center"])
        c = min(cnts, key=lambda c: np.linalg.norm(np.array(cv2.minAreaRect(c)[0]) - pc) - 0.002 * cv2.contourArea(c))
    else:
        c = max(cnts, key=cv2.contourArea)
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
    return dict(center=(cx, cy), size=(rw, rh), angle=ang, area=float(cv2.contourArea(c)), box=cv2.boxPoints(((cx, cy), (rw, rh), ang)))


def track_box(frames, box0):
    """Propagate the object's top-face box frame to frame with ORB matches inside the previous box and a RANSAC
    similarity transform (translation, rotation, scale). Returns per-frame rect dicts, per-frame inlier counts."""
    orb = cv2.ORB_create(2000)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    box = box0.astype(np.float32)
    rects, inliers = [], []
    prev_g = None
    for k, fr in enumerate(frames):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        if k > 0:
            mask = np.zeros(g.shape, np.uint8)
            cv2.fillPoly(mask, [box.astype(int)], 255)
            mask = cv2.erode(mask, np.ones((7, 7), np.uint8))
            kp0, des0 = orb.detectAndCompute(prev_g, mask)
            roi = cv2.dilate(mask, np.ones((61, 61), np.uint8))
            kp1, des1 = orb.detectAndCompute(g, roi)
            n_in = 0
            if des0 is not None and des1 is not None and len(kp0) > 8 and len(kp1) > 8:
                m = bf.match(des0, des1)
                if len(m) >= 8:
                    p0 = np.float32([kp0[x.queryIdx].pt for x in m]); p1 = np.float32([kp1[x.trainIdx].pt for x in m])
                    M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=3.0)
                    if M is not None and inl is not None and inl.sum() >= 8:
                        box = (M[:, :2] @ box.T).T + M[:, 2]
                        n_in = int(inl.sum())
            inliers.append(n_in)
        else:
            inliers.append(-1)
        c = box.mean(0)
        e1 = box[1] - box[0]; e2 = box[2] - box[1]
        l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
        ang = np.degrees(np.arctan2(e1[1], e1[0]))
        rects.append(dict(center=(float(c[0]), float(c[1])), size=(float(l1), float(l2)), angle=float(ang), area=float(l1 * l2), box=box.copy(),
                          yaw=float(np.arctan2(e1[1], e1[0]))))
        prev_g = g
    return rects, np.array(inliers)


def step_box(prev_g, g, box, orb, bf):
    """One texture-tracking step of a box between consecutive grey frames; returns (new box, inliers)."""
    mask = np.zeros(g.shape, np.uint8)
    cv2.fillPoly(mask, [box.astype(int)], 255)
    mask = cv2.erode(mask, np.ones((7, 7), np.uint8))
    kp0, des0 = orb.detectAndCompute(prev_g, mask)
    roi = cv2.dilate(mask, np.ones((61, 61), np.uint8))
    kp1, des1 = orb.detectAndCompute(g, roi)
    if des0 is not None and des1 is not None and len(kp0) > 8 and len(kp1) > 8:
        m = bf.match(des0, des1)
        if len(m) >= 8:
            p0 = np.float32([kp0[x.queryIdx].pt for x in m]); p1 = np.float32([kp1[x.trainIdx].pt for x in m])
            M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=3.0)
            if M is not None and inl is not None and inl.sum() >= 8:
                return (M[:, :2] @ box.T).T + M[:, 2], int(inl.sum())
    return box, 0


def rect_from_box(box):
    c = box.mean(0); e1 = box[1] - box[0]; e2 = box[2] - box[1]
    l1, l2 = float(np.linalg.norm(e1)), float(np.linalg.norm(e2))
    return dict(center=(float(c[0]), float(c[1])), size=(l1, l2), angle=float(np.degrees(np.arctan2(e1[1], e1[0]))), area=l1 * l2, box=box.copy(),
                yaw=float(np.arctan2(e1[1], e1[0])))


def track_light(frames, kind, k0, seg0, tol=0.3):
    """Light object: a CSRT tracker (initialised at the anchor box) gives the position every frame; the colour
    segmentation is evaluated only inside a tight window around that position and accepted when its sides are within
    `tol` of the anchor's (leaks are larger). When rejected, the box keeps the last accepted size, its orientation is
    propagated by texture tracking, and it is centred on the CSRT position. Forward and backward from the anchor."""
    orb = cv2.ORB_create(2000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    S0 = np.array(sorted(seg0["size"], reverse=True))
    n = len(frames)
    rects = [None] * n; acc = np.zeros(n, bool); inl = np.zeros(n, int)
    for order in (range(k0, n), range(k0, -1, -1)):
        cur = dict(seg0, box=seg0["box"].astype(np.float32))
        x, y, w, h = cv2.boundingRect(seg0["box"].astype(np.float32))
        trk = cv2.TrackerCSRT_create(); trk.init(frames[k0], (int(x), int(y), int(w), int(h)))
        prev_g = None
        for k in order:
            g = cv2.cvtColor(frames[k], cv2.COLOR_BGR2GRAY)
            if k != k0:
                ok, bb = trk.update(frames[k])
                c_trk = np.array([bb[0] + bb[2] / 2, bb[1] + bb[3] / 2]) if ok else np.array(cur["center"])
                box, ni = step_box(prev_g, g, cur["box"], orb, bf)
                box = box - box.mean(0) + c_trk                       # orientation from texture, position from CSRT
                cur = dict(rect_from_box(box), box=box.astype(np.float32)); inl[k] = ni
                seg = segment(frames[k], kind, dict(center=tuple(c_trk), size=(float(0.75 * max(S0)), float(0.75 * max(S0)))))
                if seg is not None:
                    Sk = np.array(sorted(seg["size"], reverse=True))
                    if np.all(np.abs(Sk / S0 - 1) < tol) and np.linalg.norm(np.array(seg["center"]) - c_trk) < 0.4 * max(S0):
                        cur = dict(seg, box=seg["box"].astype(np.float32)); acc[k] = True
            else:
                acc[k] = True
            rects[k] = cur
            prev_g = g
    return rects, acc, inl


def poly_iou(a, b, shape):
    ma = np.zeros(shape, np.uint8); mb = np.zeros(shape, np.uint8)
    cv2.fillPoly(ma, [a.astype(int)], 1); cv2.fillPoly(mb, [b.astype(int)], 1)
    inter = (ma & mb).sum(); uni = (ma | mb).sum()
    return float(inter / max(uni, 1))


def feature_rotation(frames, rects):
    """Frame-to-frame in-plane rotation of the object's texture (ORB + partial affine), used to resolve the 90-degree
    ambiguity of the rectangle for near-square objects. Returns per-frame delta (rad), 0 where not estimable."""
    orb = cv2.ORB_create(1500)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    deltas = [0.0]
    prev = None
    for k, (fr, r) in enumerate(zip(frames, rects)):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        mask = np.zeros(g.shape, np.uint8)
        if r is not None:
            cv2.drawContours(mask, [r["box"].astype(int)], 0, 255, -1)
            mask = cv2.erode(mask, np.ones((9, 9), np.uint8))
        kp, des = orb.detectAndCompute(g, mask)
        d = 0.0
        if prev is not None and des is not None and prev[1] is not None and len(kp) > 8 and len(prev[0]) > 8:
            m = bf.match(prev[1], des)
            if len(m) >= 8:
                p0 = np.float32([prev[0][x.queryIdx].pt for x in m]); p1 = np.float32([kp[x.trainIdx].pt for x in m])
                M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=4.0)
                if M is not None and inl is not None and inl.sum() >= 8:
                    d = float(np.arctan2(M[1, 0], M[0, 0]))
        if k > 0:
            deltas.append(d)
        prev = (kp, des)
    return np.array(deltas)


def continuous_yaw(rects, feat_delta=None):
    """Image-plane yaw of the object's long axis, continuous over time: the rectangle gives the angle modulo 90 deg,
    the texture rotation between frames selects the branch (near-square objects would otherwise never accumulate)."""
    yaws, prev = [], None
    for k, r in enumerate(rects):
        if r is None:
            yaws.append(None); continue
        rw, rh = r["size"]
        a = np.deg2rad(r["angle"])
        if rw < rh:                                 # long axis along the rect's height
            a += np.pi / 2
        cands = [a + k2 * np.pi / 2 for k2 in range(-6, 7)]
        if prev is None:
            y = (a + np.pi) % (2 * np.pi) - np.pi
        else:
            pred = prev + (feat_delta[k] if feat_delta is not None else 0.0)
            y = min(cands, key=lambda c: abs(c - pred))
        yaws.append(y); prev = y
    # fill gaps by interpolation
    ys = np.array([np.nan if y is None else y for y in yaws], float)
    idx = np.arange(len(ys)); ok = ~np.isnan(ys)
    if ok.sum() > 1:
        ys[~ok] = np.interp(idx[~ok], idx[ok], ys[ok])
    return ys, ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--object", choices=["light", "dark"], required=True)
    ap.add_argument("--model", default="assets/models/hand_landmarker.task")
    ap.add_argument("--scale-sigma", type=float, default=0.4, help="relative uncertainty of the hand-model scale")
    ap.add_argument("--init-frame", type=int, default=-1, help="light object: anchor frame for the box tracker (-1 = automatic)")
    ap.add_argument("--init-box", default=None, help="manual anchor: 4 top-face corners at --init-frame as 'x,y x,y x,y x,y' (published in annotation.json)")
    ap.add_argument("--seg-tol", type=float, default=0.3, help="light object: size tolerance for accepting a segmentation (0 = never, texture/CSRT only)")
    a = ap.parse_args()
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    lm = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=a.model), running_mode=vision.RunningMode.VIDEO, num_hands=1,
        min_hand_detection_confidence=0.3, min_tracking_confidence=0.3))
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames, rects, hands, scales = [], [], [], []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        h, w = fr.shape[:2]
        res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(i / fps * 1000))
        if res.hand_landmarks:
            L = res.hand_landmarks[0]; W = res.hand_world_landmarks[0]
            pts = np.array([[p.x * w, p.y * h] for p in L])
            px = np.linalg.norm(pts[0] - pts[9])
            m3 = np.sqrt((W[0].x - W[9].x) ** 2 + (W[0].y - W[9].y) ** 2 + (W[0].z - W[9].z) ** 2)
            scales.append(px / max(m3, 1e-6))
            hands.append(dict(pts=pts, score=float(res.handedness[0][0].score)))
        else:
            hands.append(None)
        rects.append(segment(fr, a.object, rects[-1] if rects and rects[-1] is not None else None))
        frames.append(fr)
        i += 1
    cap.release()
    n = len(frames)
    seg_rects = rects
    H_img, W_img = frames[0].shape[:2]
    (Path("results/contact_redistribution/teacher") / a.name).mkdir(parents=True, exist_ok=True)
    if a.object == "dark":
        # the dark object segments reliably in every frame: rectangle per frame, 90-degree branch from texture rotation
        feat = feature_rotation(frames, seg_rects)
        yaw_img, ok_rect = continuous_yaw(seg_rects, feat)
        rects = [r if r is not None else seg_rects[max(k - 1, 0)] for k, r in enumerate(seg_rects)]
        for k, r in enumerate(rects):
            r["yaw"] = yaw_img[k]
        inl = np.full(n, -1); ious = np.ones(n); n_anch = n; k0 = 0
        yaw_source = "per-frame colour segmentation, 90-degree branch selected by texture rotation"
    else:
        # the white object leaks into the bright table in many frames: anchor at a frame with a plausible segmentation
        # (30th-percentile area or --init-frame), then per-frame windowed segmentation with a size prior, texture
        # propagation when the segmentation is rejected; the 90-degree branch of the rectangle follows texture rotation
        sz = np.array([np.prod(r["size"]) if r is not None else np.nan for r in seg_rects])
        k0 = int(np.nanargmin(np.abs(sz - np.nanpercentile(sz, 30)))) if a.init_frame < 0 else a.init_frame
        if a.init_box:
            k0 = max(a.init_frame, 0)
            pts0 = np.array([[float(v) for v in t.split(",")] for t in a.init_box.split()], np.float32)
            rr = cv2.minAreaRect(pts0)
            seg0 = dict(center=rr[0], size=rr[1], angle=rr[2], area=float(rr[1][0] * rr[1][1]), box=cv2.boxPoints(rr))
        else:
            seg0 = segment(frames[k0], a.object, None)        # anchor segmentation without a window
        dbg = frames[k0].copy(); cv2.drawContours(dbg, [seg0["box"].astype(int)], 0, (0, 0, 255), 4)
        cv2.imwrite(str(Path("results/contact_redistribution/teacher") / a.name / "anchor_frame.jpg"), cv2.resize(dbg, (w // 2, h // 2)))
        rects, acc, inl = track_light(frames, a.object, k0, seg0, tol=a.seg_tol)
        feat = feature_rotation(frames, rects)
        yaw_img, ok_rect = continuous_yaw(rects, feat)
        for k, r in enumerate(rects):
            r["yaw"] = yaw_img[k]
        ious = np.array([poly_iou(r["box"], sr["box"], (H_img, W_img)) if sr is not None else np.nan for r, sr in zip(rects, seg_rects)])
        n_anch = int(acc.sum())
        yaw_source = ("manual anchor box at frame %d, CSRT position + texture rotation (segmentation accepted %d/%d frames)" if a.init_box else
                      "windowed segmentation with size prior (accepted %d/%d frames), texture propagation otherwise; anchor frame %d") % ((k0, n_anch, n) if a.init_box else (n_anch, n, k0))
    feat = np.diff(yaw_img, prepend=yaw_img[0])
    sizes0 = np.array([sorted(r["size"], reverse=True) for r in rects])
    aspect = float(np.median(sizes0[:, 0] / np.maximum(sizes0[:, 1], 1)))
    ppm = float(np.median(scales)) if scales else None
    # dimensions: top-face long/short side (px) -> metres through the hand scale; height unobservable
    sizes = np.array([sorted(r["size"], reverse=True) for r in rects if r is not None])
    L_px, W_px = np.median(sizes, 0)
    L_m, W_m = L_px / ppm, W_px / ppm
    dims = [float(L_m), float(W_m), None]
    H_guess = float(0.35 * W_m)        # placeholder for the record only (flagged unknown); not used for planning
    sig = [float(L_m * a.scale_sigma), float(W_m * a.scale_sigma), None]
    origin = np.array([w / 2, h / 2])
    to_m = lambda p: np.array([(p[0] - origin[0]) / ppm, -(p[1] - origin[1]) / ppm, 0.0])
    ts = np.arange(n) / fps
    pose, twist, samples = [], [], []
    hand_frac = 0
    for k in range(n):
        r = rects[k]
        c = to_m(r["center"]) if r is not None else (pose[-1][:3] if pose else np.zeros(3))
        yaw = -yaw_img[k]                     # image y points down -> world yaw sign flips
        q = yaw_quat(yaw)
        pose.append([float(c[0]), float(c[1]), Z_NOMINAL, *q.tolist()])
        wz = (-(yaw_img[min(k + 1, n - 1)] - yaw_img[max(k - 1, 0)])) / (2 / fps)
        twist.append([0, 0, 0, 0, 0, float(wz)])
        R = quat_to_mat(q)
        hd = hands[k]
        if hd is None:
            continue
        hand_frac += 1
        conf_hand = hd["score"] * (1.0 if ok_rect[k] else 0.5)
        pts = hd["pts"]
        half = np.array([L_m / 2, W_m / 2])
        def obj_xy(p):
            d = to_m(p) - np.array([c[0], c[1], 0.0])
            return (R.T @ d)[:2]
        for j, cid in TIPS.items():
            o = obj_xy(pts[j])
            inside = np.abs(o) <= half + 0.004
            margin = (half - np.abs(o))
            if inside.all() and margin.min() > 0.006:
                p_obj, n_obj, where = [float(o[0]), float(o[1]), 0.5], [0, 0, 1], "top_or_under"
                conf = 0.5 * conf_hand        # inside the footprint: on the top face or under the object (occluded)
                unknown = ["f_obj", "under_or_top", "height"]
            elif inside.all():
                k_face = int(np.argmin(margin))
                sgn = np.sign(o[k_face]) or 1.0
                p_obj = [float(o[0]), float(o[1]), 0.0]
                p_obj[k_face] = float(sgn * half[k_face])
                n_obj = [float(sgn), 0.0, 0.0] if k_face == 0 else [0.0, float(sgn), 0.0]
                conf, where, unknown = 0.8 * conf_hand, "side", ["f_obj", "height_on_face"]
            else:
                p_obj, n_obj, conf, where, unknown = [float(o[0]), float(o[1]), 0.0], [0, 0, 1], 0.3 * conf_hand, "off", ["f_obj"]
            samples.append(ContactSample(t=float(ts[k]), contact_id=cid, active=bool(inside.all()), p_obj=[round(v, 4) for v in p_obj], n_obj=n_obj,
                                         f_obj=[0, 0, 0], f_known=False, v_rel=0.0, mode="stick" if inside.all() else "off", confidence=round(float(conf), 3),
                                         source="tracked", unknown=unknown + [where]).to_dict())
        pc = obj_xy(pts[PALM].mean(0))
        palm_in = bool((np.abs(pc) <= half).all())
        samples.append(ContactSample(t=float(ts[k]), contact_id="palm", active=palm_in, p_obj=[float(pc[0]), float(pc[1]), -0.5], n_obj=[0, 0, -1],
                                     f_obj=[0, 0, 0], f_known=False, v_rel=0.0, mode="stick" if palm_in else "off", confidence=round(0.4 * conf_hand, 3),
                                     source="tracked", unknown=["f_obj", "occluded", "height"]).to_dict())
    rec = TeacherRecord(name=a.name, source="human_video", dt=1 / fps, object_dims=[dims[0], dims[1], H_guess], object_dims_sigma=[sig[0], sig[1], H_guess],
                        mass=None, inertia_diag=None, t=ts.tolist(), pose=pose, twist=twist, target_pose=pose[-1], contacts=samples,
                        supports=[dict(name="palm", t_on=0.0, t_off=float(ts[-1]), kind="support_unknown_occluded")],
                        notes=(f"REAL overhead video {a.video}. Metric scale from the MediaPipe hand model (wrist->middle MCP), no ruler: "
                               f"+-{a.scale_sigma:.0%} uncertainty. Height H is NOT observable (placeholder 0.35 W, flagged). Forces unknown; fingertips "
                               "inside the footprint may be on the top face or under the object; palm occluded. Object airborne in the hand (z nominal)."),
                        frames=dict(world="image plane: x right, y up, origin at the image centre; z nominal", object="x along the top-face long axis, y along the short axis",
                                    yaw="continuous, 90-degree ambiguity resolved by temporal continuity"))
    out = export_tracks(rec, Path("results/contact_redistribution/teacher") / a.name)
    # annotation JSON in the manual schema (keyframes every 0.5 s) for reproducibility / correction by a human
    kfs = []
    for k in range(0, n, int(fps / 2)):
        r = rects[k]
        cs = [c for c in samples if abs(c["t"] - ts[k]) < 1e-9]
        kfs.append(dict(t=float(ts[k]), cube=dict(center_px=[float(v) for v in (r["center"] if r else origin)], yaw_deg=float(np.degrees(yaw_img[k]))),
                        contacts=[dict(id=c["contact_id"], px=[float(v) for v in (hands[k]["pts"][{v: kk for kk, v in TIPS.items()}.get(c["contact_id"], 0)] if hands[k] is not None else origin)],
                                       active=c["active"], occluded=c["contact_id"] == "palm") for c in cs]))
    ann = dict(video=dict(name=a.name, path=a.video, fps=fps, width=w, height=h),
               calibration=dict(method="hand_model_approximate", px_per_m=ppm, origin_px=origin.tolist(), image_y_down=True, sigma_rel=a.scale_sigma),
               cuboid=dict(dims_m=[dims[0], dims[1], H_guess], dims_sigma_m=[sig[0], sig[1], H_guess], dims_method="top-face minAreaRect median; H unobservable"),
               keyframes=kfs, manual_anchor=dict(frame=a.init_frame, box_px=a.init_box) if a.init_box else None,
               notes="auto-generated from track_video.py; edit to correct")
    (out / "annotation.json").write_text(json.dumps(ann, indent=1))
    # overlay
    hist = {}
    ov = []
    for k in range(n):
        fr = frames[k].copy()
        r = rects[k]
        if r is not None:
            cv2.drawContours(fr, [r["box"].astype(int)], 0, (30, 30, 30), 3)
            cx, cy = r["center"]; yaw = yaw_img[k]
            cv2.arrowedLine(fr, (int(cx), int(cy)), (int(cx + 90 * np.cos(yaw)), int(cy + 90 * np.sin(yaw))), (40, 40, 200), 4)
            cv2.arrowedLine(fr, (int(cx), int(cy)), (int(cx - 60 * np.sin(yaw)), int(cy + 60 * np.cos(yaw))), (40, 160, 40), 4)
        hd = hands[k]
        if hd is not None:
            for j, cid in TIPS.items():
                p = tuple(int(v) for v in hd["pts"][j])
                s = [c for c in samples if abs(c["t"] - ts[k]) < 1e-9 and c["contact_id"] == cid]
                act = s[0]["active"] if s else False
                if act:
                    hist.setdefault(cid, []).append((k, p))
                trail = [(kk, pp) for kk, pp in hist.get(cid, []) if k - kk <= fps / 2]
                for (k0, p0), (k1, p1) in zip(trail[:-1], trail[1:]):
                    cv2.line(fr, p0, p1, COL[cid], 3)
                if act and s and "top_or_under" in s[0]["unknown"]:
                    cv2.circle(fr, p, 14, COL[cid], 3)       # hollow: on top or under (ambiguous)
                elif act:
                    cv2.circle(fr, p, 14, COL[cid], -1)      # filled: side-face contact
                else:
                    cv2.circle(fr, p, 7, COL[cid], 2)
                cv2.putText(fr, cid, (p[0] + 16, p[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COL[cid], 2)
        for li, s_ in enumerate([f"{a.name}  t = {ts[k]:5.2f} s  REAL video, tracked (MediaPipe + colour segmentation)",
                                 "filled = side-face contact, hollow = inside footprint (top or under), small = off; forces UNKNOWN",
                                 f"yaw {np.degrees(-yaw_img[k]):+6.1f} deg  scale ~{ppm:.0f} px/m (hand model, +-40%)"]):
            cv2.rectangle(fr, (8, 8 + 34 * li), (12 + 15 * len(s_), 36 + 34 * li), (255, 255, 255), -1)
            cv2.putText(fr, s_, (12, 30 + 34 * li), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 20, 20), 2)
        ov.append(cv2.cvtColor(cv2.resize(fr, (w // 2, h // 2)), cv2.COLOR_BGR2RGB))
    write_mp4(out / "overlay.mp4", ov, fps=int(round(fps)))
    phases = infer_phases(rec)
    (out / "phases.json").write_text(json.dumps([p.to_dict() for p in phases], indent=1))
    (out / "phases.txt").write_text(summarize(phases))
    yaw_deg = np.degrees(-yaw_img)
    diag = dict(video=a.video, n_frames=n, fps=fps, hand_detected_frac=hand_frac / n, object_detected_frac=float(ok_rect.mean()),
                px_per_m_hand_model=ppm, px_per_m_sigma_rel=a.scale_sigma, dims_px=[float(L_px), float(W_px)], dims_m=dims, dims_sigma_m=sig,
                rect_size_std_px=[float(v) for v in sizes.std(0)], yaw_total_change_deg=float(yaw_deg[-1] - yaw_deg[0]),
                yaw_range_deg=[float(yaw_deg.min()), float(yaw_deg.max())], max_yaw_jump_deg_per_frame=float(np.abs(np.diff(yaw_deg)).max()),
                aspect=aspect, yaw_source=yaw_source, tracking_inliers_median=float(np.median(inl[inl >= 0])) if (inl >= 0).any() else None, frames_lost=int(((inl < 8) & (inl >= 0)).sum()), anchor_frame=k0,
                iou_with_segmentation=dict(median=float(np.nanmedian(ious)), p10=float(np.nanpercentile(ious, 10))), n_phases=len(phases), feature_rotation_total_deg=float(np.degrees(feat.sum())), frames_with_feature_rotation=int((feat != 0).sum()), rotation_phases=[dict(t=[p.t_start, p.t_end], dyaw_deg=float(np.degrees(p.objective["delta_rad"])),
                                                           functions=[f["contact_id"] + ":" + f["function"] for f in p.functions]) for p in phases if p.objective["type"] == "yaw"],
                unknown=["forces", "object height", "contact height on side faces", "top-vs-under for fingertips inside the footprint", "palm underside", "metric scale beyond the hand model"])
    (out / "diagnostics.json").write_text(json.dumps(diag, indent=1))
    print(json.dumps(diag, indent=1))
    print(summarize(phases))


if __name__ == "__main__":
    main()

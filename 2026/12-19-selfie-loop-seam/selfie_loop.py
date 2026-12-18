"""撮った動画 (セルフィー) から、AI で生成せずにループを作る (README.md)。

  scan: 0.5 秒ごとの明るさと動きの量を出す (区間を選ぶ材料)
  exposure: 自動露出の揺れ (参照のコマに合わせる係数) と、合わせる前と後の差を出す
  pair: 区間の中で組を探す。xfade は前後の窓 (動きの向きまで) が似た組、pingpong は折り返しで人が止まっている組
  make: 組からループを作り、つなぎ目を測る。xfade は最後の L コマを a の手前の流れへ RIFE で溶かす、pingpong は順に流して逆に戻す
  measure: 作ったループのつなぎ目を測る (動く所だけの差と、RIFE の flow による動きの速さ・動きの変わり方)

比べるのは動く所だけ (時間方向の明るさの揺れが大きい画素を広げた印。カメラ固定が前提)。画面全体の PSNR は動かない壁に薄められて、
人の跳びが数字に出ない (1 回目の版で「ぎゅん」と動いたのに、全体の PSNR では普通の 1 コマ分に見えた)。

ffmpeg と numpy を使う。make・measure は torch と Practical-RIFE 4.25 の train_log (IFNet_HDv3.py・flownet.pkl) も使う。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

import numpy as np

KEEP = 0.7  # 係数を決めるのに使う画素の割合 (参照との差が小さい順)


def probe(path: Path) -> tuple[float, int]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,nb_frames", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    s = json.loads(out)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return float(num) / float(den), int(s["nb_frames"])


def decode(path: Path, width: int, height: int, first: int = 0, last: int | None = None) -> np.ndarray:
    """コマ first..last (両端を含む) を RGB の float32 (0〜1) で返す。回転は ffmpeg が直す。"""
    trim = f"trim=start_frame={first}" + (f":end_frame={last + 1}" if last is not None else "") + ",setpts=PTS-STARTPTS,"
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"{trim}scale={width}:{height}:flags=area,format=rgb24", "-f", "rawvideo", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, height, width, 3).astype(np.float32) / 255.0


def gain(ref: np.ndarray, frame: np.ndarray) -> np.ndarray:
    """frame に掛けると ref に近づく RGB ごとの係数 (動いている所を除いて決める)。"""
    keep = np.ones(ref.shape[:2], bool)
    g = np.ones(3, np.float32)
    for _ in range(3):
        f, r = frame[keep], ref[keep]
        g = (f * r).sum(0) / np.maximum((f * f).sum(0), 1e-6)
        resid = np.abs(ref - frame * g).mean(-1)
        keep = resid <= np.quantile(resid, KEEP)
    return g


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse < 1e-10 else 10 * np.log10(1.0 / mse)


def luma(x: np.ndarray) -> np.ndarray:
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def cmd_scan(args: argparse.Namespace) -> None:
    fps, _ = probe(args.video)
    v = decode(args.video, 108, 192)
    step = max(1, round(fps * args.every))
    print("秒\tコマ\t明るさ(0-255)\t動き(前のコマとの差、明るさ合わせ後、0-255)")
    for i in range(0, len(v), step):
        motion = 0.0 if i == 0 else float(np.abs(v[i] - v[i - 1] * gain(v[i], v[i - 1])).mean() * 255)
        print(f"{i / fps:.1f}\t{i}\t{luma(v[i]).mean() * 255:.1f}\t{motion:.2f}")


def cmd_exposure(args: argparse.Namespace) -> None:
    """自動露出の揺れ: 各コマを参照のコマに合わせる係数 (明るさの比) と、動いていない画素の差を合わせる前と後で出す。"""
    fps, _ = probe(args.video)
    v = decode(args.video, 108, 192)
    ref = v[args.ref]
    w = np.array([0.2126, 0.7152, 0.0722], np.float32)
    print("秒\tコマ\t係数(明るさ比)\t静止画素の差 前(0-255)\t後\tPSNR 前\t後")
    for i in range(0, len(v), max(1, round(fps * args.every))):
        g = gain(ref, v[i])
        matched = np.clip(v[i] * g, 0, 1)
        resid = np.abs(ref - matched).mean(-1)
        keep = resid <= np.quantile(resid, KEEP)  # 動いている所を除く
        before = float(np.abs(ref - v[i]).mean(-1)[keep].mean() * 255)
        after = float(resid[keep].mean() * 255)
        print(f"{i / fps:.1f}\t{i}\t{float(g @ w):.3f}\t{before:.2f}\t{after:.2f}\t{psnr(ref, v[i]):.2f}\t{psnr(ref, matched):.2f}")


SEARCH_W, SEARCH_H = 54, 96  # 組を探すときの大きさ
MEASURE_W, MEASURE_H = 270, 480  # 動きを測るときの大きさ
MASK_STD = 0.04  # 動く所の印: 時間方向の明るさの標準偏差 (0〜1) がこれより大きい画素
MASK_GROW = 0.03  # 動く所の印を広げる幅 (絵の幅に対する割合)
LOCAL = 15  # つなぎ目の前後の自然な動きとして比べるコマ数 (0.5 秒)
PASS_RATIO = 2.0  # つなぎ目の動きの変わり方が、前後の自然な動きの何倍までなら合格とするか


def motion_mask(video: Path, width: int, height: int, first: int, last: int) -> np.ndarray:
    """人の動く所: コマ first..last の明るさの、時間方向の標準偏差が大きい画素を広げたもの (カメラ固定が前提)。"""
    y = luma(decode(video, width, height, first, last))
    mask = y.std(0) > MASK_STD
    r = max(1, round(width * MASK_GROW))
    grown = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            grown |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return grown


def person_distance(y: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """動く所だけで、コマ同士の明るさの差の平均 (0〜1) の表 D[i, j]。"""
    p = y[:, mask]
    d = np.empty((len(p), len(p)), np.float32)
    for i in range(0, len(p), 16):
        d[i : i + 16] = np.abs(p[i : i + 16, None] - p[None]).mean(-1)
    return d


def search_range(args: argparse.Namespace, fps: float, total: int) -> tuple[int, int]:
    return round(args.start * fps), min(round(args.end * fps), total - 1)


def cmd_pair(args: argparse.Namespace) -> None:
    """xfade: コマ a の前後と b の前後の窓 (b-L..b+k と a-L..a+k) が、動く所でいちばん似た組。動きの向きまで合う組が上に来る。
    pingpong: 往復の折り返し a・b で、人がいちばん止まっている組 (前後のコマの差が小さい)。"""
    fps, total = probe(args.video)
    lo, hi = search_range(args, fps, total)
    y = luma(decode(args.video, SEARCH_W, SEARCH_H, 0, hi))
    mask = motion_mask(args.video, SEARCH_W, SEARCH_H, lo, hi)
    d = person_distance(y, mask) * 255
    step = np.array([d[i, i + 1] for i in range(len(d) - 1)] + [np.nan])
    min_len, max_len = round(args.min_len * fps), round(args.max_len * fps)
    rows = []
    if args.mode == "xfade":
        L, k = args.blend, args.after
        for a in range(max(lo, L), hi + 1):
            for b in range(a + min_len, min(a + max_len, hi - k) + 1):
                window = [d[a + o, b + o] for o in range(-L, k + 1)]
                rows.append({"a": a, "b": b, "cost": float(np.mean(window)), "pose": float(d[a, b]),
                             "worst": float(np.max(window)), "step_median": float(np.nanmedian(step[lo:hi]))})
    else:
        for a in range(max(lo, 1), hi):
            for b in range(a + min_len, min(a + max_len, hi - 1) + 1):
                # 折り返しで止まっているほど自然 (前後のコマの差の平均)
                sa, sb = (step[a - 1] + step[a]) / 2, (step[b - 1] + step[b]) / 2
                rows.append({"a": a, "b": b, "cost": float(sa + sb), "speed_a": float(sa), "speed_b": float(sb),
                             "step_median": float(np.nanmedian(step[lo:hi]))})
    rows.sort(key=lambda r: r["cost"])
    for r in rows[: args.top]:
        r.update(a_sec=round(r["a"] / fps, 3), b_sec=round(r["b"] / fps, 3), len_sec=round((r["b"] - r["a"]) / fps, 3))
        print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, ensure_ascii=False))


RIFE_SCALES = [16, 8, 4, 2, 1]
# Practical-RIFE 4.25 のリリースの train_log
RIFE_HASHES = {
    "IFNet_HDv3.py": "655b4c772b037967b86c2dd31c8fa3b5323b79dd9a0e0088708d89149bbc8a32",
    "flownet.pkl": "6615790efd627772917205db291f51cd392528a157ecbb2ecaeec3bff8eb6de2",
}


def verified(path: Path) -> Path:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != RIFE_HASHES[path.name]:
        raise ValueError(f"{path} の SHA-256 が {digest} (期待 {RIFE_HASHES[path.name]})")
    return path


class Rife:
    """RIFE 4.25 で、2 枚のあいだのコマと、2 枚のあいだの動きを出す。"""

    def __init__(self, weights: Path, width: int, height: int) -> None:
        import torch

        def warp(image, flow):
            # Practical-RIFE の warp は大きさごとの格子を device に決め打ちで持つので、その場で格子を作る版に差し替える
            h, w = flow.shape[2], flow.shape[3]
            xs = torch.arange(w, dtype=flow.dtype)
            ys = torch.arange(h, dtype=flow.dtype)
            x = (xs.view(1, 1, 1, -1) + flow[:, 0:1]) * (2.0 / (w - 1)) - 1.0
            y = (ys.view(1, 1, -1, 1) + flow[:, 1:2]) * (2.0 / (h - 1)) - 1.0
            grid = torch.cat([x, y], 1).permute(0, 2, 3, 1)
            return torch.nn.functional.grid_sample(image, grid, mode="bilinear", padding_mode="border", align_corners=True)

        # IFNet_HDv3.py は model.warplayer から warp を import する
        warplayer = types.ModuleType("model.warplayer")
        warplayer.warp = warp
        sys.modules.setdefault("model", types.ModuleType("model"))
        sys.modules["model.warplayer"] = warplayer
        spec = importlib.util.spec_from_file_location("IFNet_HDv3", verified(weights / "IFNet_HDv3.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        net = module.IFNet()
        state = torch.load(verified(weights / "flownet.pkl"), map_location="cpu", weights_only=True)
        state = {k.removeprefix("module."): v for k, v in state.items()}
        net.load_state_dict({k: v for k, v in state.items() if not k.startswith(("teacher.", "caltime."))})

        self.torch, self.warp, self.net = torch, warp, net.eval()
        self.w, self.h = width, height
        self.ph, self.pw = -(-height // 64) * 64, -(-width // 64) * 64

    def _t(self, x: np.ndarray):
        t = self.torch.from_numpy(np.ascontiguousarray(x, np.float32)).permute(2, 0, 1)[None]
        return self.torch.nn.functional.pad(t, (0, self.pw - self.w, 0, self.ph - self.h), mode="replicate")

    def _motion(self, f0, f1, t: float):
        """[1, 5, H, W]: 0〜1 面が時刻 t から f0 を引く flow、2〜3 面が f1 を引く flow、4 面が f0 の重み。"""
        with self.torch.no_grad():
            timestep = self.torch.full((1, 1, 1, 1), t)
            flow_list, mask, _ = self.net(self.torch.cat((f0, f1), 1), timestep, RIFE_SCALES)
        return self.torch.cat((flow_list[-1], self.torch.sigmoid(mask)), 1)

    def morph(self, x: np.ndarray, y: np.ndarray, t: float) -> np.ndarray:
        f0, f1 = self._t(x), self._t(y)
        m = self._motion(f0, f1, t)
        mask = m[:, 4:5]
        out = (self.warp(f0, m[:, 0:2]) * mask + self.warp(f1, m[:, 2:4]) * (1 - mask)).clamp(0, 1)
        return out[0, :, : self.h, : self.w].permute(1, 2, 0).numpy()

    def flow(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """x から y への動き (画素、[h, w, 2])。真ん中の時刻から両方を引く flow の差。"""
        m = self._motion(self._t(x), self._t(y), 0.5)[0]
        return (m[2:4] - m[0:2])[:, : self.h, : self.w].permute(1, 2, 0).numpy()


def measure(loop: np.ndarray, mask: np.ndarray, rife: Rife, zone: list[int]) -> dict:
    """ループを 1 周として (最後 → 最初も含めて) 1 コマごとの動きを測り、つなぎ目の区間 zone (step の番号) と、それ以外を比べる。
    step i はコマ i → i+1。speed: 動く所の動きの大きさ (px/コマ)。jerk: 前の step との動きの違いの大きさ (px/コマ、「ぎゅん」)。
    diff: 動く所の明るさの差 (0〜255)。"""
    n = len(loop)
    flows = [rife.flow(loop[i], loop[(i + 1) % n]) for i in range(n)]
    y = luma(loop)
    speed = np.array([np.linalg.norm(f, axis=-1)[mask].mean() for f in flows])
    jerk = np.array([np.linalg.norm(flows[i] - flows[i - 1], axis=-1)[mask].mean() for i in range(n)])  # i=0 は最後 → 最初の前後
    # 体ごとずれる動き (動く所の大半が同じに動く) は手の動きの平均に埋もれるので、中央値でも測る
    body_speed = np.array([np.median(np.linalg.norm(f, axis=-1)[mask]) for f in flows])
    body_jerk = np.array([np.median(np.linalg.norm(flows[i] - flows[i - 1], axis=-1)[mask]) for i in range(n)])
    diff = np.array([np.abs(y[(i + 1) % n] - y[i])[mask].mean() * 255 for i in range(n)])
    zone_set = {z % n for z in zone}
    # jerk は step i と i-1 をまたぐので、つなぎ目の区間の 1 つ後まで含める
    jerk_zone = zone_set | {(z + 1) % n for z in zone_set}

    def summary(v: np.ndarray, zs: set[int]) -> dict:
        z = [v[i] for i in sorted(zs)]
        rest = v[[i for i in range(n) if i not in zs]]
        # つなぎ目のすぐ前後 (LOCAL コマずつ、つなぎ目の区間を除く) の自然な動き
        near = sorted({(z0 + o) % n for z0 in zs for o in range(-LOCAL, LOCAL + 1)} - zs)
        local = float(np.median(v[near]))
        return {"zone_max": round(float(max(z)), 3), "local_median": round(local, 3), "ratio": round(float(max(z)) / max(local, 1e-6), 2),
                "inner_median": round(float(np.median(rest)), 3), "inner_p95": round(float(np.percentile(rest, 95)), 3)}

    result = {"speed": summary(speed, zone_set), "jerk": summary(jerk, jerk_zone), "body_speed": summary(body_speed, zone_set),
              "body_jerk": summary(body_jerk, jerk_zone), "diff": summary(diff, zone_set)}
    # 合否の目安: つなぎ目の区間の動きの変わり方 (jerk・body_jerk) が、すぐ前後の自然な動きの PASS_RATIO 倍以下
    # (1 回目の版は、話す・待機とも 5〜7 倍で、目で見て「ぎゅん」と動いた)
    result["pass"] = all(result[k]["ratio"] <= PASS_RATIO for k in ("jerk", "body_jerk"))
    series = {"speed": speed, "jerk": jerk, "body_speed": body_speed, "body_jerk": body_jerk, "diff": diff}
    result["per_step"] = {"zone_steps": sorted(zone_set), **{k: [round(float(x), 3) for x in v] for k, v in series.items()}}
    return result


def measuring_tools(args: argparse.Namespace) -> tuple[np.ndarray, Rife]:
    fps, total = probe(args.video)
    lo, hi = search_range(args, fps, total)
    mask = motion_mask(args.video, MEASURE_W, MEASURE_H, lo, hi)
    return mask, Rife(args.weights, MEASURE_W, MEASURE_H)


def shrink(frames: np.ndarray) -> np.ndarray:
    """測る大きさ (MEASURE_W×MEASURE_H) に 2×2 の平均で縮める (540×960 → 270×480)。"""
    h, w = frames.shape[1] // MEASURE_H, frames.shape[2] // MEASURE_W
    return frames.reshape(len(frames), MEASURE_H, h, MEASURE_W, w, 3).mean((2, 4))


def write_video(path: Path, seq: np.ndarray, fps: float) -> None:
    h, w = seq.shape[1:3]
    data = (np.clip(seq, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "-",
         "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)],
        input=data, check=True,
    )


def cmd_make(args: argparse.Namespace) -> None:
    """xfade: コマ a..b-1 の最後の L コマを、a-L..a-1 へ RIFE で少しずつ寄せる (2 本の流れを重ねて溶かす。動きは止まらない)。
    pingpong: a..b を順に流し、b-1..a+1 を逆に流す (つなぎ目が無い)。"""
    fps, _ = probe(args.video)
    w, h = args.width, args.height
    L = args.blend
    first = args.a - L if args.mode == "xfade" else args.a
    frames = decode(args.video, w, h, first, args.b)  # first..b
    if args.exposure == "match":
        ref = frames[args.a - first]
        frames = np.stack([np.clip(f * gain(ref, f), 0, 1) for f in frames])

    def at(i: int) -> np.ndarray:
        return frames[i - first]

    mask, rife_measure = measuring_tools(args)
    if args.mode == "xfade":
        rife = Rife(args.weights, w, h)
        body = [at(i) for i in range(args.a, args.b - L)]
        tail = [rife.morph(at(args.b - L + i), at(args.a - L + i), (i + 1) / (L + 1)) for i in range(L)]
        loop = np.stack(body + tail)
        zone = list(range(len(body) - 1, len(loop)))  # 溶かし始めの手前から最後 → 最初まで
    else:
        fwd = [at(i) for i in range(args.a, args.b + 1)]
        loop = np.stack(fwd + fwd[-2:0:-1])
        zone = [len(fwd) - 2, len(fwd) - 1, len(loop) - 1, 0]  # 2 つの折り返しの前後

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    write_video(out / f"{args.name}.mp4", loop, fps)
    write_video(out / f"{args.name}-x{args.repeat}.mp4", np.concatenate([loop] * args.repeat), fps)
    m = measure(shrink(loop), mask, rife_measure, zone)
    metrics = {"name": args.name, "mode": args.mode, "a": args.a, "b": args.b, "a_sec": round(args.a / fps, 3), "b_sec": round(args.b / fps, 3),
               "blend": L if args.mode == "xfade" else None, "exposure": args.exposure, "frames": len(loop), "seconds": round(len(loop) / fps, 3), **m}
    (out / f"{args.name}.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in metrics.items() if k != "per_step"}, ensure_ascii=False))


def cmd_measure(args: argparse.Namespace) -> None:
    """作ったループ (mp4) を測る。--zone はつなぎ目の区間の step の番号 (例: 210:214)。"""
    loop = decode(args.loop, MEASURE_W, MEASURE_H)
    mask, rife = measuring_tools(args)
    lo, hi = (int(x) for x in args.zone.split(":"))
    m = measure(loop, mask, rife, list(range(lo, hi)))
    (args.out).write_text(json.dumps({"loop": str(args.loop), **m}, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in m.items() if k != "per_step"}, ensure_ascii=False))

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("video", type=Path)
    s.add_argument("--every", type=float, default=0.5, help="何秒ごとに出すか")
    s.set_defaults(func=cmd_scan)
    s = sub.add_parser("exposure")
    s.add_argument("video", type=Path)
    s.add_argument("--ref", type=int, required=True, help="参照のコマの番号 (ループの最初のコマ)")
    s.add_argument("--every", type=float, default=0.5)
    s.set_defaults(func=cmd_exposure)
    def common(s: argparse.ArgumentParser) -> None:
        s.add_argument("video", type=Path)
        s.add_argument("--start", type=float, required=True, help="使う区間の始め (秒)。動く所の印もこの区間から作る")
        s.add_argument("--end", type=float, required=True, help="使う区間の終わり (秒)")

    s = sub.add_parser("pair")
    common(s)
    s.add_argument("--mode", choices=["xfade", "pingpong"], required=True)
    s.add_argument("--min-len", type=float, required=True, help="ループ (往復なら片道) の長さの下限 (秒)")
    s.add_argument("--max-len", type=float, default=1e9, help="長さの上限 (秒)")
    s.add_argument("--blend", type=int, default=12, help="xfade で溶かすコマ数 (窓の前側)")
    s.add_argument("--after", type=int, default=3, help="xfade の窓の後ろ側のコマ数")
    s.add_argument("--top", type=int, default=10)
    s.set_defaults(func=cmd_pair)
    s = sub.add_parser("make")
    common(s)
    s.add_argument("--mode", choices=["xfade", "pingpong"], required=True)
    s.add_argument("--a", type=int, required=True, help="最初のコマの番号")
    s.add_argument("--b", type=int, required=True, help="最後のコマの番号")
    s.add_argument("--blend", type=int, default=12, help="xfade で溶かすコマ数 (12 で 0.4 秒)")
    s.add_argument("--exposure", choices=["none", "match"], default="none")
    s.add_argument("--width", type=int, default=540)
    s.add_argument("--height", type=int, default=960)
    s.add_argument("--repeat", type=int, default=4, help="確かめ用に何回つなぐか")
    s.add_argument("--weights", type=Path, required=True, help="Practical-RIFE 4.25 の train_log")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--name", required=True)
    s.set_defaults(func=cmd_make)
    s = sub.add_parser("measure")
    common(s)
    s.add_argument("--loop", type=Path, required=True, help="測るループの mp4 (1 周分)")
    s.add_argument("--zone", required=True, help="つなぎ目の区間の step の番号 (始め:終わり、終わりは含まない)")
    s.add_argument("--weights", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True, help="数値の JSON")
    s.set_defaults(func=cmd_measure)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

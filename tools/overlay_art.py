"""決定稿の絵と、作った立体のシルエットを同じ高さにそろえて重ねる。

これまで「画像から起こした下絵（膨らんだ塊）」に合わせていたが、それでは太くなる。
**決定稿の絵そのもの**と比べるのが答え合わせになる。

使い方:
  python tools/overlay_art.py <決定稿の画像> <立体のレンダ> <出力.png>

赤 = 決定稿、青 = 作った立体、紫 = 重なっている所。
足の裏をそろえ、全高が同じになるように拡大縮小してから重ねる。
"""
import sys
from pathlib import Path

from PIL import Image

THRESHOLD = 26
EDGE = 8


def silhouette(path):
    """背景との色差でシルエットを取り、切り詰めて返す。"""
    img = Image.open(path).convert("RGB")
    w, h = img.size
    px = img.load()
    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    for y in range(h):
        lr = lg = lb = rr = rg = rb = 0
        for x in range(EDGE):
            r, g, b = px[x, y]
            lr, lg, lb = lr + r, lg + g, lb + b
            r, g, b = px[w - 1 - x, y]
            rr, rg, rb = rr + r, rg + g, rb + b
        lr, lg, lb = lr / EDGE, lg / EDGE, lb / EDGE
        rr, rg, rb = rr / EDGE, rg / EDGE, rb / EDGE
        for x in range(w):
            t = x / (w - 1)
            r, g, b = px[x, y]
            if (abs(r - (lr + (rr - lr) * t)) + abs(g - (lg + (rg - lg) * t))
                    + abs(b - (lb + (rb - lb) * t))) > THRESHOLD:
                mp[x, y] = 255
    # 塗りつぶしてはいけない。股の間・脇の隙間・アンテナの間まで埋まって別の形になる
    # （2026-11-29 開発者の指摘）。ここでは「点々としたゴミ」だけを消す。
    mp = mask.load()
    min_run = max(2, w // 50)
    for y in range(h):
        xs = [x for x in range(w) if mp[x, y] > 0]
        if not xs:
            continue
        runs, start_x, prev = [], xs[0], xs[0]
        for x in xs[1:]:
            if x - prev <= 1:
                prev = x
                continue
            runs.append((start_x, prev))
            start_x = prev = x
        runs.append((start_x, prev))
        for a, b in runs:
            if b - a + 1 < min_run:
                for x in range(a, b + 1):
                    mp[x, y] = 0
    box = mask.getbbox()
    return mask.crop(box) if box else mask


def row_extent(px, w, y):
    """その行の、ゴミを除いた左端と右端。無ければ None。"""
    xs = [x for x in range(w) if px[x, y] > 100]
    return (xs[0], xs[-1]) if xs else None


def main():
    art_path, mesh_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    art = silhouette(art_path)
    mesh = silhouette(mesh_path)

    # 全高をそろえる
    height = 760
    art = art.resize((max(1, round(art.width * height / art.height)), height), Image.LANCZOS)
    mesh = mesh.resize((max(1, round(mesh.width * height / mesh.height)), height), Image.LANCZOS)

    w = max(art.width, mesh.width) + 60
    canvas = Image.new("RGB", (w, height + 40), (22, 26, 31))
    red = Image.new("RGB", art.size, (210, 60, 50))
    blue = Image.new("RGB", mesh.size, (60, 130, 220))
    canvas.paste(red, ((w - art.width) // 2, 20), art)
    # 重なりが分かるように、青は半分の濃さで重ねる
    faded = mesh.point(lambda v: v // 2)
    canvas.paste(blue, ((w - mesh.width) // 2, 20), faded)
    canvas.save(out_path)

    # 数値でも出す（高さごとの幅の比。全高を 1 とする）
    print("高さ(頭0.0/足1.0)  決定稿  立体   差")
    ap, mp = art.load(), mesh.load()
    for ratio in [0.06, 0.14, 0.22, 0.30, 0.38, 0.46, 0.54, 0.62, 0.70, 0.78, 0.86, 0.94]:
        y = min(height - 1, int(height * ratio))
        ae = row_extent(ap, art.width, y)
        me = row_extent(mp, mesh.width, y)
        aw = (ae[1] - ae[0]) / height if ae else 0
        mw = (me[1] - me[0]) / height if me else 0
        mark = "  <<太い" if mw > aw * 1.18 else ("  <<細い" if mw < aw * 0.82 else "")
        print(f"   {ratio:.2f}          {aw:.3f}  {mw:.3f}  {mw - aw:+.3f}{mark}")
    print(f"\n最大幅  決定稿 {art.width / height:.3f}   立体 {mesh.width / height:.3f}")


if __name__ == "__main__":
    main()

from io import BytesIO
from pathlib import PurePosixPath as Path
from zipfile import ZipFile, ZIP_DEFLATED
from collections import Counter
import hashlib, json, random, math
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageOps
import yaml
from openpyxl import Workbook


def demo(kind):
    """Deterministic geometric test fixtures, not model benchmarks."""
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        road = kind == "Traffic"
        z.writestr("classes.txt", "car\nbus" if road else "apple\norange")
        for i in range(50):
            rng = random.Random(i)
            img = Image.new("RGB", (640, 360), "#bce0ed" if road else "#f5ead2")
            d = ImageDraw.Draw(img)
            if road:
                for x in range(0, 640, 64):
                    d.rectangle((x, rng.randint(30, 100), x + 59, 155), "#829cae")
                d.rectangle((0, 140, 640, 360), "#415267")
                for x in range(0, 640, 80):
                    d.rectangle((x, 245, x + 48, 249), "white")
            rows = []
            for j in range(2):
                c = (i + j) % 2
                x = 155 + j * 320 + rng.randint(-40, 40)
                y = rng.randint(160, 210)
                if road:
                    h = 70 + c * 34
                    d.rounded_rectangle(
                        (x - 95, y - h, x + 95, y), 12, "#ed8041" if c else "#128e94"
                    )
                    for k in range(3):
                        d.rectangle(
                            (x - 83 + k * 57, y - h + 10, x - 35 + k * 57, y - h + 42),
                            "#eaf5fc",
                        )
                    for a in [x - 57, x + 57]:
                        d.ellipse((a - 16, y - 16, a + 16, y + 16), "#1b2335")
                    rows.append(f"{c} {x/640} {(y-h/2+8)/360} {190/640} {(h+16)/360}")
                else:
                    r = rng.randint(65, 95)
                    d.ellipse(
                        (x - r, y - r, x + r, y + r), "#ed9537" if c else "#d24b45"
                    )
                    d.ellipse((x - 34, y - 42, x - 17, y - 20), "#ffe1ab")
                    p = [
                        (
                            (x + r * math.cos(t * math.pi / 12)) / 640,
                            (y + r * math.sin(t * math.pi / 12)) / 360,
                        )
                        for t in range(24)
                    ]
                    rows.append(str(c) + " " + " ".join(str(v) for pt in p for v in pt))
            buf = BytesIO()
            img.save(buf, "PNG")
            if i == 0:
                first = buf.getvalue()
            bad = kind == "QC challenge"
            z.writestr(
                f"images/sample_{i:02}.png",
                (
                    (first if i == 1 else b"broken")
                    if bad and i in (1, 2)
                    else buf.getvalue()
                ),
            )
            if bad:
                if i == 3:
                    continue
                if i == 1:
                    rows = []
                if i == 4:
                    rows.append(rows[0])
                if i == 5:
                    rows.append("8 .5 .5 .1 .1")
                if i == 6:
                    rows.append("0 .98 .5 .3 .1")
            z.writestr(f"labels/sample_{i:02}.txt", "\n".join(rows))
    return out.getvalue()


def valid(a):
    p = a["p"]
    return (
        a["label"]
        and len(p) >= 3
        and all(0 <= x <= 1 and 0 <= y <= 1 for x, y in p)
        and abs(sum(x * v - y * u for (x, y), (u, v) in zip(p, p[1:] + p[:1]))) > 1e-10
    )


def rect(x, y, w, h):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def parse(row, names):
    k, *s = row.split()
    if not k.isdigit() or int(k) >= len(names):
        raise ValueError("Unknown class ID")
    v = list(map(float, s))
    if len(v) == 4:
        x, y, w, h = v
        if w <= 0 or h <= 0:
            raise ValueError("Invalid dimensions")
        p = rect(x - w / 2, y - h / 2, w, h)
    elif len(v) >= 6 and len(v) % 2 == 0:
        p = [v[i : i + 2] for i in range(0, len(v), 2)]
    else:
        raise ValueError("Invalid column count")
    a = dict(label=names[int(k)], p=p, box=len(v) == 4)
    if not valid(a):
        raise ValueError("Out of bounds or zero area")
    return a


def load(files, names):
    assets = {}
    labels = {}
    issues = []
    seen = {}
    total = 0

    def add(name, b):
        nonlocal total
        name = Path(name.replace("\\", "/"))
        if name.name.startswith(".") or "__MACOSX" in name.parts:
            return
        ext = name.suffix.lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".txt"):
            return
        total += len(b)
        if total > 110_000_000:
            raise ValueError("Unpacked size exceeds 110 MB")
        target = labels if ext == ".txt" else assets
        if name.stem in target:
            raise ValueError("Repeated filename stem: " + name.stem)
        target[name.stem] = b

    for f, b in files:
        if f.lower().endswith(".zip"):
            with ZipFile(BytesIO(b)) as z:
                if len(z.infolist()) > 3000:
                    raise ValueError("Too many entries")
                for info in z.infolist():
                    if info.file_size + total > 110_000_000:
                        raise ValueError("ZIP too large")
                    if info.filename.lower().endswith(
                        (".jpg", ".jpeg", ".png", ".webp", ".txt")
                    ):
                        add(info.filename, z.read(info))
        else:
            add(f, b)
    if len(assets) > 500:
        raise ValueError("Maximum 500 images")
    if "classes" in labels:
        names = labels.pop("classes").decode("utf-8-sig").splitlines()
    names = [n.strip() for n in names]
    if not names or not all(names) or len(set(names)) != len(names):
        raise ValueError("Check class names")
    data = []
    pixels = 0
    for key, b in sorted(assets.items()):
        raw = labels.pop(key, None)
        try:
            im = Image.open(BytesIO(b))
            if im.width * im.height > 16_000_000:
                raise ValueError()
            im = ImageOps.exif_transpose(im).convert("RGB")
        except Exception:
            issues.append([key, "Unreadable or over 16 MP"])
            continue
        pixels += im.width * im.height
        if pixels > 100_000_000:
            raise ValueError("Over 100 MP total. Use smaller batches.")
        digest = hashlib.sha256(str(im.size).encode() + im.tobytes()).hexdigest()
        if digest in seen:
            issues.append([key, "Duplicate pixels of " + seen[digest]])
        seen[digest] = key
        ann = []
        if raw is None:
            issues.append([key, "No TXT supplied"])
        else:
            if len(raw) > 2_000_000:
                raise ValueError("Label file too large")
            for j, row in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
                if not row.strip():
                    continue
                try:
                    a = parse(row, names)
                    if a in ann:
                        raise ValueError("Repeated annotation")
                    ann.append(a)
                except ValueError as e:
                    issues.append([key, f"Line {j}: {e}"])
        buf = BytesIO()
        im.save(buf, "PNG")
        data.append(
            dict(
                key=key,
                b=buf.getvalue(),
                size=im.size,
                digest=digest,
                ann=ann,
                review=False,
            )
        )
    issues.extend([k, "TXT without image"] for k in labels)
    if not data:
        raise ValueError("No usable images")
    return data, names, issues


def report(data, issues):
    wb = Workbook()
    s = wb.active
    s.title = "Review"
    s.append(["Source", "Objects", "Reviewed", "Width", "Height"])

    def safe(v):
        return "'" + v if v.startswith(("=", "+", "-", "@")) else v

    for r in data:
        s.append([safe(r["key"]), len(r["ann"]), r["review"], *r["size"]])
    s = wb.create_sheet("Import issues")
    s.append(["Source", "Finding"])
    for k, v in issues:
        s.append([safe(k), safe(v)])
    s = wb.create_sheet("Classes")
    s.append(["Class", "Instances"])
    for k, v in Counter(a["label"] for r in data for a in r["ann"]).items():
        s.append([safe(k), v])
    for s in wb:
        s.freeze_panes = "A2"
        s.column_dimensions["A"].width = 35
        s.column_dimensions["B"].width = 55
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def export(data, names, issues):
    out = BytesIO()
    ids = list(dict.fromkeys(r["digest"] for r in data))
    random.Random(42).shuffle(ids)
    n = len(ids)
    hold = max(1, round(n * 0.1)) if n >= 3 else 0
    folds = {
        k: ("val" if i < hold else "test" if i < 2 * hold else "train")
        for i, k in enumerate(ids)
    }
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        z.writestr("audit.xlsx", report(data, issues))
        for fmt in ("detect", "segment"):
            z.writestr(fmt + "/classes.txt", "\n".join(names))
            z.writestr(
                fmt + "/data.yaml",
                yaml.safe_dump(
                    dict(
                        train="images/train",
                        val="images/val",
                        test="images/test",
                        names=names,
                    )
                ),
            )
        for split in ["train", "val", "test"]:
            coco = dict(
                images=[],
                annotations=[],
                categories=[dict(id=i + 1, name=k) for i, k in enumerate(names)],
            )
            for i, r in enumerate(data, 1):
                if folds[r["digest"]] != split:
                    continue
                w, h = r["size"]
                stem = f"item_{i:04}"
                file = stem + ".png"
                coco["images"].append(
                    dict(id=i, file_name=file, width=w, height=h, source=r["key"])
                )
                root = ET.Element("annotation")
                ET.SubElement(root, "filename").text = file
                size = ET.SubElement(root, "size")
                for key, v in [("width", w), ("height", h), ("depth", 3)]:
                    ET.SubElement(size, key).text = str(v)
                rows = []
                polys = []
                mask = Image.new("L", (w, h))
                for a in r["ann"]:
                    k = names.index(a["label"])
                    p = a["p"]
                    xs, ys = zip(*p)
                    x = min(xs)
                    y = min(ys)
                    dx = max(xs) - x
                    dy = max(ys) - y
                    rows.append(" ".join(map(str, [k, x + dx / 2, y + dy / 2, dx, dy])))
                    xy = [(u * w, v * h) for u, v in p]
                    area = dx * dy * w * h
                    seg = []
                    if not a["box"]:
                        polys.append(
                            " ".join(map(str, [k] + [v for pt in p for v in pt]))
                        )
                        ImageDraw.Draw(mask).polygon(xy, fill=255)
                        area = (
                            abs(
                                sum(
                                    u * t - v * s
                                    for (u, v), (s, t) in zip(xy, xy[1:] + xy[:1])
                                )
                            )
                            / 2
                        )
                        seg = [[v for pt in xy for v in pt]]
                    coco["annotations"].append(
                        dict(
                            id=len(coco["annotations"]) + 1,
                            image_id=i,
                            category_id=k + 1,
                            bbox=[x * w, y * h, dx * w, dy * h],
                            area=area,
                            segmentation=seg,
                            iscrowd=0,
                        )
                    )
                    obj = ET.SubElement(root, "object")
                    ET.SubElement(obj, "name").text = a["label"]
                    bb = ET.SubElement(obj, "bndbox")
                    for key, v in zip(
                        ["xmin", "ymin", "xmax", "ymax"],
                        [
                            math.floor(x * w) + 1,
                            math.floor(y * h) + 1,
                            math.ceil((x + dx) * w),
                            math.ceil((y + dy) * h),
                        ],
                    ):
                        ET.SubElement(bb, key).text = str(v)
                z.writestr(
                    f"voc/{split}/{stem}.xml", ET.tostring(root, encoding="utf-8")
                )
                for fmt, lines in [("detect", rows), ("segment", polys)]:
                    if fmt == "segment" and (len(rows) != len(polys) or not polys):
                        continue
                    z.writestr(f"{fmt}/images/{split}/{file}", r["b"])
                    z.writestr(f"{fmt}/labels/{split}/{stem}.txt", "\n".join(lines))
                if polys:
                    buf = BytesIO()
                    mask.save(buf, "PNG")
                    z.writestr(f"masks/{split}/{file}", buf.getvalue())
                    im = Image.open(BytesIO(r["b"]))
                    im.putalpha(mask)
                    buf = BytesIO()
                    im.save(buf, "PNG")
                    z.writestr(f"cutouts/{split}/{file}", buf.getvalue())
            z.writestr(f"coco/{split}.json", json.dumps(coco, ensure_ascii=False))
    return out.getvalue()

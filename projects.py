"""Local review history and recovery from Annotation Studio exports."""

import json, sqlite3, os
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from core import load, valid, rect


def db():
    folder = Path.home() / "AnnotationStudio"
    folder.mkdir(exist_ok=True)
    conn = sqlite3.connect(folder / "studio.sqlite3")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, title TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, meta TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS frames(snapshot INTEGER, seq INTEGER, info TEXT, png BLOB, PRIMARY KEY(snapshot,seq))"
    )
    return conn


def save_project(title, data, names, issues, pos):
    with db() as c:
        i = c.execute(
            "INSERT INTO snapshots(title, meta) VALUES (?,?)",
            (title, json.dumps([names, issues, pos])),
        ).lastrowid
        c.executemany(
            "INSERT INTO frames VALUES (?,?,?,?)",
            (
                (i, j, json.dumps({k: v for k, v in r.items() if k != "b"}), r["b"])
                for j, r in enumerate(data)
            ),
        )
    return i


def history():
    with db() as c:
        return c.execute(
            "SELECT id,title,created FROM snapshots ORDER BY id DESC"
        ).fetchall()


def restore(i):
    with db() as c:
        names, issues, pos = json.loads(
            c.execute("SELECT meta FROM snapshots WHERE id=?", (i,)).fetchone()[0]
        )
        data = [
            dict(json.loads(info), b=b)
            for info, b in c.execute(
                "SELECT info,png FROM frames WHERE snapshot=? ORDER BY seq", (i,)
            )
        ]
    return data, names, issues, pos


def read_export(b):
    with ZipFile(BytesIO(b)) as z:
        if len(z.infolist()) > 8000:
            raise ValueError("Too many entries")
        files = []
        annotations = {}
        keys = {}
        total = 0
        names = (
            z.read("detect/classes.txt").decode().splitlines()
            if z.getinfo("detect/classes.txt").file_size < 100000
            else []
        )
        if not names:
            raise ValueError("Missing classes")
        for split in ("train", "val", "test"):
            entry = f"coco/{split}.json"
            if z.getinfo(entry).file_size > 8000000:
                raise ValueError("COCO file too large")
            doc = json.loads(z.read(entry))
            lookup = {}
            for im in doc["images"]:
                fn = im["file_name"]
                key = Path(fn).stem
                path = "detect/images/" + split + "/" + fn
                total += z.getinfo(path).file_size
                if total > 110000000:
                    raise ValueError("Over 110 MB of PNGs")
                files.append((fn, z.read(path)))
                lookup[im["id"]] = (key, im["width"], im["height"])
                keys[key] = str(im.get("source", key))
                annotations[key] = []
            for obj in doc["annotations"]:
                key, w, h = lookup[obj["image_id"]]
                k = obj["category_id"] - 1
                if not 0 <= k < len(names):
                    raise ValueError("Invalid class")
                seg = obj["segmentation"]
                if seg:
                    coords = seg[0]
                    p = [[x / w, y / h] for x, y in zip(coords[::2], coords[1::2])]
                else:
                    x, y, u, v = obj["bbox"]
                    p = rect(x / w, y / h, u / w, v / h)
                a = dict(label=names[k], box=not seg, p=p)
                if not valid(a):
                    raise ValueError("Invalid geometry")
                annotations[key].append(a)
        data, names, issues = load(files, names)
        if len(data) != len(files):
            raise ValueError("Incomplete images")
        for r in data:
            r.update(ann=annotations[r["key"]], key=keys[r["key"]])
        return (
            data,
            names,
            [[keys.get(k, k), msg] for k, msg in issues if msg != "No TXT supplied"],
            0,
        )

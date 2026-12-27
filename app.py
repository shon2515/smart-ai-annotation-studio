import base64, uuid, os
from projects import save_project, restore, history, read_export
from pathlib import Path
from collections import Counter
import streamlit as st
from streamlit.components.v1 import declare_component
from core import demo, load, export, report, valid, rect, Image, BytesIO

st.set_page_config(page_title="Annotation Studio", layout="wide")
editor = declare_component("studio", path=str(Path(__file__).parent / "editor"))
s = st.session_state


def reset(files, names):
    if len(files) == 1 and files[0][0].lower().endswith(".zip"):
        import zipfile

        with zipfile.ZipFile(BytesIO(files[0][1])) as z:
            if (
                "coco/train.json" in z.namelist()
                and "detect/classes.txt" in z.namelist()
            ):
                d, n, q, i = read_export(files[0][1])
                s.update(data=d, names=n, issues=q, pos=i)
                refresh()
                st.info("Studio export recovered. Review status resets on ZIP import.")
                return
    data, classes, issues = load(files, names)
    s.update(
        data=data,
        names=classes,
        issues=issues,
        pos=0,
        rev=uuid.uuid4().hex,
        archive=None,
    )


def refresh():
    s.rev = uuid.uuid4().hex
    s.archive = None


def move(delta):
    s.pos += delta
    s.rev = uuid.uuid4().hex


if "data" not in s:
    reset([("demo.zip", demo("Traffic"))], [])
s.pos = s.pop("nextpos", s.pos)
with st.sidebar:
    st.title("Annotation Studio")
    st.caption("V2   /   IMAGE LABELING")
    if os.getenv("STUDIO_LOCAL") == "1":
        with st.expander("Local projects", expanded=True):
            title = st.text_input("Project name", "Traffic review")
            if st.button("Save project"):
                number = save_project(title, s.data, s.names, s.issues, s.pos)
                st.success(f"Saved version {number} on this computer")
            versions = history()
            if versions:
                choice = st.selectbox(
                    "Versions (UTC)",
                    versions,
                    format_func=lambda v: f"#{v[0]} {v[1]} · {v[2]}",
                )
                if st.button("Open version"):
                    d, n, q, i = restore(choice[0])
                    s.update(data=d, names=n, issues=q, pos=i)
                    refresh()
            st.caption("Save canvas changes first. Each snapshot stores a full copy.")
    st.caption("01  /  SOURCE")
    kind = st.selectbox("Synthetic practice set", ["Traffic", "Fruit", "QC challenge"])
    if st.button("Load 50 samples", type="primary"):
        reset([("demo.zip", demo(kind))], [])
    st.download_button("Get practice ZIP", demo(kind), kind + ".zip")
    st.divider()
    files = st.file_uploader(
        "Images, YOLO labels or ZIP",
        type=["jpg", "jpeg", "png", "webp", "txt", "zip"],
        accept_multiple_files=True,
    )
    names = st.text_area("Class names in ID order, one per line", "person\ncar\nbus")
    st.caption(
        "classes.txt overrides this list. Loading replaces your session. Export first."
    )
    if st.button("Load my files"):
        try:
            reset([(f.name, f.getvalue()) for f in files], names.splitlines())
        except Exception as e:
            st.error(str(e))
    with st.form("new", clear_on_submit=True):
        name = st.text_input("New class").strip()
        if st.form_submit_button("Add class") and name and name not in s.names:
            s.names.append(name)
            refresh()
    st.caption("Save edits before switching. Save a project or export before closing.")
page = st.radio(
    "Workspace",
    ["Annotate", "Quality control", "Export"],
    horizontal=True,
    label_visibility="collapsed",
)
data = s.data
counts = Counter(a["label"] for r in data for a in r["ann"])
for col, (k, v) in zip(
    st.columns(4),
    [
        ("Images", len(data)),
        ("Objects", sum(counts.values())),
        ("Reviewed", sum(r["review"] for r in data)),
        ("Import findings", len(s.issues)),
    ],
):
    col.metric(k, v)
st.progress(
    sum(r["review"] for r in data) / len(data),
    text=f"Review progress · {sum(not r['review'] for r in data)} pending",
)
if s.get("notice"):
    st.success(s.pop("notice"))
if page == "Annotate":
    l, c, r = st.columns([1, 5, 1])
    l.button("← Prev", disabled=s.pos == 0, on_click=move, args=(-1,))
    r.button("Next →", disabled=s.pos == len(data) - 1, on_click=move, args=(1,))
    c.selectbox(
        "Image",
        range(len(data)),
        key="pos",
        format_func=lambda i: f"{i+1} / {len(data)}   ·   {data[i]['key']}",
        label_visibility="collapsed",
    )
    item = data[s.pos]
    with st.expander("AI suggestions  /  optional YOLO11 segmentation"):
        st.caption(
            "Run on real photos. Replaces existing annotations in the selected scope. First use downloads model weights."
        )
        threshold = st.slider("Confidence", 0.05, 0.95, 0.35)
        scope = st.radio(
            "Scope", ["Current image", "Unreviewed only", "All images"], horizontal=True
        )
        selected = st.multiselect(
            "Keep only these YOLO classes (empty keeps all)",
            s.names,
            help="Use exact pretrained names, such as car.",
        )
        boxes = st.checkbox("Boxes only")
        ok = st.checkbox("Replace annotations and reset review")
        if st.button("Run YOLO", disabled=not ok):
            try:
                from ultralytics import YOLO

                model = YOLO("yolo11n-seg.pt")
                batch = (
                    data
                    if scope == "All images"
                    else (
                        [item]
                        if scope == "Current image"
                        else [r for r in data if not r["review"]]
                    )
                )
                if not batch:
                    raise ValueError("No pending images.")
                if selected and set(selected) - set(model.names.values()):
                    raise ValueError("Use supported YOLO class names only.")
                bar = st.progress(0)
                pending = []
                for j, row in enumerate(batch):
                    pred = model.predict(
                        Image.open(BytesIO(row["b"])), conf=threshold, verbose=False
                    )[0]
                    ann = []
                    for i, b in enumerate(pred.boxes):
                        x, y, u, v = b.xyxyn[0].tolist()
                        a = dict(
                            label=pred.names[int(b.cls.item())],
                            box=True,
                            p=rect(x, y, u - x, v - y),
                        )
                        if selected and a["label"] not in selected:
                            continue
                        if not boxes and pred.masks is not None:
                            poly = dict(
                                a, box=False, p=pred.masks.xyn[i].clip(0, 1).tolist()
                            )
                            if valid(poly):
                                a = poly
                        if valid(a):
                            ann.append(a)
                    pending.append(ann)
                    bar.progress((j + 1) / len(batch))
                for row, ann in zip(batch, pending):
                    row.update(ann=ann, review=False)
                    for a in ann:
                        if a["label"] not in s.names:
                            s.names.append(a["label"])
                s.notice = f"Processed {len(batch)} images · {sum(map(len,pending))} predictions · {sum(not group for group in pending)} empty"
                refresh()
                st.rerun()
            except ImportError as e:
                st.error(f"Install ai.txt locally and restart. {e}")
            except Exception as e:
                st.error(str(e))
    token = s.rev + str(s.pos)
    result = editor(
        token=token,
        items=item["ann"],
        names=s.names,
        dim=item["size"],
        src="data:image/png;base64," + base64.b64encode(item["b"]).decode(),
        key=token,
        default=None,
    )
    if result and result["token"] == token and result["nonce"] != s.get("last"):
        ann = result["data"]
        if all(a["label"] in s.names and valid(a) for a in ann):
            s.last = result["nonce"]
            advance = result.get("advance", False)
            item.update(ann=ann, review=advance)
            if advance:
                s.nextpos = next(
                    (
                        (s.pos + k) % len(data)
                        for k in range(1, len(data))
                        if not data[(s.pos + k) % len(data)]["review"]
                    ),
                    s.pos,
                )
                s.notice = (
                    "Review complete"
                    if all(r["review"] for r in data)
                    else "Saved and reviewed"
                )
            refresh()
            st.rerun()
        else:
            st.error("Invalid shape. Undo or delete it and save again.")
    st.caption(
        f"{item['size'][0]} × {item['size'][1]}  •  {len(item['ann'])} saved objects  •  "
        + ("Reviewed" if item["review"] else "Pending review")
    )
    if st.button("Reopen" if item["review"] else "Mark reviewed"):
        item["review"] = not item["review"]
        s.archive = None
        st.rerun()
elif page == "Quality control":
    st.subheader("Review queue")
    rows = [
        {
            "Image": r["key"],
            "Boxes": sum(a["box"] for a in r["ann"]),
            "Polygons": sum(not a["box"] for a in r["ann"]),
            "Status": "Reviewed" if r["review"] else "Pending",
        }
        for r in data
    ]
    mode = st.selectbox("Show", ["All", "Pending", "Empty", "Boxes present"])
    filtered = [
        r
        for r in rows
        if mode == "All"
        or mode == r["Status"]
        or (mode == "Empty" and not r["Boxes"] + r["Polygons"])
        or (mode == "Boxes present" and r["Boxes"])
    ]
    st.dataframe(filtered, hide_index=True)
    st.subheader("Class distribution")
    dist = {n: counts[n] for n in s.names}
    st.bar_chart(
        {"Class": list(dist), "Instances": list(dist.values())},
        x="Class",
        y="Instances",
        color="#0b887a",
    )
    blank = [r["key"] for r in data if not r["ann"]]
    st.write("Empty images (check for true negatives)", len(blank))
    if blank:
        st.text(", ".join(blank))
    st.subheader("Import log")
    st.caption(
        "Historical findings. Invalid rows and unreadable images were skipped. Duplicate images were retained."
    )
    if s.issues:
        st.dataframe(
            [{"Source": k, "Finding": v} for k, v in s.issues], hide_index=True
        )
    else:
        st.success("No import issues detected.")
    st.download_button("Excel audit", report(data, s.issues), "audit.xlsx")
else:
    st.subheader("Build dataset")
    st.write(
        "YOLO detection · YOLO segmentation · COCO JSON · Pascal VOC · PNG masks and cutouts · Excel"
    )
    st.info(
        "Detection includes boxes around polygons. Segmentation includes only fully polygon-labeled images. Empty images become negatives in detection. Check each split before training."
    )
    only = st.checkbox("Reviewed images only", on_change=lambda: s.update(archive=None))
    chosen = [r for r in data if r["review"] or not only]
    polygons = sum(
        bool(r["ann"]) and all(not a["box"] for a in r["ann"]) for r in chosen
    )
    st.write(
        f"Detection images · {len(chosen)}   |   Segmentation images · {polygons}   |   Empty images · {sum(not r['ann'] for r in chosen)}"
    )
    if s.get("export_only") != only:
        s.archive = None
    s.export_only = only
    if st.button(
        f"Prepare ZIP · {len(chosen)} images", disabled=not chosen, type="primary"
    ):
        s.archive = export(chosen, s.names, s.issues)
    if s.archive:
        st.download_button("Download dataset", s.archive, "studio_export.zip")

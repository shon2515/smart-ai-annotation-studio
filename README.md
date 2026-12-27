# Smart AI Annotation Studio V2

**[Open the live demo on Streamlit ↗](https://smart-ai-annotation-studio-lwgeknu8djttzfnycqec3p.streamlit.app/)** · [View the sample Excel audit](examples/audit.xlsx) · [Run locally](#run-locally)

Prepare image datasets for object detection and instance segmentation. Draw bounding boxes, refine polygon outlines, find labeling errors, and export the reviewed images for training.

| Bounding boxes | Polygon editing |
| --- | --- |
| ![Boxes around a car and a bus](examples/Traffic.png) | ![Editable points along fruit outlines](examples/Fruit.png) |

*The examples use synthetic images with preset annotations.*

## Try the live demo

[Launch Annotation Studio](https://smart-ai-annotation-studio-lwgeknu8djttzfnycqec3p.streamlit.app/) and start with the built-in samples. No installation or personal images are needed.

1. Choose **Fruit** in the sidebar and click **Load 50 samples**.
2. Select a fruit below the image and click **Zoom to object**.
3. Click **Edit** and drag a point. Use **Add point** or **Delete point** to refine the outline.
4. Click **Save, review & next**. The review counter increases and the next pending image opens.
5. Open **Export**, select **Reviewed images only**, then click **Prepare ZIP** and **Download dataset**.

To test the audit, load **QC challenge** and open **Quality control**. Look for six import findings, including a duplicate image and a missing label file.

> Download your work before loading another dataset or refreshing the page. Use the local version for private images, YOLO11 predictions, and saved project history.

## Choose a workflow

| Task | Where to start |
| --- | --- |
| Create or correct labels | Use **Box** or **Polygon** in the browser editor. Zoom with the mouse wheel and hold Shift while dragging to pan. |
| Inspect a dataset | Open **Quality control** to filter pending reviews, empty images, and images with boxes. Download the Excel audit for a file-by-file report. |
| Generate initial labels | Install the optional YOLO11 dependencies locally. Filter predictions by class and process only unreviewed images. |
| Resume a review later | Launch the local SQLite version and save a project snapshot. |

## Run locally

With Python 3.12 installed, open PowerShell in the folder containing `app.py`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open the local URL shown in the terminal. On Windows, you can also run `start.bat` for the manual editor.

### Optional YOLO11 auto-labeling

Stop the server with **Ctrl+C**, install the AI dependencies, and restart the app.

```powershell
.\.venv\Scripts\python.exe -m pip install -r ai.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Upload a real photo and open **AI suggestions**. Start with **Current image**. Enable **Boxes only** for detection or leave it unchecked to request polygons. Confirm replacement and click **Run YOLO**.

**YOLO replaces the annotations in the selected scope.** Save your work first. Choose **Unreviewed only** to protect completed reviews.

The app downloads YOLO11n-seg weights on first use. The model recognizes pretrained COCO categories. You can add other classes for manual labeling, but adding a name does not train the model.

### Save a local project

After setup, launch `start-v2.bat` on Windows. Save your image edits, then click **Save project**. To continue later, select a version and click **Open version**.

Each snapshot stores the images, annotations, and review progress in `%USERPROFILE%\AnnotationStudio\studio.sqlite3`. Snapshots are manual. Keep `STUDIO_LOCAL` unset on shared servers.

## Import and export

Upload JPG, PNG, or WebP images individually or in a ZIP. For existing YOLO labels, pair each image with a matching TXT file, such as `car_01.jpg` and `car_01.txt`. Use unique filename stems. List classes in `classes.txt` starting at ID 0, or enter them in the sidebar.

| Export | Contents |
| --- | --- |
| YOLO detection and Pascal VOC | Bounding boxes for all objects, including boxes fitted around polygons |
| YOLO segmentation | Images with at least one annotation and polygons for every labeled object |
| COCO JSON | Boxes, available polygons, and original image identifiers |
| PNG masks and cutouts | Combined polygon regions for each image |
| Excel audit | Review status, class counts, and the original import findings |

Upload a complete Studio export ZIP to recover annotations. Review status resets on import. Use a local snapshot to preserve it.

<details>
<summary>Batch limits and training splits</summary>

- Each batch supports up to 500 images, 16 megapixels per image, 100 megapixels total, and 110 MB of unpacked input.
- The default split targets 80% training, 10% validation, and 10% test. Exact duplicates stay together. Fewer than three distinct images go into training only.
- Check class coverage after segmentation filtering. For video datasets, keep related frames from the same recording together when designing evaluation splits.

</details>

## Reproducible checks

| Synthetic dataset | Input | Observed result |
| --- | --- | --- |
| Traffic | 50 images, 100 boxes | 100 boxes after YOLO export and reimport |
| Fruit | 50 images, 100 polygons | 100 polygons after YOLO export and reimport |
| QC challenge | 50 inputs | 49 readable images, 94 accepted annotations, 6 import findings |

The [sample audit](examples/audit.xlsx) identifies duplicate pixels, an unreadable file, a missing label file, a repeated annotation, an unknown class ID, and invalid coordinates. These checks cover data handling. Measuring model accuracy requires independently verified labels.

Run the tests from the project folder.

```powershell
.\.venv\Scripts\python.exe -m unittest
```

**Built with** Python, Streamlit, JavaScript Canvas, Pillow, SQLite, OpenPyXL, and optional Ultralytics YOLO11.

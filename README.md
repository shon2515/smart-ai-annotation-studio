# Smart AI Annotation Studio V2

A Streamlit app for preparing image datasets for object detection and instance segmentation. Draw boxes and polygons, correct YOLO11 predictions, and check labels before exporting your dataset.

**Try it without an AI model or API key.** The app includes three practice datasets and a manual editor.

| Bounding box editor | Polygon editor |
| --- | --- |
| ![Two vehicles labeled with bounding boxes](examples/Traffic.png) | ![Fruit outlines with editable polygon vertices](examples/Fruit.png) |

*Both examples use synthetic images with preset labels.*

## What you can do

- **Label images** by drawing boxes or polygons and assigning classes.
- **Speed up review** with optional YOLO11 predictions. Run the model on one image, all images, or only those awaiting review.
- **Refine object boundaries** with zoom, pan, and tools to add, move, or delete polygon points.
- **Check dataset quality** by looking for duplicate images, missing labels, invalid coordinates, and unexpected class counts.
- **Resume local projects** from a saved SQLite snapshot, including review progress.
- **Export** YOLO, COCO, and Pascal VOC annotations, PNG masks, transparent cutouts, and an Excel audit.

## Quick start on Windows

Install Python 3.12 and open the folder containing `app.py`. Double-click `start.bat` to set up the manual editor, or run these commands in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open the local URL printed in the terminal.

## Try your first review

1. Choose **Fruit** in the sidebar and click **Load 50 samples**.
2. Select an object below the image and click **Zoom to object**.
3. Click **Edit** and drag a point to adjust the outline. Use **Add point** or **Delete point** to refine it.
4. Click **Save, review & next** to confirm the image and move to the next pending one.
5. Open **Quality control** to check empty images, class counts, and import findings.
6. Open **Export**, check the image counts, and click **Prepare ZIP** followed by **Download dataset**.

**Save before switching images.** Unsaved edits can be lost when you navigate away. For longer sessions, use local project snapshots.

## Import and AI setup

<details>
<summary><strong>Work with your own images</strong></summary>

Upload JPG, PNG, or WebP images individually or in a ZIP. You can start with unlabeled images or import existing YOLO labels.

- Match each image to its label by filename, such as `car_01.jpg` and `car_01.txt`. Keep filenames unique across folders.
- Add a `classes.txt` file with one class per line, starting at ID 0, or enter the names in the sidebar. The file takes priority.
- For boxes, use normalized center coordinates, width, and height. For polygons, use normalized coordinate pairs after the class ID.

The import log records issues found when you loaded the dataset. If you started with images alone, missing TXT files are expected. Check the current review queue to see what still needs work.

</details>

<details>
<summary><strong>Optional YOLO11 auto-labeling</strong></summary>

Stop the server with **Ctrl+C**, then run the following commands.

```powershell
.\.venv\Scripts\python.exe -m pip install -r ai.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open **AI suggestions**, choose **Current image**, and click **Run YOLO** after confirming replacement. Enable **Boxes only** for detection or leave it off to request polygons.

**Running YOLO replaces existing labels in the selected images.** Save a snapshot first. After reviewing a few images, choose **Unreviewed only** to preserve completed work.

The [YOLO11n-seg model](https://docs.ultralytics.com/models/yolo11/) downloads its weights on first use. It recognizes pretrained COCO categories. Adding a custom class to the editor lets you label it manually. Teaching the model to recognize it requires training.

</details>

## Save and resume

| Goal | How to do it |
| --- | --- |
| Keep edits in the current session | Click **Save changes** before leaving an image. |
| Resume with review progress | After initial setup, launch `start-v2.bat`. Click **Save project** and later choose **Open version**. |
| Recover annotations from an export | Upload the complete Studio ZIP. Boxes and polygons are restored, and review status resets. |

Each local snapshot stores a full copy in `%USERPROFILE%\AnnotationStudio\studio.sqlite3`. Snapshots are saved manually.

## Export guide

| Output | What it contains |
| --- | --- |
| YOLO detection and Pascal VOC | Boxes for all objects, including boxes fitted around polygons |
| YOLO segmentation | Images with at least one annotation and polygon labels for every object |
| COCO JSON | Object coordinates, available polygons, and source image IDs |
| PNG masks and cutouts | Combined polygon regions for each image |
| Excel audit | Image review status, class counts, and the original import log |

<details>
<summary>How the dataset is split</summary>

The app aims for an **80% training, 10% validation, and 10% test** split using seed 42. Exact image duplicates stay together. With fewer than three distinct images, all go into training.

Before training, check each split for class coverage and empty images. Segmentation filtering happens after splitting. For video frames, group related images by recording before evaluation to avoid overlap between training and test data.

</details>

## Test results

The included tests check import handling, export and reimport, local snapshots, and page navigation.

| Practice dataset | Input | Observed result |
| --- | --- | --- |
| Traffic | 50 images, 100 boxes | 100 boxes after YOLO export and reimport |
| Fruit | 50 images, 100 polygons | 100 polygons after YOLO export and reimport |
| QC challenge | 50 inputs | 49 readable images, 94 accepted annotations, 6 import findings |

[View the sample Excel audit](examples/audit.xlsx) to see the six findings. They cover a duplicate image, an unreadable file, a missing label file, a repeated annotation, an unknown class ID, and invalid coordinates.

These tests measure how the app handles data. Evaluating model accuracy requires independently verified labels.

```powershell
.\.venv\Scripts\python.exe -m unittest
```

<details>
<summary><strong>Limits and deployment</strong></summary>

- Each batch supports up to 500 images, 16 megapixels per image, 100 megapixels total, and 110 MB of unpacked input. Use smaller batches if memory is limited.
- Import checks cannot confirm that the assigned class is correct or that a polygon follows the object boundary. Review annotations visually.
- For a hosted manual demo, use `app.py`, `requirements.txt`, and the `editor/` folder. Keep `STUDIO_LOCAL` unset on shared servers and use private datasets locally.

</details>

**Built with** Python, Streamlit, JavaScript Canvas, Pillow, SQLite, OpenPyXL, and optional Ultralytics YOLO11.

# Smart AI Annotation Studio V2

Review and correct YOLO predictions, check dataset quality and package the results for training. The manual editor runs without model weights or API keys.

| Bounding boxes | Polygon review |
| --- | --- |
| ![Traffic practice boxes](examples/Traffic.png) | ![Fruit practice polygons](examples/Fruit.png) |

These examples show the editor rendering synthetic labels. For a real image, use the optional YOLO11 workflow below.

## Reproducible checks

| Synthetic fixture | Input | Observed result |
| --- | --- | --- |
| Traffic | 50 images, 100 boxes | 100 labels after YOLO detection export and reimport |
| Fruit | 50 images, 100 polygons | 100 labels after YOLO segmentation export and reimport |
| QC challenge | 50 inputs | 49 readable images, 94 accepted annotations, 6 import findings |

[Inspect the Excel audit](examples/audit.xlsx) to see the affected filenames and review status. The six findings cover duplicate pixels, an unreadable file, a missing label file, a repeated annotation, an unknown class ID and invalid coordinates. These checks measure data handling. Model accuracy requires separate ground truth.

## Windows quick start

Extract the project, open the folder containing app.py and run start.bat with Python 3.12 installed. Alternatively, use PowerShell from this directory.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
~~~

Run the checks with .\.venv\Scripts\python.exe -m unittest. The tests cover import issues, the two YOLO round trips, archive integrity, object counts and page switching.

## Walkthrough

1. Traffic generates 50 original geometric scenes with 100 boxes. Drag to add a box. Select the object below the image and click Edit to move its corners. Use Apply class to reassign a label.
2. Choose Fruit and Load 50 samples. Draw a polygon with at least three clicks, then finish it. Drag individual vertices in Edit mode. Original toggles the overlay. The area is geometric in source pixels squared.
3. Save changes to send the complete image annotation list to the Python session. Mark reviewed after checking. Changing images discards unsent work. Refreshing the browser or loading a new set can clear the session.
4. Load QC challenge. Expect 49 readable images, two empty images and six import findings across 50 inputs. One image is deliberately unreadable. Compare the Excel log with the original ZIP. Findings describe the initial import and remain after edits.
5. Prepare and download a ZIP before closing. Keep the original dataset. To resume from an export, upload the entire ZIP. This reimports the corresponding geometry only. Source IDs are recorded in COCO JSON. Review status does not round-trip.

## Input and output conventions

- Use distinct filename stems and matching .txt files. One classes.txt in ID order or enter names in the sidebar. IDs start at zero. Do not include unrelated TXT manifests. ZIP paths are flattened by stem. Use one dataset at a time.
- JPG, PNG or WebP. Label rows use normalized center x, center y, width, height or alternating polygon vertices after the class ID. Use upright images. No CSV, RLE or JSON import.
- Up to 500 images, 16 MP per image, 100 MP total and 110 MB of unpacked input. Use small batches, especially on hosted systems. All processing and archive creation use memory.
- The import log flags exact decoded pixel duplicates, unreadable images, missing or orphan label files, invalid rows and repeated annotations. It cannot verify semantic correctness or polygon self-intersection. Duplicates stay in the same partition. Review all negatives.
- The split is approximately 80/10/10 by distinct image, seed 42. Fewer than three unique images go to train only. Segmentation filters after splitting, so check for missing splits and class coverage. Split related video frames manually by sequence for evaluation.
- Detection and Pascal VOC include enclosing boxes for polygons. COCO JSON and VOC reference the PNG files under detect/images by split. Only fully polygon-annotated images enter YOLO segment. Masks and transparent cutouts combine polygons only. Mixed images have partial masks. Excel includes the source import log.

## Optional AI

Stop the server with Ctrl+C, install with .\.venv\Scripts\python.exe -m pip install -r ai.txt and relaunch. YOLO11n-seg downloads weights on first use. Use real photos with COCO categories. This model supplies boxes and polygons. It does not learn new classes from the dropdown. Inference may use CPU. Review predictions before export. Run on one image first because predictions replace the selected annotations. No training is required.

For a small hosted demo, use app.py as the entry point and requirements.txt for the manual editor and audit features. Include the editor folder. AI dependencies are separate. Keep private datasets local. Before publishing review the terms of each dataset and the optional [Ultralytics model](https://docs.ultralytics.com/models/yolo11/).

## Suggested practice

- [COCO8-Seg](https://docs.ultralytics.com/datasets/segment/coco8-seg/) for real photos. Start with images only. For label import supply all COCO class names in official order.
- [Car Object Detection](https://www.kaggle.com/datasets/sshikamaru/car-object-detection) for manual and automatic car boxes. Start with JPGs.
- [Ripe and Unripe Tomatoes](https://www.kaggle.com/datasets/sumn2u/riped-and-unriped-tomato-dataset/versions/2) for manual polygon correction. Use the segmentation subset and its own class order.

## V2 review workflow

Launch start-v2.bat in the existing Windows installation for local SQLite snapshots. For a fresh installation first set up Python 3.12 and the dependencies above. Save the image, then use Save project to persist the session including review status. Reopen a version from the sidebar. Each version stores a complete copy under the local user profile in AnnotationStudio/studio.sqlite3. Keep STUDIO_LOCAL unset on shared servers.

Use Zoom to object, wheel zoom, Shift-drag and Add point to refine outlines. Save, review & next moves to the next pending image. Limit model inference to unreviewed images and optionally select matching COCO names. Check for empty images or remaining boxes before segmentation export.

V2 accepts the complete original Studio export ZIP including its COCO files and detection images. Geometry is recovered and review status resets. Use local versions for an exact review checkpoint. To run all tests use python -m unittest.

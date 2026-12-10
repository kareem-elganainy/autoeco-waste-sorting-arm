# Dataset: waste-sorting (YOLO format)

Object-detection dataset for the AutoEco waste-sorting robotic arm. The camera
detects three classes of waste: **metal**, **paper**, **plastic**.

## Source

- Roboflow project: `waste annotation` / `waste-sorting`, dataset **version 8** (2026-12-07)
- Export format: YOLOv8 (Ultralytics)
- Full set: **5,814 images**, split train 5,268 / valid 341 / test 205
- This is the version the shipped `best.pt` model was trained on

## Classes

| id | name |
|----|------|
| 0  | metal |
| 1  | paper |
| 2  | plastic |

This order is fixed. A model trained with this `data.yaml` will have exactly
these three classes in this order.

## What is in this folder

| path | contents |
|------|----------|
| `data.yaml` | training config (paths, class count, class names) |
| `train/images`, `train/labels` | 15 sample images + labels |
| `valid/images`, `valid/labels` | 15 sample images + labels |
| `test/images`, `test/labels` | 15 sample images + labels |

**These 45 images are samples only.** They show the exact layout and keep the
folder usable in a quick smoke test. The full 5,814-image set is 1.3 GB, which is
too large for a GitHub repo (GitHub blocks any single file over 100 MB and
recommends keeping a repository under 1 GB), so it is hosted separately. Get the
full zip from Roboflow (project `waste-sorting`, version 8, Download Dataset,
YOLOv8 format) or ask the team for the shared Drive copy.

To use the full set: download and unzip it, then copy its `train`, `valid` and
`test` folders over the ones here. The layout is identical and `data.yaml` keeps
working without changes.

## Layout and label format

```
dataset/
├── data.yaml
├── train/images/*.jpg   train/labels/*.txt
├── valid/images/*.jpg   valid/labels/*.txt
└── test/images/*.jpg    test/labels/*.txt
```

One `.txt` per image, same base name. Each line is one object:
`class_id center_x center_y width height`, all coordinates normalized to 0-1.
An image with no objects has an empty `.txt`.

## Training

```bash
pip install ultralytics
yolo detect train data=dataset/data.yaml model=yolov8n.pt epochs=100 imgsz=640
```

Paths in `data.yaml` are relative to the folder that contains it, so the command
above works from the repo root. If Ultralytics cannot find the images, add an
absolute `path:` line at the top of `data.yaml`, for example
`path: /home/you/autoeco-waste-sorting-arm/dataset`.

## Data sources and licence

The images are mixed from several sources:

- TrashNet (MIT licence)
- RealWaste (CC BY 4.0): attribution required if published, Single, Iranmanesh & Raad, 2023
- SWiM3 (research and education use only, not for commercial use)
- Photos taken by the team

Because of the SWiM3 images, this dataset is for academic and research use only.
Do not use it commercially without re-checking each source's licence.

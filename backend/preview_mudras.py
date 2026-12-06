
from pathlib import Path
from PIL import Image, ImageDraw
import math

DATASET = Path(
    r"C:\Users\LENONO\OneDrive\Desktop\seeingpics\Bharatanatyam-Mudra-Dataset"
)

SELECTIONS = {
    "Alapadmam(1)": [
        "Alapadmam_0.jpg",
        "Alapadmam_1.jpg",
        "Alapadmam_10.jpg",
    ],
    "Aralam(1)": [
        "Aralam_0.jpg",
        "Aralam_1.jpg",
        "Aralam_10.jpg",
    ],
    "Katakamukha_1": [
        "Katakamukha 1_0.jpg",
        "Katakamukha 1_1.jpg",
        "Katakamukha 1_10.jpg",
    ],
    "Katakamukha_2": [
        "Katakamukha 2_0.jpg",
        "Katakamukha 2_1.jpg",
        "Katakamukha 2_10.jpg",
    ],
    "kapitha_2": [
        "Katakamukha 3_0.jpg",
        "Katakamukha 3_1.jpg",
        "Katakamukha 3_10.jpg",
    ],
    "Mrigasirsha(1)": [
        "Mrigasirsha_0.jpg",
        "Mrigasirsha_1.jpg",
        "Mrigasirsha_10.jpg",
    ],
}

CELL_W = 240
CELL_H = 270
IMAGE_H = 225
COLUMNS = 3

images = []

for folder, filenames in SELECTIONS.items():
    for filename in filenames:
        path = DATASET / folder / filename

        if not path.exists():
            print("Missing:", path)
            continue

        with Image.open(path) as source:
            image = source.convert("RGB")
            image.thumbnail((CELL_W - 20, IMAGE_H - 10))

        images.append((folder, filename, image.copy()))

rows = math.ceil(len(images) / COLUMNS)

sheet = Image.new(
    "RGB",
    (COLUMNS * CELL_W, rows * CELL_H),
    "white"
)

draw = ImageDraw.Draw(sheet)

for index, (folder, filename, image) in enumerate(images):
    x = (index % COLUMNS) * CELL_W
    y = (index // COLUMNS) * CELL_H

    image_x = x + (CELL_W - image.width) // 2
    image_y = y + 5

    sheet.paste(image, (image_x, image_y))

    draw.text(
        (x + 8, y + IMAGE_H + 8),
        f"{folder}: {filename}",
        fill="black"
    )

OUTPUT = Path("mudra_contact_sheet.jpg")
sheet.save(OUTPUT, quality=90)

print(f"Created: {OUTPUT.resolve()}")
print(f"Images included: {len(images)}")

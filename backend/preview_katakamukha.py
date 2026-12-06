
from pathlib import Path
from PIL import Image, ImageDraw
import math

DATASET = Path(
    r"C:\Users\LENONO\OneDrive\Desktop\seeingpics\Bharatanatyam-Mudra-Dataset"
)

OUTPUT = Path("katakamukha_contact_sheet.jpg")

FOLDERS = [
    "Katakamukha_1",
    "Katakamukha_2",
    "kapitha_2",
]

SAMPLES_PER_FOLDER = 12
COLUMNS = 4
TILE_WIDTH = 280
TILE_HEIGHT = 230

tiles = []

for folder_name in FOLDERS:
    folder = DATASET / folder_name

    if not folder.exists():
        print(f"Folder not found: {folder}")
        continue

    images = sorted(
        list(folder.glob("*.jpg")) +
        list(folder.glob("*.jpeg")) +
        list(folder.glob("*.png"))
    )

    if not images:
        print(f"No images found in: {folder_name}")
        continue

    count = min(SAMPLES_PER_FOLDER, len(images))

    indices = [
        round(i * (len(images) - 1) / max(count - 1, 1))
        for i in range(count)
    ]

    for index in indices:
        image_path = images[index]

        try:
            image = Image.open(image_path).convert("RGB")
            image.thumbnail((260, 175))

            tile = Image.new(
                "RGB",
                (TILE_WIDTH, TILE_HEIGHT),
                "white"
            )

            x = (TILE_WIDTH - image.width) // 2
            tile.paste(image, (x, 5))

            draw = ImageDraw.Draw(tile)
            draw.text(
                (8, 185),
                folder_name,
                fill="black"
            )
            draw.text(
                (8, 203),
                image_path.name,
                fill="black"
            )

            tiles.append(tile)

        except Exception as error:
            print(f"Could not read {image_path}: {error}")

rows = math.ceil(len(tiles) / COLUMNS)

sheet = Image.new(
    "RGB",
    (COLUMNS * TILE_WIDTH, rows * TILE_HEIGHT),
    "#dddddd"
)

for i, tile in enumerate(tiles):
    x = (i % COLUMNS) * TILE_WIDTH
    y = (i // COLUMNS) * TILE_HEIGHT
    sheet.paste(tile, (x, y))

sheet.save(OUTPUT, quality=95)

print(f"Created: {OUTPUT.resolve()}")
print(f"Images included: {len(tiles)}")
"""
Sample Data Preparation Utility
===============================
Prepares test images in `sample_images/` representing:
1. Indian Peafowl (Native Resident)
2. Bar-headed Goose (Central Asian Flyway Winter Migrant)
3. House Sparrow (Native Resident)
4. White-throated Kingfisher (Native Resident)
5. Common Myna (Native Resident)
6. Abstract Noise / Pattern (for Out-of-Distribution / Uncertainty testing)

Copies authentic photographs from `assets/` when present, or generates
graceful fallback test image cards.
"""

import os
import shutil
from PIL import Image, ImageDraw


def create_sample_bird_card(filename: str, title: str, subtitle: str, bg_color: tuple, accent_color: tuple):
    img = Image.new("RGB", (400, 400), color=bg_color)
    draw = ImageDraw.Draw(img)
    
    # Outer frame
    draw.rectangle([15, 15, 385, 385], outline=accent_color, width=4)
    
    # Inner circular decorative badge
    draw.ellipse([100, 80, 300, 280], fill=accent_color, outline=(255, 255, 255), width=3)
    
    # Text labels
    draw.text((200, 180), title, fill=(255, 255, 255), anchor="mm")
    draw.text((200, 320), subtitle, fill=accent_color, anchor="mm")
    draw.text((200, 350), "[Test Sample Image]", fill=(120, 120, 120), anchor="mm")
    
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    img.save(filename)
    print(f"Generated test card: {filename}")


def main():
    base_dir = os.path.dirname(__file__)
    target_dir = os.path.join(base_dir, "sample_images")
    assets_dir = os.path.join(base_dir, "assets")
    os.makedirs(target_dir, exist_ok=True)
    
    # Mapping of assets to sample targets
    asset_copies = [
        ("sample_peafowl.jpg", "sample_indian_peafowl.jpg"),
        ("sample_goose.jpg", "sample_bar_headed_goose.jpg"),
        ("sample_sparrow.jpg", "sample_house_sparrow.jpg"),
        ("sample_kingfisher.jpg", "sample_kingfisher.jpg"),
        ("sample_myna.jpg", "sample_common_myna.jpg"),
    ]
    
    for asset_name, target_name in asset_copies:
        src = os.path.join(assets_dir, asset_name)
        dst = os.path.join(target_dir, target_name)
        if os.path.exists(src):
            shutil.copyfile(src, dst)
            print(f"Copied authentic photo {src} -> {dst}")
        elif not os.path.exists(dst):
            create_sample_bird_card(
                dst,
                target_name.replace("sample_", "").replace(".jpg", "").upper(),
                "Field Test Bird",
                bg_color=(235, 245, 240),
                accent_color=(45, 106, 79)
            )
            
    # Always ensure the abstract noise image exists for OOD testing
    noise_path = os.path.join(target_dir, "sample_unknown_noise.jpg")
    if not os.path.exists(noise_path):
        create_sample_bird_card(
            noise_path,
            "UNKNOWN",
            "Abstract Noise (OOD Test)",
            bg_color=(220, 220, 220),
            accent_color=(100, 100, 100)
        )
    
    print("\nSample test images ready in sample_images/")


if __name__ == "__main__":
    main()

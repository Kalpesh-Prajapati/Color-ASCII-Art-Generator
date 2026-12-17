import io
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

st.set_page_config(
    page_title="Color ASCII Art Generator",
    page_icon="🎨",
    layout="wide",
)

CHARS = " .:-=+*#%@"

def load_font(size: int):
    """Load a monospaced font, with a safe fallback."""
    candidates = [
        "DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for font_path in candidates:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue
    return ImageFont.load_default()

def make_ascii_art(
    source: Image.Image,
    width: int = 135,
    brightness: float = 1.0,
    font_size: int = 14,
    color_mode: bool = True,
    background: str = "#000000",
    character_set: str = CHARS,
) -> Image.Image:
    """Convert an image into a character-based image."""
    if not character_set:
        raise ValueError("Please provide at least one character.")

    # Respect phone-camera orientation and safely handle transparency.
    image = ImageOps.exif_transpose(source).convert("RGBA")
    bg_rgb = tuple(int(background.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    background_layer = Image.new("RGBA", image.size, bg_rgb + (255,))
    image = Image.alpha_composite(background_layer, image).convert("RGB")

    # Character cells are taller than they are wide.
    cell_width = max(5, int(font_size * 0.60))
    cell_height = max(8, int(font_size * 1.05))
    height = max(1, int(image.height / image.width * width * cell_width / cell_height))

    small = image.resize((width, height), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(small)
    gray = ImageEnhance.Brightness(gray).enhance(brightness)

    font = load_font(font_size)
    output = Image.new(
        "RGB",
        (width * cell_width, height * cell_height),
        bg_rgb,
    )
    draw = ImageDraw.Draw(output)

    char_count = len(character_set)
    for y in range(height):
        for x in range(width):
            level = gray.getpixel((x, y))
            char_index = min(char_count - 1, level * char_count // 256)
            character = character_set[char_index]
            fill = small.getpixel((x, y)) if color_mode else (255, 255, 255)

            if character != " ":
                draw.text(
                    (x * cell_width, y * cell_height),
                    character,
                    fill=fill,
                    font=font,
                )

    return output

st.title("🎨 Color ASCII Art Generator")
st.caption("Turn any photo into colourful text-based artwork.")

with st.sidebar:
    st.header("⚙️ Customize your art")
    output_width = st.slider("Detail / character width", 50, 220, 135, 5)
    font_size = st.slider("Character size", 8, 22, 14, 1)
    brightness = st.slider("Brightness", 0.5, 2.0, 1.0, 0.1)
    color_mode = st.toggle("Preserve original colours", value=True)
    background = st.color_picker("Background colour", "#000000")
    character_set = st.text_input("Character set (dark → light)", CHARS)
    st.caption("Tip: Keep the default character set for a balanced result.")

uploaded_file = st.file_uploader(
    "Choose an image",
    type=["png", "jpg", "jpeg", "webp", "bmp"],
    help="Upload a photo from your device.",
)

if uploaded_file is None:
    st.info("👆 Upload a photo to generate your ASCII artwork.")
    st.markdown(
        """
        **How it works**
        1. Upload a photo.
        2. Adjust detail, brightness, character size and colours.
        3. Preview the generated artwork.
        4. Download it as PNG or JPEG.
        """
    )
else:
    try:
        original = Image.open(uploaded_file)
        original = ImageOps.exif_transpose(original).convert("RGB")

        if not character_set:
            st.error("Enter at least one character in the character set.")
            st.stop()

        with st.spinner("Creating your ASCII artwork..."):
            result = make_ascii_art(
                source=original,
                width=output_width,
                brightness=brightness,
                font_size=font_size,
                color_mode=color_mode,
                background=background,
                character_set=character_set,
            )

        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("Original image")
            st.image(original, use_container_width=True)
        with right:
            st.subheader("ASCII output")
            st.image(result, use_container_width=True)

        st.divider()
        st.subheader("⬇️ Download your artwork")
        format_choice = st.radio(
            "File format",
            ["PNG", "JPEG"],
            horizontal=True,
        )

        buffer = io.BytesIO()
        if format_choice == "PNG":
            result.save(buffer, format="PNG", optimize=True)
            mime_type = "image/png"
            file_name = "color_ascii_art.png"
        else:
            result.save(buffer, format="JPEG", quality=95, optimize=True)
            mime_type = "image/jpeg"
            file_name = "color_ascii_art.jpg"

        st.download_button(
            label=f"Download {format_choice}",
            data=buffer.getvalue(),
            file_name=file_name,
            mime=mime_type,
            type="primary",
            use_container_width=True,
        )
        st.caption(
            f"Output dimensions: {result.width} × {result.height} pixels"
        )

    except Exception as error:
        st.error(f"Could not process this image: {error}")
        st.caption("Try another PNG, JPG, JPEG, WEBP or BMP image.")

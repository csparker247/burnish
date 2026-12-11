from PIL import Image, ImageDraw

from assettools.compare import hamming, perceptual_hash


def _icon(shape, color=(200, 40, 40, 255), size=32):
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    if shape == "disc":
        draw.ellipse((3, 3, size - 4, size - 4), fill=color)
    else:
        draw.polygon([(0, size - 1), (size // 2, 0), (size - 1, size - 1)], fill=color)
    return image


def test_same_image_at_other_size_hashes_close():
    large = _icon("disc")
    small = large.resize((16, 16), Image.Resampling.LANCZOS)
    assert hamming(perceptual_hash(large), perceptual_hash(small)) <= 6


def test_different_shapes_hash_far_apart():
    assert hamming(perceptual_hash(_icon("disc")), perceptual_hash(_icon("triangle"))) >= 16

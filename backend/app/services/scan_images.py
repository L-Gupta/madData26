"""Decode uploaded pose images for the scan endpoints."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.services.cv_service import ValidationError

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 24_000_000


def decode_image(upload):
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError("image_too_large", "Each photo must be at most 12 MiB.")
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValidationError("image_too_large", "Each photo must be at most 24 megapixels.")
            rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as error:
        raise ValidationError("invalid_image", "Upload a valid JPG, PNG or WebP photo.") from error
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def read_pose_pair(front_image, back_image, front_pose_type, back_pose_type):
    if front_pose_type.lower() != "front" or back_pose_type.lower() != "back":
        raise ValidationError("wrong_pose", "Label the front and back photos in that order.")
    return decode_image(front_image), decode_image(back_image)

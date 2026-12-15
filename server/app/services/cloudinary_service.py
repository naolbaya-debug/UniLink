"""Cloudinary SDK configuration shared by the application and utilities."""

import time

import cloudinary
import cloudinary.utils


def configure_cloudinary(config):
    """Configure the Cloudinary SDK from a Flask config mapping or Config class."""
    def setting(name):
        if hasattr(config, "get"):
            return config.get(name)
        return getattr(config, name)

    cloudinary.config(
        cloud_name=setting("CLOUDINARY_CLOUD_NAME"),
        api_key=setting("CLOUDINARY_API_KEY"),
        api_secret=setting("CLOUDINARY_API_SECRET"),
        secure=True,
    )


def make_upload_signature(user_id, purpose="account"):
    """Build a caller-scoped authenticated upload payload and its signature."""
    params = {
        "folder": f"unilink/users/{user_id}/{purpose}",
        "type": "authenticated",
        "timestamp": int(time.time()),
        "allowed_formats": "jpg,jpeg,png,webp",
    }
    signature = cloudinary.utils.api_sign_request(
        params, cloudinary.config().api_secret
    )
    return {**params, "signature": signature}


def build_image_upload_url(cloud_name):
    """Build the Cloudinary image-upload API endpoint for the configured cloud."""
    return f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload"


def build_signed_photo_url(public_id):
    """Build a signed URL for an authenticated photo.

    Unsigned Cloudinary URLs must never be built anywhere in this project.
    """
    url, _ = cloudinary.utils.cloudinary_url(
        public_id,
        type="authenticated",
        sign_url=True,
        secure=True,
        transformation={
            "width": 800,
            "crop": "limit",
            "quality": "auto",
            "fetch_format": "auto",
        },
    )
    return url

"""Photo upload signature and confirmation routes."""

import logging
import re
from typing import Annotated

import cloudinary.api
import cloudinary.uploader
from cloudinary.exceptions import NotFound
from flask import Blueprint, current_app, g, jsonify, request
from pydantic import StringConstraints, ValidationError, create_model

from app.auth.decorators import require_auth
from app.db.users import set_own_photo
from app.services.cloudinary_service import build_image_upload_url, make_upload_signature

photo = Blueprint("photo", __name__)
logger = logging.getLogger(__name__)


@photo.post("/photo/upload-signature")
@require_auth
def upload_signature():
    """Return signed direct-upload parameters scoped to the current user."""
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return jsonify({"error": "invalid_photo_purpose"}), 400
    purpose = body.get("purpose", "account")
    if purpose not in ("profile", "account"):
        return jsonify({"error": "invalid_photo_purpose"}), 400
    signed = make_upload_signature(g.user_id, purpose)
    cloud_name = current_app.config["CLOUDINARY_CLOUD_NAME"]
    return jsonify(
        {
            **signed,
            "api_key": current_app.config["CLOUDINARY_API_KEY"],
            "cloud_name": cloud_name,
            "upload_url": build_image_upload_url(cloud_name),
        }
    ), 200


@photo.post("/photo/confirm")
@require_auth
def confirm_upload():
    """Confirm an authenticated Cloudinary asset in the caller's own folder.

    The user-scoped full-match pattern is the key security check: Cloudinary
    public IDs are client supplied, so accepting an arbitrary existing ID
    would let a caller attach another user's private asset to their profile.
    """
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "invalid_public_id"}), 400

    # Bind the ID namespace to the authenticated identity, never request data.
    purpose = body.get("purpose", "account")
    if purpose not in ("profile", "account"):
        return jsonify({"error": "invalid_photo_purpose"}), 400
    pattern = rf"^unilink/users/{re.escape(str(g.user_id))}/{purpose}/[A-Za-z0-9_-]+$"
    ConfirmBody = create_model(
        "ConfirmPhotoBody",
        public_id=(Annotated[str, StringConstraints(max_length=200, pattern=pattern)], ...),
    )
    try:
        data = ConfirmBody(**body)
    except ValidationError:
        return jsonify({"error": "invalid_public_id"}), 400

    public_id = data.public_id
    try:
        cloudinary.api.resource(public_id, type="authenticated")
    except NotFound:
        return jsonify({"error": "photo_not_found"}), 400

    old_public_id = set_own_photo(g.user_id, public_id, purpose)
    if old_public_id and old_public_id != public_id:
        try:
            cloudinary.uploader.destroy(
                old_public_id, type="authenticated", invalidate=True
            )
        except Exception:
            # Do not include a private asset ID in logs or the response.
            logger.warning("Could not delete the previous authenticated photo")

    return jsonify({"photo_set": True}), 200

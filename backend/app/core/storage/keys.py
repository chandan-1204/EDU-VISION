"""
app/core/storage/keys.py
------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Deterministic, multi-tenant, path-traversal-resistant storage key generation.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Optional
from uuid import UUID


_DISALLOWED_CHARS_PATTERN = re.compile(r"[^\w\s\.-]")


def sanitize_key_segment(segment: str, max_length: int = 128) -> str:
    """
    Sanitize an individual key segment (filename, identifier) against
    path traversal, null byte injection, and directory escape sequences.
    """
    if not segment or not isinstance(segment, str):
        return "unnamed"

    # Reject null bytes and directory traversal explicitly
    if any(seq in segment for seq in ("\0", "%00", "..", "\\", "/")):
        # Strip path separators and traversal tokens
        segment = segment.replace("\0", "").replace("..", "").replace("/", "_").replace("\\", "_")

    # Replace forbidden punctuation
    cleaned = _DISALLOWED_CHARS_PATTERN.sub("_", segment).strip()
    # Normalize consecutive underscores and spaces
    cleaned = re.sub(r"[\s_]+", "_", cleaned)
    if not cleaned or cleaned == ".":
        cleaned = "object"

    return cleaned[:max_length]


def is_safe_storage_key(key: str) -> bool:
    """
    Verify that an object key is well-formed, relative, and contains no
    directory traversal sequences or backslashes.
    """
    if not key or not isinstance(key, str):
        return False

    if any(seq in key for seq in ("\0", "%00", "..", "\\")):
        return False

    if key.startswith("/"):
        return False

    parts = key.split("/")
    for p in parts:
        if not p or p in {".", ".."}:
            return False

    return True


def build_document_storage_key(
    college_id: Optional[UUID | str],
    document_id: UUID | str,
    filename: Optional[str] = None,
) -> str:
    """
    Construct safe, deterministic document storage key:
    institutions/{college_id}/documents/{document_id}/original.pdf
    """
    inst_segment = str(college_id).strip() if college_id else "global"
    inst_segment = sanitize_key_segment(inst_segment, max_length=64)
    doc_segment = sanitize_key_segment(str(document_id).strip(), max_length=64)

    target_name = "original.pdf"
    if filename:
        clean_ext = filename.lower().endswith(".pdf")
        clean_name = sanitize_key_segment(filename, max_length=128)
        if clean_name.lower().endswith(".pdf"):
            target_name = clean_name
        else:
            target_name = f"{clean_name}.pdf"

    key = f"institutions/{inst_segment}/documents/{doc_segment}/{target_name}"
    return key


def build_figure_storage_key(
    college_id: Optional[UUID | str],
    document_id: UUID | str,
    figure_filename: Optional[str] = None,
    figure_name: Optional[str] = None,
) -> str:
    """
    Construct safe figure storage key:
    institutions/{college_id}/documents/{document_id}/figures/{figure_filename}
    """
    inst_segment = str(college_id).strip() if college_id else "global"
    inst_segment = sanitize_key_segment(inst_segment, max_length=64)
    doc_segment = sanitize_key_segment(str(document_id).strip(), max_length=64)
    raw_fig = figure_filename or figure_name or "figure.png"
    fig_segment = sanitize_key_segment(raw_fig, max_length=128)
    if not fig_segment.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        fig_segment = f"{fig_segment}.png"

    return f"institutions/{inst_segment}/documents/{doc_segment}/figures/{fig_segment}"


def build_artifact_storage_key(
    college_id: Optional[UUID | str],
    document_id: UUID | str,
    artifact_name: str,
) -> str:
    """
    Construct safe derived artifact storage key:
    institutions/{college_id}/documents/{document_id}/artifacts/{artifact_name}
    """
    inst_segment = str(college_id).strip() if college_id else "global"
    inst_segment = sanitize_key_segment(inst_segment, max_length=64)
    doc_segment = sanitize_key_segment(str(document_id).strip(), max_length=64)
    art_segment = sanitize_key_segment(artifact_name, max_length=128)

    return f"institutions/{inst_segment}/documents/{doc_segment}/artifacts/{art_segment}"

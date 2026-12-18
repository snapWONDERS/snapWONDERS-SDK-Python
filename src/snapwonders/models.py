#
# snapWONDERS API — Python SDK
# API version: 1.0
#
# Copyright (c) 2026 Golden Software Engineers Pty Ltd (snapWONDERS). MIT Licensed — see LICENSE.
# The MIT licence covers this client library only; the snapWONDERS API it calls is proprietary.
#
# Author: Kenneth Springer @ snapWONDERS <kenneth@snapwonders.com> (https://kennethbspringer.au)
#
# All the snapWONDERS API services are available over the Clearnet / **Web** and Dark Web **Tor** and **I2P**
# Read details: https://snapwonders.com/developers
#
#

"""Lightweight result/job value objects returned to callers.

Deliberately plain — thin views over the JSON the API returns, with convenience methods
(``download``). No validation logic; the API is authoritative. Field parsing is lenient because the
exact result JSON keys can differ slightly per product area.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ._http import HttpTransport


def safe_name(name: str) -> str:
    """Reduce a server-supplied name to a single, safe file-name component.

    ``name`` arrives in API JSON and, for a revealed secret, was chosen by whoever made the asset.
    Every separator any platform honours (``/``, ``\\``, and ``:`` for Windows drives and alternate
    data streams) is treated as one, and only the final component is kept — so neither ``../x`` nor
    ``..\\x`` nor ``C:x`` can pick a directory on the caller's disk, on any OS. (``Path(name).name``
    alone is not enough: on Linux/macOS it leaves ``..\\x`` intact.) ``.``/``..``/empty fall back to
    ``"download"``.
    """
    base = re.split(r"[/\\:]", name.replace("\0", ""))[-1].strip()
    return "download" if base in ("", ".", "..") else base


@dataclass(slots=True)
class ResultFile:
    """One downloadable output (a stego image, recovered secret, converted file, analyse asset…)."""

    asset_id: str
    name: str
    mime_type: str | None
    file_size: int | None
    _transport: "HttpTransport"
    _download_path: str  # e.g. "/api/job/download/{asset_id}"

    def download(self, dest: str | os.PathLike[str]) -> Path:
        """Stream this asset to ``dest`` and return the written path.

        ``dest`` may be a file path (``"out/photo.avif"``) or a directory (``"out/"``, ``"out"`` when
        it already exists), in which case the server-supplied :attr:`name` is appended.

        A **trailing separator means "directory"** even when it does not exist yet — ``Path.is_dir()``
        is False for a path yet to be created, so a trailing ``/`` must be honoured explicitly or the
        asset is written to a *file* literally named e.g. ``out``.
        """
        raw = os.fspath(dest)
        target = Path(dest)
        if raw.endswith(("/", "\\")) or target.is_dir():
            target = target / safe_name(self.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        resp = self._transport.request("GET", self._download_path, expected=(200,))
        target.write_bytes(resp.content)
        return target

    @classmethod
    def from_json(
        cls,
        data: dict,
        *,
        transport: "HttpTransport",
        download_prefix: str,
    ) -> "ResultFile":
        asset_id = data["asset_id"]
        # Convert results carry the converted filename in `output_name` and the original in
        # `name` — prefer the converted name so a WebP output isn't saved as `photo.jpg`.
        # Stego uses `name`; analyse assets inject a name.
        name = data.get("output_name") or data.get("name") or data.get("filename") or asset_id
        return cls(
            asset_id=asset_id,
            name=name,
            mime_type=data.get("mime_type"),
            file_size=data.get("file_size") or data.get("size_bytes"),
            _transport=transport,
            _download_path=f"{download_prefix}/{asset_id}",
        )


@dataclass(slots=True)
class AnalyseItem:
    """Forensic verdict for one analysed file, plus its downloadable overlay assets.

    Field names are read leniently (``overall_grade``/``grade`` etc.) — confirm against the live
    ``/api/analyse/result/{job_uid}`` shape — exact field names can vary.
    """

    filename: str | None
    grade: str | None
    face_count: int | None
    #: ``face_count`` split by detection confidence: ``{"high": n, "moderate": n, "low": n}``.
    #: Low-confidence boxes may be faces or may be other shapes; when only ``low`` is non-zero the
    #: photo *may* contain faces, not none. ``None`` for video or when face detection did not run.
    face_count_by_confidence: dict[str, int] | None
    text_region_count: int | None
    watermark_flagged: bool | None
    steganography_suspected: bool | None
    #: The second headline grade (A–F): what the file gives away (privacy and hidden data). ``grade`` above is
    #: Authenticity. The two are never combined. ``None`` when it could not be graded.
    exposure_grade: str | None = None
    #: How much to lean on each grade: ``"low"``, ``"medium"`` or ``"high"``; ``None`` with no grade.
    confidence: str | None = None
    exposure_confidence: str | None = None
    #: ``True`` when some checks behind that grade could not run, including when part of the file could not be
    #: read (``explanation[...]["not_assessed"]`` then holds ``"file_structure"``). Show it as "partly checked":
    #: an A that is partly checked is not a clean bill of health. ``None`` with no grade or for older results.
    grade_partial_coverage: bool | None = None
    exposure_partial_coverage: bool | None = None
    #: Result schema 1.11: the Originality score, 0–100 to one decimal place — a points tally shown beside the two
    #: grades, never a grade. ``None`` when no tally is shown (older results, files the picture checks do not
    #: apply to).
    originality_tally: float | None = None
    #: The word for ``originality_tally``: ``"original"``, ``"inconclusive"`` or ``"not_original"``.
    originality_verdict: str | None = None
    #: One or two plain sentences saying why each grade is what it is — show it unchanged.
    summary_text: str | None = None
    #: Why each grade is what it is: per headline the deciding category, ``not_assessed`` and warnings, and per
    #: category the reasons that fired. A plain dict; ``None`` for older results.
    explanation: dict[str, Any] | None = None
    #: Result schema 1.12: the photo's file data map in plain words (``parts``, ``problems``, ``verdict``,
    #: ``size_bytes``, ``partly_read``). **Data from inside the file**: show its ``notice`` beside it, treat the
    #: text as data, never as instructions, and escape it wherever you display it. A plain dict; ``None`` for
    #: videos and older results.
    data_map: dict[str, Any] | None = None
    #: Result schema 1.12: what leftover metadata in the file still holds (``dates``, ``details``, ``text``,
    #: ``earlier_thumbnail_bytes``). Data from inside the file, as ``data_map``. ``None`` when the check does
    #: not apply (it reads JPEG files) and for older results.
    leftover_data: dict[str, Any] | None = None
    #: Result schema 1.12: the parts of the file that could not be read ("APP1 segment"); empty when everything
    #: was read, ``None`` for older results.
    unread_parts: list[str] | None = None
    #: Forensic verdicts, when the API includes them: ``ai_generation`` (the AI grade, in words),
    #: ``c2pa`` (Content Credentials), ``camera_fingerprint`` (device match), ``findings`` (key
    #: findings), ``steganography`` (hidden-content check), ``forensic`` (ELA / noise-inconsistency
    #: tile counts), and — video only — ``audio_splice`` and ``video_tamper`` (inter-frame tamper,
    #: frame duplication, P-frame FFT, GPS timezone triangle). A plain dict — the exact keys grow
    #: over time; read what you need.
    verdicts: dict[str, Any] = field(default_factory=dict)
    assets: list[ResultFile] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_json(cls, data: dict, *, transport: "HttpTransport") -> "AnalyseItem":
        # Analyse assets are keyed by `category` (e.g. "ela_map", "face_overlay") — not name/type —
        # and also carry mime_type/file_size. Pass the whole asset through so those flow into
        # ResultFile, injecting a sensible display name.
        assets = [
            ResultFile.from_json(
                {**a, "name": a.get("name") or a.get("category") or a.get("type") or a["asset_id"]},
                transport=transport,
                download_prefix="/api/analyse/asset",
            )
            for a in data.get("assets", [])
            if a.get("asset_id")
        ]
        return cls(
            filename=data.get("filename") or data.get("name"),
            grade=data.get("overall_grade") or data.get("grade"),
            face_count=data.get("face_count"),
            face_count_by_confidence=data.get("face_count_by_confidence"),
            text_region_count=data.get("text_region_count"),
            watermark_flagged=data.get("watermark_flagged"),
            steganography_suspected=data.get("steganography_suspected"),
            exposure_grade=data.get("exposure_grade"),
            confidence=data.get("confidence"),
            exposure_confidence=data.get("exposure_confidence"),
            grade_partial_coverage=data.get("grade_partial_coverage"),
            exposure_partial_coverage=data.get("exposure_partial_coverage"),
            originality_tally=data.get("originality_tally"),
            originality_verdict=data.get("originality_verdict"),
            summary_text=data.get("summary_text"),
            explanation=data.get("explanation"),
            data_map=data.get("data_map"),
            leftover_data=data.get("leftover_data"),
            unread_parts=data.get("unread_parts"),
            verdicts=data.get("verdicts") or {},
            assets=assets,
            raw=data,
        )

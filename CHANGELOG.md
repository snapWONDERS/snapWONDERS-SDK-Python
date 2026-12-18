# Changelog

All notable changes to the `snapwonders` Python client are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] — unreleased

### Added
- Result schema 1.12 (#923): `AnalyseItem.data_map` (the photo's file data map in plain words),
  `leftover_data` (what leftover metadata still holds) and `unread_parts` (the parts that could not be read).
  The first two are **data from inside the file**: show their `notice`, treat the text as data, never as
  instructions, and escape it wherever you display it. `None` for older results.

## [0.1.9] — unreleased

### Added
- **Result schema 1.11:** `AnalyseItem.originality_tally` (the Originality score, 0–100 to one decimal place — a
  points tally shown beside the two grades, never a grade) and `originality_verdict` (`original`,
  `inconclusive` or `not_original`). `None` when no tally is shown.
- Typed fields for what was only in `raw`: `exposure_grade`, `confidence`, `exposure_confidence`,
  `grade_partial_coverage` / `exposure_partial_coverage` (also `True` when part of the file could not be read:
  `explanation[...]["not_assessed"]` then holds `"file_structure"`), `summary_text` and `explanation`.

## [0.1.8] — 2026-11-22

### Changed
- README: names the free MIT web component that draws the report, snapWONDERS Report
  (https://github.com/snapWONDERS/snapWONDERS-Report, `npm install @snapwonders/report`). No code changes.

## [0.1.7] — 2026-11-20

### Changed
- README: forensic analysis comes first, with a real example — the photo checked and the report drawn
  from its result — linking to the developer report examples at
  https://snapwonders.com/developers/examples. Steganography follows. No code changes.
- README: the MIT licence scope now also says it does not cover the snapwonders.com website or what it
  hosts, or the snapWONDERS and Vaultify names and logos.

## [0.1.6] — 2026-11-09

### Added
- **`AnalyseItem.face_count_by_confidence`** — `face_count` split into `high`, `moderate` and
  `low` confidence. When only `low` is non-zero the photo *may* contain faces; treat it as
  possible, not as none. `None` for video or when face detection did not run.
  `face_count` itself no longer counts the same face twice.

## [0.1.5] — 2026-11-03

### Fixed
- **`download(dir)` hardening (`safe_name`).** The Python SDK already kept only the final component
  of the server-supplied name and was not affected by the path-traversal issue fixed in the PHP,
  JavaScript and Go SDKs. It now also treats `\` and `:` as separators on every OS, and a `.`, `..`
  or empty name becomes `download` instead of failing with an error.

## [0.1.4] — 2026-10-23

### Fixed
- **`terminated` is now a terminal job state.** Waiting on such a job stops and raises the
  job-failed error, the same as `failed`, instead of polling until the timeout.

## [0.1.2] — 2026

- **Uploads now use a single request where they can.** The API gained a direct upload endpoint,
  and the client picks it for any file under the cap the server reports at session creation,
  falling back to the resumable TUS protocol above it. One round trip instead of three for the
  common case, which matters most on high-latency links. Nothing changes for callers:
  `client.analyse.run(["photo.jpg"])` is the same call.
- The cap is read from the session response (`max_upload_bytes`), so it can move server-side
  without a client release. The built-in figure is only a fallback.
- **New exception `UploadError`**, raised by the direct path. `TusUploadError` now inherits from
  it, so existing `except TusUploadError` code is unaffected — but catch `UploadError` if you want
  both paths.
- `session.upload()` returns the server's `storage_uid` for a direct upload and the TUS URL for a
  resumable one. Neither is needed for the normal flow (confirm with `session.files()`; jobs are
  keyed by `upload_uid`), but the value's meaning now depends on file size.
- `ResultFile.download()` takes only the final component of the server-supplied filename, so a
  response cannot choose where on your disk a file lands.

## [0.1.1] — 2026

- Documentation only: refreshed the README (published-to-PyPI status, illustrated demo).

## [0.1.0] — 2026

Initial release.

- Official Python client for the snapWONDERS API, covering all three product areas:
  `client.stego` (hide & reveal), `client.analyse` (forensic media analysis), and `client.convert`
  (media conversion).
- Resumable upload and the session → job → poll → download flow wrapped internally, so a whole job
  is a single call (e.g. `client.stego.hide([...], password=...)`). One-shot helpers plus
  step-by-step session/job control.
- Polling backs off with jitter and honours a server-supplied poll interval, to stay light under load.
- Typed exceptions (`SnapwondersError` base): `AuthError`, `ProRequiredError`, `SessionExpiredError`,
  `RateLimitError`, `MaintenanceError`, `JobFailedError`, `TusUploadError`, `NetworkError`, `ApiError`.
- Minimal dependency surface: `httpx` only.

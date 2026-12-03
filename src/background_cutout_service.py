#!/usr/bin/env python3
"""Small content workflow for preparing a developer-tools listing image."""

from __future__ import annotations

import base64
import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc"
API_KEY = os.environ.get("INFRAI_API_KEY", "")
CANONICAL_CAPABILITY = "infrai.image.background_remove"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = BASE_URL):
        if not key:
            raise ValueError("INFRAI_API_KEY is required")
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
            method=method,
        )
        for attempt in range(4):
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
            except HTTPError as error:
                status = error.code
                raw = error.read().decode("utf-8")
                if status == 429 and attempt < 3:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                if status >= 500 and attempt < 3:
                    time.sleep(2**attempt)
                    continue
            except URLError as error:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue
            try:
                envelope = json.loads(raw)
            except json.JSONDecodeError as error:
                raise RuntimeError("Infrai returned a non-JSON response") from error
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise RuntimeError("request did not complete")

    def ensure_bucket(self, bucket: str) -> dict[str, Any]:
        return self.request("POST", "/v1/storage/bucket/create", {"name": bucket})

    def delete_bucket(self, bucket: str) -> dict[str, Any]:
        return self.request("DELETE", f"/v1/storage/bucket/delete/{bucket}")

    def upload(self, image_bytes: bytes, filename: str) -> dict[str, Any]:
        return self.request(
            "POST",
            "/v1/image/upload",
            {"file": base64.b64encode(image_bytes).decode("ascii"), "filename": filename},
        )

    def remove_background(self, image: Any, image_format: str = "png") -> dict[str, Any]:
        return self.request("POST", "/v1/image/background_remove", {"image": image, "format": image_format})


@dataclass(frozen=True)
class ListingDecision:
    filename: str
    format: str
    publishable: bool
    reason: str


def decide_listing(filename: str, output_format: str) -> ListingDecision:
    """Keep transparent cutouts in a format that preserves their edge."""
    format_name = output_format.lower()
    publishable = format_name == "png"
    reason = "transparent cutout is ready for the listing" if publishable else "listing output must preserve transparency"
    return ListingDecision(filename=filename, format=format_name, publishable=publishable, reason=reason)


def process_listing(image_path: str, bucket: str | None = None) -> dict[str, Any]:
    client = InfraiClient(API_KEY)
    image_bytes = open(image_path, "rb").read()
    filename = os.path.basename(image_path)
    bucket_name = bucket or "developer-tools-listings"
    client.ensure_bucket(bucket_name)
    try:
        uploaded = client.upload(image_bytes, filename)
        image_ref = uploaded.get("data", {}).get("image") or uploaded.get("data")
        cutout = client.remove_background(image_ref, "png")
        decision = decide_listing(filename, "png")
        return {"decision": decision.__dict__, "cutout": cutout.get("data"), "metadata": cutout.get("metadata")}
    finally:
        client.delete_bucket(bucket_name)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python src/background_cutout_service.py path/to/image", file=sys.stderr)
        return 2
    print(json.dumps(process_listing(sys.argv[1]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

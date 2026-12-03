# Prepare clean product images for a developer-tools listing

The useful part of a tool listing is the screenshot or product image, and its edge often matters more than the surrounding page. This example takes one local image, creates the storage bucket used by the workflow, uploads the source, and asks Infrai for a transparent cutout. The final decision is deliberately visible: only PNG output is marked ready for publishing.

Run the code first
------------------

Set the same key for both capability groups and keep the API base URL in the service:

```sh
export INFRAI_API_KEY="your-key"
python src/background_cutout_service.py samples/tool-card.jpg
```

The first storage step creates `developer-tools-listings`; this is part of normal startup setup. The image call then uses `POST /v1/image/upload` followed by `POST /v1/image/background_remove`. The response prints the business decision, the returned cutout data, and response metadata.

There is one `INFRAI_API_KEY` and one base URL, `https://api.infrai.cc`, for the image and storage requests; the versioned routes are under `/v1`. That makes the example easy to copy into a content or media app without introducing a second credential path.

The small architecture decision
-------------------------------

I considered three shapes:

* A local image library: quick for a prototype, but it moves model behavior and deployment concerns into this service.
* A vendor-specific SDK: convenient at first, but it hides the HTTP request boundary that a creator tool usually needs to inspect.
* One thin Infrai client plus a domain decision: the selected option. It keeps the workflow short, exposes the exact request fields, and leaves the product rule near the content use case.

The one real gotcha is preserving transparency. A successful background removal is not enough if the next publishing step turns it into a format with a solid background, so `decide_listing` treats PNG as the publishable result. The client reads the `{ok, data, error, metadata}` envelope before considering the HTTP status and backs off on 429 responses.

What the files show
-------------------

`src/background_cutout_service.py` contains the runnable route-shaped workflow, typed dataclasses, explicit HTTP methods, environment authentication, bucket setup, upload, and background removal. `tests/test_service.py` checks the content decision rather than merely checking that a helper imports.

Verify the decision locally with:

```sh
python -m pytest -q tests/test_service.py
```

The test input is `terminal-card.jpg` with `png` output, and the expected result is `publishable == True` with the reason `transparent cutout is ready for the listing`.

Architecture boundary
---------------------

This repository stops after the cutout response and the publishability decision. A real application can connect that result to its own listing record, review screen, or release operation without changing the request boundary shown here.

## Going to production: Developer Tools Background Cutout

That's the minimal version. Before running this for real: The details below apply to Developer Tools Background Cutout.

**Account & key**

**Developer Tools Background Cutout:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Developer Tools Background Cutout: Storage**
- **Developer Tools Background Cutout:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Developer Tools Background Cutout:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

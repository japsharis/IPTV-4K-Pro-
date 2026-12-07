"""Submit an authorized media file for expressive Tamil dubbing.
API key remains on the workstation/server, never in the Android APK.
The provider processes asynchronously; retrieve completed video in Content Studio
or using its documented export-status API. No IPTV URLs/credentials are uploaded.
"""
import argparse
import os
import sys
from pathlib import Path

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("media", type=Path)
    ap.add_argument("--source", default="en-IN", help="Provider-supported source language code")
    ap.add_argument("--target", default="ta-IN", choices=["ta-IN","en-IN","hi-IN","ml-IN","te-IN","kn-IN","bn-IN","mr-IN","gu-IN","pa-IN","or-IN","as-IN"])
    ap.add_argument("--style", default="modern-colloquial", choices=["modern-colloquial","classic-colloquial","auto","common-indic","formal","academic"])
    ap.add_argument("--authorized", action="store_true", help="Confirm rights to upload, dub and reproduce the speakers' voices")
    args = ap.parse_args()
    if not args.authorized:
        ap.error("You must have permission to upload and dub the media, including reproducing the original voices.")
    if not args.media.is_file() or args.media.stat().st_size <= 0:
        ap.error("Select an existing nonempty media file.")
    if args.media.suffix.lower() not in {".mp4",".mov",".mkv",".webm",".avi",".flv",".wmv"}:
        ap.error("Select a supported video file.")
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        ap.error("Set SARVAM_API_KEY in your local environment. Never commit it.")
    from sarvamai import SarvamAI
    client = SarvamAI(api_subscription_key=key)
    created = client.dubbing.create(
        source_language_code=args.source,
        target_language_codes=[args.target],
        export_options=["video", "audio", "srt"],
        voice_cloning=True,
        num_speakers=-1,
        register=args.style,
        job_name=args.media.name[:200],
    )
    job = created.data.job_id
    print("Created job:", job, flush=True)
    client.dubbing.upload(created.data.upload_url, args.media)
    client.dubbing.start(job_id=job)
    print("Submitted for asynchronous processing. Job:", job)
    print("Use the provider job/export status API or Content Studio to retrieve the completed mixed video.")
    print("Serve the authorized completed video through your private HTTPS media host, then open its URL in Japz IPTV 4K Pro > AI Dubbing (prepared video).")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Do not print raw provider errors that could include credentials or signed URLs.
        print("Dubbing request failed:", type(e).__name__, file=sys.stderr)
        sys.exit(1)

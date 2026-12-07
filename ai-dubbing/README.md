# JAPZ AI Dubbing beta (V81)
This is a prepared-video integration, not live dubbing. The original media player remains unchanged. No provider key is stored in Android and no playlist URL is automatically sent to an AI service.

## Prepare a permitted sample
1. Obtain permission for the media, translation, and reproduction of each speaker's voice. Use a short sample first; provider charges and duration limits apply.
2. Install Python 3 and run `python -m pip install --upgrade sarvamai`. Set SARVAM_API_KEY in your local environment, outside source control. See https://dashboard.sarvam.ai/ .
3. Run `python submit_dub.py sample.mp4 --source en-IN --target ta-IN --style modern-colloquial --authorized`.
4. Save the returned job ID. The provider processes asynchronously. Use the documented job and export status endpoints to obtain the completed video: https://docs.sarvam.ai/api/api-guides-tutorials/dubbing/overview . Download the mixed dubbed video, review the dialogue, sound mix and timing, and host it on a private HTTPS media host you control.
5. On Android, open Settings > AI Dubbing (prepared video), enter the title and complete video URL, confirm rights and play. The built-in player handles the prepared version.

The script requests speaker auto-detection, voice cloning, mixed audio/video and subtitles. `modern-colloquial` requests contemporary conversational language; `classic-colloquial` requests traditional conversational language; `auto` lets the provider infer tone. Exact regional slang, voice identity, background separation and lip timing are not guaranteed. The original video is not modified by the script. Provider API integration needs a real credential and sample to test. Live TV and real-time per-scene translation require additional backend work. Never expose an API key, raw provider credentials, or confidential media links in a public repository.

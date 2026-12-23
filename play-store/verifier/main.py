"""Google Play subscription verifier (deploy over HTTPS with rate limits)."""
import datetime as dt
import os

from flask import Flask, jsonify, request
import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
PACKAGE = "com.iptv4kpro.player"
PRODUCT = "japz_premium"
ALLOWED_STATES = {"SUBSCRIPTION_STATE_ACTIVE", "SUBSCRIPTION_STATE_IN_GRACE_PERIOD", "SUBSCRIPTION_STATE_CANCELED"}
UTC = dt.timezone.utc

@app.post("/verify")
def verify():
    data = request.get_json(silent=True)
    token = data.get("purchaseToken") if isinstance(data, dict) else None
    if not isinstance(token, str) or not 10 <= len(token) <= 4096 or any(ord(c)<33 or ord(c)>126 for c in token):
        return jsonify(error="Invalid request"), 400
    try:
        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/androidpublisher"])
        api = build("androidpublisher", "v3", credentials=creds, cache_discovery=False)
        subscription = api.purchases().subscriptionsv2().get(packageName=PACKAGE, token=token).execute()
        if subscription.get("subscriptionState") not in ALLOWED_STATES:
            return jsonify(active=False, leaseSeconds=0)
        now = dt.datetime.now(UTC)
        remaining = 0
        for line in subscription.get("lineItems", []):
            if line.get("productId") != PRODUCT:
                continue
            expiry = dt.datetime.fromisoformat(line["expiryTime"].replace("Z", "+00:00"))
            remaining = max(remaining, int((expiry-now).total_seconds()))
        if remaining <= 0:
            return jsonify(active=False, leaseSeconds=0)
        if subscription.get("acknowledgementState") == "ACKNOWLEDGEMENT_STATE_PENDING":
            api.purchases().subscriptions().acknowledge(packageName=PACKAGE,subscriptionId=PRODUCT,token=token,body={}).execute()
        elif subscription.get("acknowledgementState") != "ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED":
            return jsonify(error="Verification unavailable"), 503
        return jsonify(active=True,leaseSeconds=min(300,remaining))
    except HttpError as exc:
        # Never log tokens, subscription payloads, or Google error bodies.
        if exc.resp.status in (404, 410):
            return jsonify(active=False, leaseSeconds=0)
        return jsonify(error="Verification unavailable"), 503
    except Exception:
        return jsonify(error="Verification unavailable"), 503

@app.after_request
def prevent_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response

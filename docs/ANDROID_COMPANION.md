# JARVIS Android companion — integration contract

## Current server-side foundation

JARVIS v0.4 provides a package allowlist and a confirmation-gated request-preparation endpoint. It does not launch apps, read notifications, inspect other apps, or run Android shell commands.

Configure allowed package IDs with a comma-separated environment variable:

`JARVIS_ANDROID_ALLOWED_PACKAGES=com.android.settings,com.android.chrome`

Endpoints:

- `GET /android/apps` — lists packages explicitly allowlisted by the owner.
- `POST /android/launch/prepare` — validates a package and requires `confirmed: true`; returns a request marked `prepared_not_executed`.

Example request body:

```json
{
  "package_name": "com.android.settings",
  "confirmed": true
}
```

## Native companion requirements

The Android app must:

1. Pair with the local JARVIS service through an authenticated, owner-approved process.
2. Display the exact app name/package before launching it.
3. Use Android's supported package/intent APIs; never pass user text to a shell.
4. Request only the Android permissions needed for a feature, at the moment it is used.
5. Keep microphone use visible and push-to-talk as the initial voice mode.
6. Reject stale, malformed, or unpaired requests.

Until authenticated pairing exists, keep the API bound to localhost and do not expose it to the public internet.

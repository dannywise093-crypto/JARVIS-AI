# JARVIS Android Companion

This is the first native Android companion milestone. It currently provides a small status screen and checks the JARVIS Python API at `http://127.0.0.1:8000/health`.

## Build

The GitHub Actions workflow builds a debug APK and uploads it as the `jarvis-companion-debug` artifact.

## Run locally

1. Start the JARVIS Python API on the same Android device, bound to `127.0.0.1:8000`.
2. Install and open the companion APK.
3. Tap **Check JARVIS connection**.

The companion only contacts the loopback address on the same device. It does not scan networks, launch apps, record audio, or execute device commands. App launching and voice features are not implemented yet.

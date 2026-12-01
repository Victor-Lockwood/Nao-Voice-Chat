# Nao Speech

Nao's native speech recognition can only handle a limited, pre-loaded vocabulary, and the voice
detection event that gets raised does not do so in a timely manner.  This code makes use of RealtimeSTT
to transcribe the live audio data incoming from the mic.  The repo is set up such that so long as you have 
Ollama and Gemma3:4b installed, it should work out of the box with the correct IP and port set for your robot.
Make sure you have your robot's password saved as an environment variable called `ROBOT_PASS`.
The RAG features are optional; you may opt to remove them for your use case.

## System Requirements
The qi library for Nao is only available for Python 3.11 on Ubuntu.  You can use WSL as a workaround for use on Windows.
This code has been tested on WSL.

You may need to install RealtimeSTT manually.  Do so with pip using the recommended and faster-whisper options
(`pip install RealtimeSTT[recommended,faster-whisper]`).  Errors you may encounter:
- gcc error - You likely don't have GCC installed.  Install it with `sudo apt install build-essential`
- PyAudio is not installed
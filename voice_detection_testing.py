# Claude generated

import robot
import argparse
import os
import queue
import threading
from RealtimeSTT import AudioToTextRecorder
import sys


def feed_loop(audio_queue, recorder, stop_event):
    """Move audio from the NAO queue into RealtimeSTT, each chunk once."""
    while not stop_event.is_set():
        try:
            chunk = audio_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        recorder.feed_audio(chunk, original_sample_rate=16000)


def live(text):
    print("live:", text)


def main(robot_ip, robot_port, robot_password):
    nao = robot.Robot(robot_ip, robot_port, robot_password)

    recorder = AudioToTextRecorder(
        use_microphone=False,
        # enable_realtime_transcription=True,
        # on_realtime_transcription_update=live,
        realtime_model_type="tiny.en",
        model="small.en",
        spinner=False,
    )

    stop_event = threading.Event()
    feeder = threading.Thread(
        target=feed_loop,
        args=(nao.nao_sound_processing.audio_queue, recorder, stop_event),
        daemon=True,
    )
    feeder.start()

    print("Listening... Say 'exit' to stop.")
    try:
        while True:
            # Blocks until a full utterance is detected and transcribed
            text = recorder.text()
            if text:
                print("final:", text)
                if text.lower() == "exit":
                    nao.exit()
                    stop_event.set()
                    recorder.shutdown()
                    sys.stdout.flush()
                    sys.stderr.flush()

                    # After Claude debugging, this is the only way to stop hangs and zombie processes
                    # I've confirmed all the robot-related threads and services are stopped, there just seems to be a bug in the naoQI side
                    # that gets hung up on exit and prevents the main loop from quitting
                    os._exit(0)
    except KeyboardInterrupt:
        pass
    finally:
        nao.exit()
        stop_event.set()
        recorder.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-ip', default='192.168.1.125')
    parser.add_argument('-port', type=int, default=9559)
    args = parser.parse_args()

    main(args.ip, args.port, os.getenv("ROBOT_PASS"))
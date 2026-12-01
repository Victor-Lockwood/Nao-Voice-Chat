import argparse

import whisper

import os
import sys
import time
import queue
import threading
from RealtimeSTT import AudioToTextRecorder

import file_helpers
import robot
import rag
import llm_helper

def feed_loop(audio_queue, recorder, stop_event, wait_event):
    """Move audio from the NAO queue into RealtimeSTT, each chunk once."""

    # Stop event will kill the loop when set
    while not stop_event.is_set():
        try:
            chunk = audio_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        # Wait event is set when the robot is currently processing the response
        # if this flag is not set, then the robot will pick up on its own voice and end up
        # in a loop talking to itself
        if not wait_event.is_set():
            recorder.feed_audio(chunk, original_sample_rate=16000)


def main(robot_ip, robot_port, robot_password):
    # Nao code is necessary, rag code is not necessary.  Adapt to your needs.
    nao = robot.Robot(robot_ip, robot_port, robot_password)
    rag_model = rag.Rag()
    llm = llm_helper.LLM()
    llm.add_system_message()
    # whisper_model = whisper.load_model("small")

    # Set up the recorder - use_microphone is false because the Nao is not considered a microphone
    # it is considered an alternative audio source
    recorder = AudioToTextRecorder(
        use_microphone=False,
        realtime_model_type="tiny.en",
        model="small.en",
        spinner=False,
    )

    # Instantiate the events for the audio feed loops
    stop_event = threading.Event()
    wait_event = threading.Event()

    # Creates a thread for the audio feed loop
    feeder = threading.Thread(
        target=feed_loop,
        args=(nao.nao_sound_processing.audio_queue, recorder, stop_event, wait_event),
        daemon=True,
    )

    # Start the thread
    feeder.start()

    while True:

        while True:
            # Blocks until a full utterance is detected and transcribed
            user_response = recorder.text()
            if user_response:
                # Set the wait event so the transcription doesn't continue
                wait_event.set()
                break

        print(f"User response: {user_response}")

        # If the user says "exit", quit
        # Punctuation gets added to the end, chop it off
        if user_response.lower()[:-1] == "exit":
            # IMPORTANT!!! ALL OF THESE CALLS IN THIS IF STATEMENT NEED TO HAPPEN ON SHUTDOWN
            nao.exit()
            stop_event.set()
            recorder.shutdown()
            sys.stdout.flush()
            sys.stderr.flush()

            # After Claude debugging, this is the only way to stop hangs and zombie processes
            # I've confirmed all the robot-related threads and services are stopped, there just seems to be a bug in the naoQI side
            # that gets hung up on exit and prevents the main loop from quitting
            os._exit(0)


        # RAG stuff
        doc = f"{user_response}"
        document_texts = rag_model.retrieve(user_response)
        rag_model.add_document_to_store(doc)

        print(f"Retrieved documents: {document_texts}")

        llm.add_system_message() # Add system prompt
        llm.add_system_message(document_texts) # Add retrieved documents

        # Image stuff - optional
        # Do not call if LLM is not multimodal (eg. Llama)
        # If you clear this out, you don't need file_helpers.py
        image_paths = nao.take_picture(1, "jpg")
        local_file_paths = file_helpers.retrieve_files_from_robot(image_paths, "capture", "jpg", robot_ip, robot_password)
        encoded_img = file_helpers.encode_image(local_file_paths[0])

        # Add what the user said and the picture to the chat
        # Remove image_data argument if there's no image - it defaults to None and is handled accordingly
        llm.add_human_message(user_response, image_data=encoded_img)
        # llm.add_human_message(user_response)
        llm_response = llm.get_llm_response()

        # LLM requests an exit
        if "exit" in llm_response.lower():
            nao.exit()
            stop_event.set()
            recorder.shutdown()
            sys.stdout.flush()
            sys.stderr.flush()

            # After Claude debugging, this is the only way to stop hangs and zombie processes
            # I've confirmed all the robot-related threads and services are stopped, there just seems to be a bug in the naoQI side
            # that gets hung up on exit and prevents the main loop from quitting
            os._exit(0)

        print(f"LLM: {llm_response}")
        # Have the robot speak the response
        nao.talk(llm_response)
        # Let the feeder continue
        wait_event.clear()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-ip', default='192.168.1.125')
    parser.add_argument('-port', default=9559)

    args = parser.parse_args()

    ip = args.ip
    port = args.port
    password = os.getenv("ROBOT_PASS")

    main(ip, port, password)
    # try:
    #     main()
    # finally:
    #     sys.stdout.flush()
    #     sys.stderr.flush()
    #     os._exit(0)


import argparse

import whisper

import os
import sys
import time

import file_helpers
import robot
import rag
import llm_helper

def main(robot_ip, robot_port, robot_password):

    nao = robot.Robot(robot_ip, robot_port, robot_password)
    rag_model = rag.Rag()
    llm = llm_helper.LLM()
    llm.add_system_message()
    whisper_model = whisper.load_model("small")

    while True:
        if not nao.recording_available:
            time.sleep(1)
            continue

        local_audio = file_helpers.retrieve_files_from_robot(nao.local_audio, nao.audio_name, "wav", nao.ip,
                                               nao.password, is_image=False)

        user_response = file_helpers.transcribe_audio(local_audio[0], whisper_model)
        print(f"User response: {user_response}")
        if "exit" in user_response.lower():
            nao.exit()
            sys.stdout.flush()
            sys.stderr.flush()

            # After Claude debugging, this is the only way to stop hangs and zombie processes
            # I've confirmed all the robot-related threads and services are stopped, there just seems to be a bug in the naoQI side
            # that gets hung up on exit and prevents the main loop from quitting
            os._exit(0)



        doc = f"{user_response}"
        document_texts = rag_model.retrieve(user_response)
        rag_model.add_document_to_store(doc)

        print(f"Retrieved documents: {document_texts}")

        llm.add_system_message()
        llm.add_system_message(document_texts)

        image_paths = nao.take_picture(1, "jpg")
        local_file_paths = file_helpers.retrieve_files_from_robot(image_paths, "capture", "jpg", robot_ip, robot_password)
        encoded_img = file_helpers.encode_image(local_file_paths[0])

        llm.add_human_message(user_response, image_data=encoded_img)
        llm_response = llm.get_llm_response()

        if "exit" in llm_response.lower():
            nao.exit()
            sys.stdout.flush()
            sys.stderr.flush()

            # After Claude debugging, this is the only way to stop hangs and zombie processes
            # I've confirmed all the robot-related threads and services are stopped, there just seems to be a bug in the naoQI side
            # that gets hung up on exit and prevents the main loop from quitting
            os._exit(0)

        print(f"LLM: {llm_response}")
        nao.talk(llm_response)
        nao.recording_available = False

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


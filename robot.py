import threading
import os
import time
from threading import Thread

import qi

import file_helpers
import sound_processing_module

class Robot:

    def __init__(self, ip, port, password,
                 audio_path="/home/nao/recordings/",
                 image_path="/home/nao/recordings/",
                 image_name="capture",
                 audio_name = "recording"):
        """
        Main robot-related setup, services and methods.
        :param ip: IP of the robot.
        :param port: Port of the robot.
        :param password: Password for the robot.
        :param audio_path: Path on the robot's file system to save audio files.
        :param image_path: Path on the robot's file system to save images.
        :param image_name: What to name images when they are saved.
        """

        self.ip = ip
        self.port = port
        self.password = password
        self.audio_path = audio_path
        self.image_path = image_path
        self.image_name = image_name
        self.audio_name = audio_name
        self.local_audio = []

        # Start the robot application
        url = "tcp://" + self.ip + ":" + str(self.port)
        print(f"url: {url}")
        self.app = qi.Application(["MEMORY_ARCH", "--qi-url=" + url, "--qi-listen-url=tcp://0.0.0.0:45124"])
        self.app.start()

        self.session = self.app.session

        # Init services
        self.motion_service = self.session.service("ALMotion")
        self.posture_service = self.session.service("ALRobotPosture")
        self.tts_service = self.session.service("ALTextToSpeech")
        self.memory_service = self.session.service("ALMemory")

        # Photo capture and sound recording
        self.photo_capture = self.session.service("ALPhotoCapture")

        # Sound processing module setup
        self.nao_sound_processing = sound_processing_module.SoundProcessingModule(self.session)

        self.session.registerService(self.nao_sound_processing.module_name, self.nao_sound_processing)

        # Start audio processing as a separate thread
        self._processing_thread = threading.Thread(
            target=self.nao_sound_processing.startProcessing,
            daemon=True
        )
        self._processing_thread.start()


    def talk(self, dialog):
        self.tts_service.say(dialog)

    def take_picture(self, n_images, extension):
        """
        Take pictures from the Nao's POV.
        :param n_images: Number of pictures to take.
        :param extension: Extension of the image file(s).
        :return: Path to the photo.
        """
        self.photo_capture.setResolution(2) # Sets to VGA res, which I believe is the highest we can go
        self.photo_capture.setPictureFormat(extension)
        photo_paths = self.photo_capture.takePictures(n_images, self.image_path, self.image_name)
        return photo_paths[0]


    def exit(self):

        self.nao_sound_processing.exit()
        self._processing_thread.join(timeout=5)
        if self._processing_thread.is_alive():
            print("Sound processing thread did not stop")

        self.session.close()
        self.app.stop()
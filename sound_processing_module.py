import time

import queue

class SoundProcessingModule(object):
    """
    This module handles streaming of audio from the Nao's front microphone for voice detection.
    """
    def __init__(self, session):
        """
        Initialize the module.
        :param session: The qi session.
        """
        super(SoundProcessingModule, self).__init__()

        # TODO: Apparently we don't need most of this
        self.audio_service = session.service("ALAudioDevice")
        self.sampling_rate = 16000
        self.processing_done = False
        self.frame_count = 0
        self.mic_front = []
        self.module_name = "SoundProcessingModule"
        self.audio_queue = queue.Queue()
        self.is_detecting = False
        self.current_chunk = []

    def startProcessing(self):
        """
        Subscribe to the module's service and wait from processing to finish before unsubscribing.
        :return: None
        """
        self.audio_service.setClientPreferences(self.module_name, self.sampling_rate, 3, 0)
        self.audio_service.subscribe(self.module_name)

        while not self.processing_done:
            time.sleep(1)

        self.audio_service.unsubscribe(self.module_name)


    def processRemote(self, n_channels, c_samples_by_channel, timestamp, input_buffer):
        """
        Get the incoming stream from the mic, convert frames into .wav format and check if a voice is detected.
        This is not called by you, this is called from qi automatically when the service is subscribed to.
        :param n_channels: Number of audio channels.  Should be 1.
        :param c_samples_by_channel: Unsure, not documented.
        :param timestamp: Unsure, not documented.
        :param input_buffer: The 16 bit little endian audio stream.
        :return:
        """
        self.audio_queue.put(bytes(input_buffer))


    def exit(self):
        """
        Set the processing_done flag so processing loops terminate.
        :return: None
        """
        self.processing_done = True
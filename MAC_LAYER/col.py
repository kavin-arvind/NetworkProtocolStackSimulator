from send_header import *
from recv_header import *
import threading
import queue
from time import sleep, time
import pyaudio
from random import randrange

PyAudioObj = pyaudio.PyAudio()

carrier_sense_with_receive(PyAudioObj, 10, 2)
# send_message(Message("110101001010", 0, 0), PyAudioObj)

PyAudioObj.terminate()
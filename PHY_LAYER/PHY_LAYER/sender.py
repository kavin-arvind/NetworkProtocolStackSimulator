import pyaudio
import numpy as np
import bchlib
import sys # for command line arguments
from bitarray import bitarray 

from scipy.io.wavfile import write # for generating audio files

if __name__ == "__main__":
    args = sys.argv[1:] # command line arguments
    # if len(args) > 2:
    #     message = args[0]
    #     flip_bit1 = int(args[1])
    #     flip_bit2 = int(args[2])


    # if len(args) < 2 or args[-1] == "p":
    #     play_signal(signal)
    # elif sys.argv[-1] == "a":
    #     save_signal_to_file(signal)


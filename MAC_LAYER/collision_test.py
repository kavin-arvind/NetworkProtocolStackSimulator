import pyaudio
import numpy as np
from scipy.fftpack import fft
import time
import matplotlib.pyplot as plt
import bchlib
from bitarray import bitarray

from mac_header import *
i = 0
lasttime = time.time()

def detect_frequency(chunk):
    global lasttime, i
    freqs = np.fft.fftfreq(len(chunk), 1.0/SAMPLE_RATE)
    fft_values = np.abs(fft(chunk))
    # Find the dominant frequency in the chunk
    # we are removing all the negative frequencies as well as all frequencies < 100 Hz (most noise energy is there)
    reduced_fft_values = fft_values[25:len(fft_values)//2]
    reduced_freqs = freqs[25:len(freqs)//2]
    
    if(-lasttime  + time.time() > 1):
        if(lasttime != 0):
            print("Starting:0")
        else: 
            print(i)
        plt.plot(reduced_freqs,reduced_fft_values/np.max(reduced_fft_values))
        plt.ylim(0,2)
        plt.xticks(np.arange(0,25000,1000),rotation = 90,size = 7)
        plt.savefig("graphs/" + str(i) + ".png",dpi = 300)
        plt.close()
        lasttime = 0
        i = i + 1
        
        if(i >= 40):
            exit()
    dominant_freq = reduced_freqs[np.argmax(reduced_fft_values)]
    
    # Only consider significant signals
    if np.max(fft_values) > THRESHOLD:
        return abs(dominant_freq)
    return None

#reduce the message of form "10101010|00000000|11011101||0000" to "1010000011010000"
def reduce_message(message):
    output = ""
    to_read = True
    for i, char in enumerate(message):
        if char == "|" and to_read == False:
            to_read = True
        elif char != "|" and to_read == True:
            output += message[i:i+4]
            to_read = False
    return output

def recieve_message(PyAudioObj):

    p = PyAudioObj
    ## AI-GENERATED from here
    stream = p.open(format=pyaudio.paFloat32,
                    channels=1,
                    rate=SAMPLE_RATE,
                    input=True,
                    frames_per_buffer=CHUNK)
    ## AI-GENERATED to here

    start_time = time.time()
    message = ""

    while time.time() - start_time < LISTEN_DURATION:
        # Get a chunk of samples
        data = stream.read(CHUNK)
        chunk = np.frombuffer(data, dtype=np.float32)
        
        # Detect frequency
        frequency = detect_frequency(chunk)
        print(time.time(), ":", frequency)

        ideal_frequencies = list(range(MIN_FREQUENCY, MIN_FREQUENCY + 16*STEP_FREQUENCY, STEP_FREQUENCY))
        if frequency:
            for i, candidate in enumerate(ideal_frequencies):
                if abs(frequency - candidate) < FREQ_TOLERANCE:
                    message += (bin(i)[2:]).zfill(4)  # the 2: is to remove the '0b', zfill to add leading 0s to make it of length 4
                    # continue
                    break
            else: 
                if abs(frequency - GAP_FREQUENCY) < FREQ_TOLERANCE:
                    # print("adding |")
                    message += "|"
                elif abs(STOP_FREQ - frequency) < FREQ_TOLERANCE:
                    # print("Received Stop Frequency!")
                    break

    # print("Before reducing:",message) # dummy
    message = reduce_message(message)
    # print("After reducing:",message) # dummy

    print("Received Transmission          :", message)
    
    # Clean up
    stream.stop_stream()
    stream.close()
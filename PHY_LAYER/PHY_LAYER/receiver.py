import pyaudio
import numpy as np
from scipy.fftpack import fft
import time
import matplotlib.pyplot as pyplot
import bchlib
from bitarray import bitarray

## AI-GENERATED
def correct_data(packet,len_data):
    bch = bchlib.BCH(2, prim_poly=285)

    # Extract the data and the crc from the packet 
    corrupted_data = bytearray(packet[:len_data].tobytes())
    corrupted_crc = bytearray(packet[len_data:].tobytes())


    # print(len(corrupted_data)) # dummy
    # print(len(corrupted_crc)) # dummy
    # print(corrupted_data) # dummy
    # print(corrupted_crc) # dummy

    no_err = bch.decode(corrupted_data, corrupted_crc)
    # Decode the message to prepare correcting it

    bch.correct(corrupted_data, corrupted_crc)

    # create bitarray from the bytes returned from the correct function
    corrected_data = bitarray()
    corrected_data.frombytes(corrupted_data)
    
    corrected_crc = bitarray()
    corrected_crc.frombytes(corrupted_crc)

    return corrected_data[:len_data], corrected_crc

def bitarray_to_string(barr):
    # Convert bitarray to a string of '0' and '1'
    bit_string = ''.join(['1' if bit else '0' for bit in barr])
    
    return bit_string

# Constants
SPEEDUP = 1               # pulses per second
SAMPLE_RATE = 44100       # Sampling rate (samples per second)
CHUNK = 441*20 // SPEEDUP             # Number of samples per chunk 
THRESHOLD = 0.7          # Threshold to determine when a signal is present
LISTEN_DURATION = 50 // SPEEDUP      # Total listening duration in seconds (adjust if needed)
BIT_DURATION = 0.1        # Duration of each bit in seconds
GAP_DURATION = 0.1      # Duration of silence between bits in seconds
FREQ_TOLERANCE = 40       # Tolerance range around the target frequencies
STOP_FREQ = 4500
GAP_FREQUENCY = 2000

freq = []
ideal_frequencies = []
## AI-GENERATED
def detect_frequency(chunk):
    freqs = np.fft.fftfreq(len(chunk), 1.0/SAMPLE_RATE)
    fft_values = np.abs(fft(chunk))

    # Find the dominant frequency in the chunk
    # we are removing all the negative frequencies as well as all frequencies < 100 Hz (most noise energy is there)
    reduced_fft_values = fft_values[25:len(fft_values)//2]
    reduced_freqs = freqs[25:len(freqs)//2]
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

def listen_for_tones():
    ## AI-GENERATED from here
    p = pyaudio.PyAudio()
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
    msg_length = int(message[:5], 2)
    crc_length = int(message[5:10], 2)
    message1 = message[10:10+msg_length+crc_length]

    corrected_data, corrected_crc = correct_data(bitarray(message1), msg_length)
    # print("Corrected data and crc:", corrected_data, corrected_crc)

    crct_inp = bitarray_to_string(corrected_data)
    # Print the received message
    print("Received Transmission          :", message[:10+msg_length+crc_length])
    print("Message after error correction :", message[:10] + crct_inp + bitarray_to_string(corrected_crc))
    print("Correct input bit-string       :",crct_inp)

    # Clean up
    stream.stop_stream()
    stream.close()
    p.terminate()

if __name__ == "__main__":
    # Detect frequency in each chunk
    ideal_frequencies = list(range(2500, 4100, 100))

    listen_for_tones()

    pyplot.plot(np.arange(len(freq)),np.array(freq))
    pyplot.savefig("test.png")

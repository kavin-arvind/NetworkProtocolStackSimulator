import pyaudio
import numpy as np
from scipy.fftpack import fft
from scipy.signal import find_peaks
import time
import matplotlib.pyplot as pyplot
import bchlib
from bitarray import bitarray
import matplotlib.pyplot as plt
from mac_header import *
from typing import List, Tuple
i = 0
lasttime = time.time()
def frequencies_is_valid(freqs: List[int]) -> str:
    '''
    Inputs a list of frequencies, and determines if they are a valid list of frequencies or not.
    The input is a list of exact frequencies we are using, not measured ones 
    If yes, returns the message, and if No, returns empty string
    '''

    # if we couldn't hear anything
    if len(freqs) == 0:
        return ""
    
    # if the first frequency is stop or gap frequency we started hearing it from the middle so we ignore
    if freqs[0] == STOP_FREQ or freqs[0] == GAP_FREQUENCY:
        return ""
    
    # if we couldn't hear until the end
    # if freqs[-1] != STOP_FREQ:
    #     return ""
    
    message = ""
    for freq in freqs:
        for bitstr, candidate in FREQUENCIES.items():
            # if we heard the stop frequency you're done
            if freq == candidate and bitstr == "STOP":
                # print("Reduced message: ", message)
                return reduce_message(message)
            if freq == candidate:
                message += bitstr
                break   # go to the next frequency

    return ""

def bin_frequencies(reduced_fft_values, tolerance = FREQ_TOLERANCE):
    # Initialize a list of lists to hold indices for each bin
    bin_midpoints = range(MIN_FREQUENCY,max(FREQUENCIES.values()),STEP_FREQUENCY)
    return list(bin_midpoints) , np.array([np.sum(reduced_fft_values[(i - tolerance - CUTOFF_FREQUENCY) * CHUNK // SAMPLE_RATE:(i + tolerance - CUTOFF_FREQUENCY) * CHUNK // SAMPLE_RATE]) for i in bin_midpoints])

def detect_frequency(chunk):
    '''
    Returns the largest frequency as well as if a collision is detected, 
    excluding frequencies near 2000 Hz and grouping peaks within a frequency tolerance.
    
    Parameters:
    chunk         : ndarray : The audio signal chunk
    
    Returns:
    largest_freq  : float    : The largest detected frequency
    collision     : bool     : Whether a frequency collision is detected
    '''
    global i
    # FFT and frequency computation
    freqs = np.fft.fftfreq(len(chunk), 1.0 / SAMPLE_RATE)
    fft_values = np.abs(np.fft.fft(chunk))
    
    # Remove negative frequencies and frequencies below cutoff
    start_idx = CUTOFF_FREQUENCY * CHUNK // SAMPLE_RATE
    reduced_fft_values = fft_values[start_idx:len(fft_values) // 2]
    reduced_freqs = freqs[start_idx:len(freqs) // 2]
    
    # BINS for the clid freqs
    bin_midpoints, bins = bin_frequencies(reduced_fft_values)
    
    # normalised
    bins = bins/np.sum(bins)
    
    largest_bins_indices = np.argsort(bins)
    largest_bin_1 = bins[largest_bins_indices[-1]]
    largest_bin_2 = bins[largest_bins_indices[-2]]
    
    min_threshold = 0.2
    
    collision = (
        largest_bin_1 > min_threshold and
        largest_bin_2 > min_threshold 
    )
    
    largest_bin_frequency_1 = bin_midpoints[largest_bins_indices[-1]]
    largest_bin_frequency_2 = bin_midpoints[largest_bins_indices[-2]]

    max_frequency = reduced_freqs[np.argmax(reduced_fft_values)]

    # if collision:# Optionally plot if collision is detected
    #     plt.bar(bin_midpoints,bins, width=0.8)
    #     plt.ylim(0, 1)
    #     plt.savefig(f"graphs/collision_{i}.png", dpi=300)
    #     plt.close()
    #     print(f"Collision Detected: {largest_bin_frequency_1:.2f} Hz : {largest_bin_frequency_2:.2f} Hz {i}")
    #     i += 1

    return max_frequency, False
    
#reduce the message of form "10101010|00000000|11011101||0000" to "1010000011010000"
def reduce_message(message: str) -> str:
    return "".join([meta_reduce_message(i) for i in message.split("|")])


def carrier_sense_with_receive(PyAudioObj, cutoff_time: float, min_time_for_Sensing: float) -> Tuple[bool, str, bool]:
    '''
    this does carrier sensing, and returns (true,"") when we get a continuous silence of cuttoff_time to start sending RTS.
    returns (False, message) if some actual meaningfull message came (i.e, started correctly, and ended with a stop frequency with gap frequency at the middle).
    '''
    
    p = PyAudioObj
    num_chunks = int(cutoff_time * SAMPLE_RATE / CHUNK) # number of chunks of consecutive silence after which we return
    error_chunks = int(min_time_for_Sensing * SAMPLE_RATE / CHUNK) # number of chunks of noise after which we think it's interference and reset counter
    counter = 0
    error_counter = 0
    error_frequencies = []

    ## AI-GENERATED from here
    stream = p.open(format=pyaudio.paFloat32,
                    channels=1,
                    rate=SAMPLE_RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

    collision_global = False

    while counter < num_chunks:
        
        # Get a chunk of samples
        data = stream.read(CHUNK)
        chunk = np.frombuffer(data, dtype=np.float32)
        
        # Detect frequency
        frequency, collision = detect_frequency(chunk)
        collision_global = collision or collision_global
        # print(time.time(), ":", frequency)
        
        for bitstr, candidate in FREQUENCIES.items():
            
            # goes inside the if statement if we got something in our range
            if abs(frequency - candidate) < FREQ_TOLERANCE:
                if error_counter > error_chunks:
                    counter = 0
                
                # counter does not increment if we get an error frequency. Its like the counter is waiting to increment while deciding.
                error_counter += 1
                error_frequencies.append(candidate)
                break   # this will just go to back to the top of the while loop 
        
        # if there was no interference
        else:
            # print("Errored freq:",frequency)
            counter += 1
            error_counter = 0
            # we get the previous interference (if it existed) and convert it to a message
            error_message = frequencies_is_valid(error_frequencies)
            # if the interference was an actual message it goes inside the if
            if error_message != "" and (not collision_global): #if proper message came
                stream.stop_stream()
                stream.close()
                # print("Proper message:", error_message)
                return (False, error_message, False)
            # if not we just continue carrier sensing 
            elif collision_global: # if collision happened
                counter = 0
                # print("Collision Detected:", error_frequencies)
                error_frequencies = []
                collision_global = False
            else: # was just a random noise
                if error_frequencies != []:
                    # print("Noise ignored", error_frequencies, error_message, collision_global)
                    pass
                error_frequencies = []
                collision_global = False

                
        # print("Counter: ", counter, " Error Counter: ", error_counter, " Error Freqs: ", error_frequencies)

    # Function should reach here if you hear nothing in our range 
    stream.stop_stream()
    stream.close()
    
    return (True, "", collision_global)


def process_DARCTS(message_string: str, what_are_you_testing_for: str) -> Message:
    '''
    Just provide a message string, and give a string "DATA", "ACK", "RTS" or "CTS" as argument. 
    It checks if message is RTS/CTS, and if valid, returns a Message object with data as "SUCCESS"
    If not valid returns Message object with data as "ERROR"
    '''
    if what_are_you_testing_for == "DATA":
        if len(message_string) <= 2*4: # 4 bits for message start, and 4 for size
            return Message("", 0, 0)
        if message_string[0:4] != MESSAGE_START:
            return Message("", 0, 0)
        length = to_int(message_string[4:8])
        return(Message(message_string[8:8+length], 0, 0))   # successful data
    
    else:
        if len(message_string) != 2*4:
            return Message("", 0, 0)
        
        if what_are_you_testing_for == "CTS":
            if message_string[0:4] != CTS_START:
                return Message("", 0, 0)
        elif what_are_you_testing_for == "RTS":
            if message_string[0:4] != RTS_START:
                return Message("", 0, 0)
        elif what_are_you_testing_for == "ACK":
            if message_string[0:4] != ACK_START:
                return Message("", 0, 0)
        else:
            print("Given Wrong argument")
            return Message("", 0, 0)
        
        return Message("SUCCESS", to_int(message_string[4:6]), to_int(message_string[6:8])) # successful RTS/CTS/ACK

def MY_distance_from_lowest_id(sender : int, me : int = MY_NODE_ID) -> int:
    counter = 0
    for i in range(4):
        if i == me:
            return counter
        
        if i != BROADCAST_MODE_ID and i != sender:
            counter += 1
    
    return counter
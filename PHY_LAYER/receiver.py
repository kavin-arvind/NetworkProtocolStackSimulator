import pyaudio
import numpy as np
from scipy.fft import fft

# Constants
SAMPLE_RATE = 44100  # Sampling rate
DURATION = 0.1       # Duration of each bit sound in seconds
LOW_FREQ = 500       # Frequency for bit 0
HIGH_FREQ = 1000     # Frequency for bit 1
START_FREQ = 1500    # Frequency for start signal
THRESHOLD = 200      # Frequency detection threshold

# Set up PyAudio
p = pyaudio.PyAudio()

# Open a stream to capture audio
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                input=True,
                frames_per_buffer=int(SAMPLE_RATE * DURATION))

# Function to analyze the frequency of the signal
def detect_frequency(signal):
    # Perform FFT on the audio signal
    N = len(signal)
    freq_data = fft(signal)
    freq_magnitudes = np.abs(freq_data[:N // 2])
    
    # Find the frequency with the highest magnitude
    peak_frequency = np.argmax(freq_magnitudes) * SAMPLE_RATE / N
    
    return peak_frequency

# Function to decode the bit based on frequency
def decode_bit(frequency):
    if abs(frequency - LOW_FREQ) < THRESHOLD:
        return '0'
    elif abs(frequency - HIGH_FREQ) < THRESHOLD:
        return '1'
    else:
        return None

# Function to wait for the start signal
def wait_for_start_signal():
    print("Waiting for start signal...")
    while True:
        # Capture audio data
        data = stream.read(int(SAMPLE_RATE * DURATION))
        signal = np.frombuffer(data, dtype=np.int16)
        
        # Detect the frequency
        frequency = detect_frequency(signal)
        
        # If the frequency matches the start frequency, break the loop
        if abs(frequency - START_FREQ) < THRESHOLD:
            print("Start signal detected!")
            break

# Receiving loop
def receive_message(bit_count):
    message = ''
    for _ in range(bit_count):
        # Capture audio data
        data = stream.read(int(SAMPLE_RATE * DURATION))
        signal = np.frombuffer(data, dtype=np.int16)
        
        # Detect the frequency
        frequency = detect_frequency(signal)
        print(f"Detected Frequency: {frequency}")
        
        # Decode the bit
        bit = decode_bit(frequency)
        if bit is not None:
            message += bit
        else:
            print("Error: Couldn't detect a valid bit.")
    
    return message

# Example usage: Wait for the start signal and then receive a message of 10 bits
if __name__ == "__main__":
    wait_for_start_signal()  # Wait until the start signal is detected
    print("Listening for the message...")
    bit_message = receive_message(10)
    print("Received message:", bit_message)

# Clean up PyAudio
stream.stop_stream()
stream.close()
p.terminate()
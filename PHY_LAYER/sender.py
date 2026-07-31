import pyaudio
import numpy as np

# Constants
SAMPLE_RATE = 44100  # Sampling rate
DURATION = 0.1       # Duration of each bit sound in seconds
LOW_FREQ = 500       # Frequency for bit 0
HIGH_FREQ = 1000     # Frequency for bit 1
START_FREQ = 1500    # Frequency for start signal
AMPLITUDE = 0.5      # Amplitude of the sound

# Message to encode (bit string)
message = '1010100011'  # Example bit message

# Generate sound for a single frequency
def generate_tone(frequency, duration):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    tone = AMPLITUDE * np.sin(frequency * 2 * np.pi * t)
    return tone

# Modified part of sender script
def encode_message_as_signal(message):
    signal = np.array([])
    
    # Add start signal
    signal = np.concatenate((signal, generate_tone(START_FREQ, DURATION)))
    
    # Encode the message
    for bit in message:
        freq = HIGH_FREQ if bit == '1' else LOW_FREQ
        signal = np.concatenate((signal, generate_tone(freq, DURATION)))
    
    return signal


# Play the signal
def play_signal(signal):
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32,
                    channels=1,
                    rate=SAMPLE_RATE,
                    output=True)
    
    # Convert the signal to 32-bit float and play
    stream.write(signal.astype(np.float32).tobytes())
    
    # Clean up
    stream.stop_stream()
    stream.close()
    p.terminate()

# Encode and play the message
if __name__ == "__main__":
    signal = encode_message_as_signal(message)
    play_signal(signal)
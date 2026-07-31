import pyaudio
import numpy as np
import bchlib
import sys # for command line arguments
from bitarray import bitarray 

from scipy.io.wavfile import write # for generating audio files

from mac_header import *

def RTS(PyAudioObj, sender: int, reciever: int) -> None:
    '''
    Sends the RTS message as an audio signal
    '''
    print(f"Sending RTS from {sender} to {reciever}")
    m = Message(RTS_START + to_binary(sender, 2) + to_binary(reciever, 2), sender, reciever)
    send_message(m, PyAudioObj)
    
def CTS(PyAudioObj, sender: int, reciever: int) -> None:
    '''
    Sends the CTS message as an audio signal
    '''
    print(f"Sending CTS from {sender} to {reciever}")
    m = Message(CTS_START + to_binary(sender, 2) + to_binary(reciever, 2), sender, reciever)
    send_message(m, PyAudioObj)
    
def ACK(PyAudioObj, sender: int, reciever: int) -> None:
    '''
    Sends the ACK message as an audio signal
    '''
    print(f"Sending ACK from {sender} to {reciever}")
    m = Message(ACK_START + to_binary(sender, 2) + to_binary(reciever, 2), sender, reciever)
    send_message(m, PyAudioObj)
    
def generate_tone(frequency: int, duration: float):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
    tone = AMPLITUDE * np.sin(frequency * 2 * np.pi * t)
    return tone

def get_signal(message: str):
    '''
    If we have a message as a bitstring we return a signal to send with PyAudio
    '''
    # Pad 0s to the message to make it a multiple of 4
    rem = len(message) % 4
    # print('0'*((4-rem)%4)) # dummy
    message = message + '0'*((4-rem)%4)

    signal = np.array([])
    # print(message) # dummy
    # print(len(message)//4) # dummy
    for i in range(0,len(message),4):
        freq = FREQUENCY(message[i:i+4])
        signal = np.concatenate((signal, generate_tone(freq, BIT_DURATION)))
        signal = np.concatenate((signal, generate_tone(GAP_FREQUENCY,GAP_DURATION)))
        # print(i,message[i:i+4],freq) # dummy
    # stop signal
    signal = np.concatenate((signal, generate_tone(STOP_FREQ, BIT_DURATION)))

    return signal

def encode_message_as_signal(bitstr: str):
    '''
    NOOB FUNCTION (is the same as get_signal lol)
    '''
    
    signal = np.array([])
    # print(bitstr)
    signal = get_signal(bitstr)
    
    return signal

## AI-GENERATED
def play_signal(signal, PyAudioObj) -> None:
    '''
    Given a signal it plays the audio
    '''
    p = PyAudioObj
    stream = p.open(format=pyaudio.paInt16,
                    channels=1,
                    rate=SAMPLE_RATE,
                    output=True)
    
    # Normalize to the 16-bit range and convert to int16
    signal_int16 = np.int16(signal / np.max(np.abs(signal)) * 32767)
    
    # Play the signal
    stream.write(signal_int16.tobytes())
    
    # Clean up
    stream.stop_stream()
    stream.close()

## AI-GENERATED
def save_signal_to_file(signal, filename='signal.wav', sample_rate=SAMPLE_RATE):
    # Normalize to the 16-bit range
    signal_int16 = np.int16(signal / np.max(np.abs(signal)) * 32767)
    
    # Write the signal to a WAV file
    write(filename, sample_rate, signal_int16)
    
    # print(f"Audio file {filename} created.")

def send_message(Message: Message, PyAudioObj) -> None:
    '''
    Given a message as bitstring with the receiver, it plays the message as an audio signal
    '''
    signal = encode_message_as_signal(Message.data)
    play_signal(signal, PyAudioObj)

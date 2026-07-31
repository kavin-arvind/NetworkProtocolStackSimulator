# Node id (Node ids can be 0, 1, 2, 3)
MY_NODE_ID = 2
MAX_NETWORK_TIME = 1000 # total time for which demo could extend to

# Constants
SPEEDUP = 2          # pulses sent per second 
SAMPLE_RATE = 44100  # Sampling rate
CHUNK = int(441*20 / SPEEDUP)
BIT_DURATION = 1 / SPEEDUP # Duration of each bit in seconds
GAP_DURATION = 1 / SPEEDUP # Duration of silence between bits in seconds
STOP_FREQ = 4500     # Frequency to denote end of message
AMPLITUDE = 2    # Amplitude of the sound
GAP_FREQUENCY = 2300    # frequency sent between two 4-bit length signals
MIN_FREQUENCY = 2500
STEP_FREQUENCY = 100
FREQ_TOLERANCE = 20
LISTEN_DURATION = 40 / SPEEDUP
THRESHOLD = 0.1 # scam
CUTOFF_FREQUENCY = 1500 # to cutoff these frequencies during noise

MESSAGE_START = "0000"
RTS_START = "0011"
CTS_START = "1100"
ACK_START = "1111"
ERR_START = "1010"

SLOT_TIME = 3.0
ERROR_TIME = 1.0
RTS_WAIT_TIME = 3.0
CTS_WAIT_TIME = 3.0
ACK_WAIT_TIME = 3.0

BROADCAST_MODE_ID = 0

def FREQUENCY(bitstr: str) -> int:
    '''
    frequency("0011") = 2800
    '''
    if bitstr == "STOP":
        return STOP_FREQ
    if bitstr == "GAP":
        return GAP_FREQUENCY
    return MIN_FREQUENCY + int(bitstr, 2)*STEP_FREQUENCY

FREQUENCIES = {
    "STOP" : STOP_FREQ,
    "|"  : GAP_FREQUENCY,
    "0000" : MIN_FREQUENCY + 0*STEP_FREQUENCY,
    "0001" : MIN_FREQUENCY + 1*STEP_FREQUENCY,
    "0010" : MIN_FREQUENCY + 2*STEP_FREQUENCY,
    "0011" : MIN_FREQUENCY + 3*STEP_FREQUENCY,
    "0100" : MIN_FREQUENCY + 4*STEP_FREQUENCY,
    "0101" : MIN_FREQUENCY + 5*STEP_FREQUENCY,
    "0110" : MIN_FREQUENCY + 6*STEP_FREQUENCY,
    "0111" : MIN_FREQUENCY + 7*STEP_FREQUENCY,
    "1000" : MIN_FREQUENCY + 8*STEP_FREQUENCY,
    "1001" : MIN_FREQUENCY + 9*STEP_FREQUENCY,
    "1010" : MIN_FREQUENCY + 10*STEP_FREQUENCY,
    "1011" : MIN_FREQUENCY + 11*STEP_FREQUENCY,
    "1100" : MIN_FREQUENCY + 12*STEP_FREQUENCY,
    "1101" : MIN_FREQUENCY + 13*STEP_FREQUENCY,
    "1110" : MIN_FREQUENCY + 14*STEP_FREQUENCY,
    "1111" : MIN_FREQUENCY + 15*STEP_FREQUENCY,
}

def to_binary(number: int, length: int) -> str:
    '''
    to_binary(3, 2) = "11"
    '''
    binary = bin(number)[2:]
    if length - len(binary) > 0:    # if we need to pad with zeros
        return '0'*(length - len(binary)) + binary
    return binary[-length:]

def to_int(binary: str) -> int:
    '''
    to_int("1011") = 11
    '''
    return int(binary, 2)

def meta_reduce_message(s : str) -> str:
    """
    Take a string of length multiple of 4 and return the string of length 4 that occurs max number of times
    """
    n = len(s)
    
    if n % 4 != 0 or n == 0:
        return ""
    
    l = [0]*16
    for i in range(0,n,4):
        l[ to_int(s[i:i+4]) ] += 1
    
    return to_binary(l.index(max(l)),4)

class Message:
    def __init__(self, data, sender, receiver):
        '''
        data -> bit string,
        receiver -> int
        '''
        self.data = data
        self.sender = sender
        self.receiver = receiver

    def display_info(self):
        print(f"Data: {self.data}, From: {self.sender}, To: {self.receiver}")

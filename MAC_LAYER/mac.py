from send_header import *
from recv_header import *
import threading
import queue
from time import sleep, time
import pyaudio
from random import randrange

# Queue to hold messages to be sent
message_queue = queue.Queue()

def enter_listener(filename):
    '''
    Function to listen for Enter key and add messages to queue
    '''
    with open(filename, 'r') as file:
        messages = file.readlines()  # Assuming one message per line
    
    index = 0
    while index < len(messages):
        input("Press Enter to send a message...\n")  # Wait for Enter key press
        message, receiver = tuple(messages[index].split())
        receiver = int(receiver)
        if message and receiver > -1:
            if len(message) > 15:
                print("Skill issue why you send big message")
            else:
                print(f"Adding message {message} to queue which is to be sent to {receiver}")
                message_queue.put((message, receiver))  # Add message to queue
        index += 1

def process_messages(PyAudioObj):
    '''
    Function to send messages from the queue
    '''
    output_stream = open("output.txt", "w") # output filestream
    start_time = time()
    while time() - start_time < MAX_NETWORK_TIME:
        if not message_queue.empty():
            # STATE : CarrierSensing 1

            # get message from the queue
            message_to_send, receiver = message_queue.get()
            message_queue.task_done()
            
            # initialize variables
            attempts = 0
            random_time_max = 4
            while True:
                is_Silence, message, collision = carrier_sense_with_receive(PyAudioObj, randrange(1, random_time_max, 1) * SLOT_TIME, ERROR_TIME)
                if is_Silence:
                    # print("It's silent and we have a message to send")
                    # _____sending RTS_______
                    RTS(PyAudioObj, MY_NODE_ID, receiver)
                    # print("Now waiting for a CTS")
                    is_Silence_cts, cts, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                    
                    if is_Silence_cts or collision:
                        print(f"We got nothing clear sent :(")
                        attempts += 1
                        random_time_max = min(2*random_time_max, 16)
                        continue
                    else:
                        # _________received message supposed to be CTS to us___________
                        cts_obj = process_DARCTS(cts, "CTS")
                        if cts_obj.data == "SUCCESS" and cts_obj.receiver == MY_NODE_ID:
                            print(f"We got CTS, now to send message| Received: {cts}")
                            # _______sending actual data________
                            send_message(Message(MESSAGE_START + to_binary(len(message_to_send), 4) + message_to_send, MY_NODE_ID, receiver), PyAudioObj)
                            # print("Now waiting for acknowledgement")
                            is_Silence_ack, ack, collision = carrier_sense_with_receive(PyAudioObj, ACK_WAIT_TIME, ERROR_TIME)
                            
                            if is_Silence_ack or collision:
                                print("Couldn't hear any acknowledgement")
                                attempts += 1
                                random_time_max = min(2*random_time_max, 16)
                                continue
                            else:
                                # ____________received message, supposed to be acknowledgement__________
                                ack_obj = process_DARCTS(ack, "ACK")
                                if ack_obj.data == "SUCCESS" and ack_obj.receiver == MY_NODE_ID:
                                    print(f"We got acknowledgement :) | Received: {ack}")
                                    output_stream.write(f"[SENT]: {message_to_send} {receiver} {time()}\n")
                                    output_stream.flush()
                                    # done
                                    break
                                else:
                                    print(f"We heard something but it wasn't an acknowledgement :( | Received: {ack}")
                                    attempts += 1
                                    random_time_max = min(2*random_time_max, 16)
                                    continue
                        else:
                            if cts_obj.data == "SUCCESS" and cts_obj.sender == BROADCAST_MODE_ID:
                                is_Silence_data, data, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                                if is_Silence_data or collision:
                                    continue
                                else:
                                    data_obj = process_DARCTS(data, "DATA")
                                    if data_obj.data:
                                        print(f"We received the message successfully :) | Received: {data_obj.data}")
                                        output_stream.write(f"[RECVD]: {data_obj.data} {rts.sender} {time()}\n")
                                        output_stream.flush()
                                        # data_obj.display_info()
                                        # print()
                                        # ___________done______________
                                        continue
                                    else:
                                        print(f"We heard something but it wasn't a message for us | Received: {data}")
                                        continue

                            print(f"We heard something but it wasn't a CTS for us | Received: {cts}")
                            attempts += 1
                            random_time_max = min(2*random_time_max, 16)
                            continue
                else:
                    print(f"We heard something | Received: {message}")
                    cts_obj = process_DARCTS(message, "CTS")
                    if cts_obj.data == "SUCCESS" and cts_obj.sender == BROADCAST_MODE_ID:
                        is_Silence_data, data, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                        if is_Silence_data or collision:
                            continue
                        else:
                            data_obj = process_DARCTS(data, "DATA")
                            if data_obj.data:
                                print(f"We received the message successfully :) | Received: {data_obj.data}")
                                output_stream.write(f"[RECVD]: {data_obj.data} {rts.sender} {time()}\n")
                                output_stream.flush()
                                # ___________done______________
                                continue
                            else:
                                print(f"We heard something but it wasn't a message for us | Received: {data}")
                                continue

                    # ______For me or not_______
                    rts = process_DARCTS(message, "RTS")
                    if rts.data == "SUCCESS" and (rts.receiver == MY_NODE_ID or rts.receiver == BROADCAST_MODE_ID):
                        print(f"Ooo we got an RTS for us | Received: {message}")
                        # ______ received our RTS ___________
                        if rts.receiver == BROADCAST_MODE_ID:
                            print("Distance: ", MY_distance_from_lowest_id(rts.sender))
                            if MY_distance_from_lowest_id(rts.sender) == 0:
                                CTS(PyAudioObj, BROADCAST_MODE_ID, rts.sender)
                            else:
                                carrier_sense_with_receive(PyAudioObj, ACK_WAIT_TIME, ERROR_TIME)
                        else:
                            CTS(PyAudioObj, MY_NODE_ID, rts.sender)
                        # print("Now waiting for the actual data")
                        is_Silence_data, data, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                        if is_Silence_data or collision:
                            print("Couldn't hear the message :(")
                            attempts += 1
                            random_time_max = min(2*random_time_max, 16)
                            continue
                        else:
                            data_obj = process_DARCTS(data, "DATA")
                            if data_obj.data:
                                print(f"We received the message successfully :) | Received: {data_obj.data}")
                                output_stream.write(f"[RECVD]: {data_obj.data} {rts.sender} {time()}\n")
                                output_stream.flush()
                                if rts.receiver == BROADCAST_MODE_ID:
                                    print("Distance: ", MY_distance_from_lowest_id(rts.sender))
                                    if MY_distance_from_lowest_id(rts.sender) == 0:
                                        ACK(PyAudioObj, BROADCAST_MODE_ID, rts.sender)
                                    else:
                                        carrier_sense_with_receive(PyAudioObj, ACK_WAIT_TIME, ERROR_TIME)
                                else:
                                    ACK(PyAudioObj, MY_NODE_ID, rts.sender)
                                # ___________done______________
                                continue
                            else:
                                print(f"We heard something but not properly | Received: {data}")
                                attempts += 1
                                random_time_max = min(2*random_time_max, 16)
                                continue
        else:
            # print("We have nothing to send, just listening randomly")
            is_Silence, message, collision = carrier_sense_with_receive(PyAudioObj, SLOT_TIME, ERROR_TIME)
            if is_Silence or collision:
                # print("Having nothing to send, heard nothing also lol")
                continue
            else:
                # print("We have nothing to send but heard something")
                cts_obj = process_DARCTS(message, "CTS")
                if cts_obj.data == "SUCCESS" and cts_obj.sender == BROADCAST_MODE_ID:
                    is_Silence_data, data, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                    if is_Silence_data or collision:
                        continue
                    else:
                        data_obj = process_DARCTS(data, "DATA")
                        if data_obj.data:
                            print(f"We received the message successfully :) | Received: {data_obj.data}")
                            output_stream.write(f"[RECVD]: {data_obj.data} {rts.sender} {time()}\n")
                            output_stream.flush()
                            data_obj.display_info()
                            print()
                            # ___________done______________
                            continue
                        else:
                            print(f"We heard something but not properly | Received: {data}")
                            continue

                # ______For me or not_______
                rts = process_DARCTS(message, "RTS")
                if rts.data == "SUCCESS" and (rts.receiver == MY_NODE_ID or rts.receiver == BROADCAST_MODE_ID):
                    # print("Ooo heard RTS for me")
                    # ______ received our RTS ___________
                    if rts.receiver == BROADCAST_MODE_ID:
                        print("Distance: ", MY_distance_from_lowest_id(rts.sender))
                        if MY_distance_from_lowest_id(rts.sender) == 0:
                            CTS(PyAudioObj, BROADCAST_MODE_ID, rts.sender)
                        else:
                            carrier_sense_with_receive(PyAudioObj, ACK_WAIT_TIME, ERROR_TIME)
                    else:
                        CTS(PyAudioObj, MY_NODE_ID, rts.sender)
                    # print("Now waiting for the actual data")
                    is_Silence_data, data, collision = carrier_sense_with_receive(PyAudioObj, CTS_WAIT_TIME, ERROR_TIME)
                    if is_Silence_data or collision:
                        print("Couldn't hear the message :(")
                        continue
                    else:
                        data_obj = process_DARCTS(data, "DATA")
                        if data_obj.data:
                            print(f"We received the message successfully :) | received : ", data_obj.data)
                            output_stream.write(f"[RECVD]: {data_obj.data} {rts.sender} {time()}\n")
                            output_stream.flush()                                
                            data_obj.display_info()
                            print()
                            if rts.receiver == BROADCAST_MODE_ID:
                                print("Distance: ", MY_distance_from_lowest_id(rts.sender))
                                if MY_distance_from_lowest_id(rts.sender) == 0:
                                    ACK(PyAudioObj, BROADCAST_MODE_ID, rts.sender)
                                else:
                                    carrier_sense_with_receive(PyAudioObj, ACK_WAIT_TIME, ERROR_TIME)
                            else:
                                ACK(PyAudioObj, MY_NODE_ID, rts.sender)
                            # ___________done______________
                            continue
                        else:
                            print(f"We heard something but not properly | Received: {message}")
                            continue
                else:
                    print(f"We heard something but it wasn't a message for us | Received: {message}")
                    continue
                    
                    
                    
                    

# Main function
if __name__ == "__main__":
    PyAudioObj = pyaudio.PyAudio()

    # Start the thread to listen for Enter key and add messages to the queue
    listener_thread = threading.Thread(target=enter_listener, args=("messages.txt",), daemon=True)
    listener_thread.start()
    
    # Continuously process messages in the main thread
    process_messages(PyAudioObj)

    PyAudioObj.terminate()

#!/usr/bin/env python

import bchlib
import unittest
import os
import random
from bitarray import bitarray

def bitflip(data):
    bit = random.randint(0, len(data) - 1)
    data[bit] = not data[bit]


def get_crc(data):
    bch = bchlib.BCH(2, prim_poly=285)

    data_bytes = data.tobytes()
    ecc_bytes = bch.encode(data_bytes)

    ecc = bitarray()
    ecc.frombytes(ecc_bytes)

    return ecc

def add_crc(data):
    return data + get_crc(data)


def correct_data(packet,len_data):
    bch = bchlib.BCH(2, prim_poly=285)

    corrupted_data = bytearray(packet[:len_data].tobytes())
    corrupted_ecc = bytearray(packet[len_data:].tobytes())

    no_err = bch.decode(corrupted_data, corrupted_ecc)

    
    bch.correct(corrupted_data, corrupted_ecc)

    corrected_data = bitarray()
    corrected_data.frombytes(corrupted_data)
    
    corrected_ecc = bitarray()
    corrected_ecc.frombytes(corrupted_ecc)

    return corrected_data[:len_data], corrected_ecc




def test():
    bch = bchlib.BCH(2, prim_poly=285)
    
    bits = bch.n - bch.ecc_bits
    
    # Convert byte string to bitarray
    data = bitarray('11111111')
    
    ecc = get_crc(data)
    
    packet = data + ecc
    print(packet,":",data,"+",ecc)

    corrupted_packet = bitarray(packet)
    
    
    bitflip(corrupted_packet)
    bitflip(corrupted_packet)
    print(corrupted_packet)

    
    corrected_data, corrected_ecc = correct_data(corrupted_packet, len(data))

    corrected_packet = corrected_data + corrected_ecc

    print(corrected_packet , ":", corrected_data , "+", corrected_ecc)

if __name__ == '__main__':
    test()


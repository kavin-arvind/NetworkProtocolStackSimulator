from mac_header import *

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

print(meta_reduce_message("100010101010101010001111"))
print(meta_reduce_message("1000101010101010101010001111111111111111"))
print(meta_reduce_message(""))
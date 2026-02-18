
class Crc24:
    def __init__(self):
        # Generator polynomial for Mode S: x^24 + x^23 + x^22 + x^21 + x^20 + x^19 + x^18 + x^17 + x^16 + x^15 + x^14 + x^13 + x^12 + x^10 + x^3 + 1
        # Hex: 0xFFFA0480 (top bit implicit) -> 0xFFFA0480? No.
        # G(x) = 111111111111101000000100100000001 (binary)
        # Length is 33 bits.
        # The generator polynomial is:
        # 1 1111 1111 1111 1010 0000 0100 1000 0000
        # F    F    F    A    0    4    8    0
        self.GENERATOR = 0xFFFA0480

    def calculate(self, msg_bytes):
        """
        Calculates the 24-bit CRC (Parity/Address) for the given message bytes.
        Returns the 24-bit integer checksum.
        """
        # Mode S CRC is calculated over the data bits.
        # The remainder is the parity/address.
        
        # Convert bytes to a single large integer
        msg_int = int.from_bytes(msg_bytes, byteorder='big')
        
        # We need to append 24 zero bits for the calculation
        # But wait, Mode S messages include the 24-bit parity field at the end.
        # If we are encoding, we put the ICAO address or 0s there and then XOR with the calculated CRC?
        # Standard approach:
        # 1. Construct the first 88 bits (for 112-bit msg) or 32 bits (for 56-bit msg)
        # 2. Append 24 zeros.
        # 3. Calculate CRC.
        # 4. XOR with ICAO address (if standard DF17/18, parity is just the ICAO address sometimes, or Interrogator ID)
        # For DF17 (Extended Squitter), the Parity Interrogator Identifier (PI) field contains the 24-bit CRC.
        # AND the parity is overlaid on the address? No, DF17 PI IS the CRC xor'ed with 0 (because II=0 for broadcast).
        
        # Actually for DF17:
        # The 24 bits of parity are calculated on the first 88 bits.
        # Result is XORed with the Interrogator ID (0 for broadcast).
        # So for DF17, it's just the CRC of the 88 bits.
        
        # Let's perform bitwise division.
        # Total bits = len(msg_bytes) * 8
        # We assume msg_bytes contains the 11 byte (88 bits) payload for DF17.
        
        data = msg_int << 24 # Append 24 zeros
        num_bits = (len(msg_bytes) * 8) + 24
        
        # Polynomial division
        for i in range(num_bits - 24):
            # Check if top bit is 1
            if (data >> (num_bits - 1 - i)) & 1:
                data ^= (self.GENERATOR << (num_bits - 24 - 1 - i))
        
        return data & 0xFFFFFF

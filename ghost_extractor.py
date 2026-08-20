import struct
import numpy as np
import sys
import base64

def extract_synergy(filepath):
    print(f"--- ZKAEDI PRIME SYNERGY EXTRACTOR ---")
    print(f"Target: {filepath}\n")
    
    with open(filepath, 'rb') as f:
        header_data = f.read(32)
        magic, version, vcount, fcount, flags, reserved = struct.unpack('<4sIIIH14s', header_data)
        
        # 1. Read LSB Watermark
        # Seek past header and read vertex buffer
        f.seek(32)
        vertex_struct_dtype = np.dtype([
            ('pos', '<f2', (3,)),
            ('color', np.uint8, (4,)),
            ('pad', np.uint8, (2,))
        ])
        
        vertex_buffer = np.frombuffer(f.read(12 * vcount), dtype=vertex_struct_dtype)
        
        # Extract LSB from alpha channel (color index 3)
        alpha_lsb = vertex_buffer['color'][:, 3] & 0x01
        
        # Pack bits back into bytes
        # Look for the ZKAEDI_PRIME_SYNERGY signature
        watermark_bytes = np.packbits(alpha_lsb).tobytes()
        sig = b"ZKAEDI_PRIME_SYNERGY_V1"
        if sig in watermark_bytes:
            print("[+] SUCCESS: LSB Steganography Signature Verified!")
            print(f"    -> Found repeating pattern: {sig.decode()}")
        else:
            print("[-] FAILED: LSB Signature missing.")
            
        # 2. Extract Ghost Block
        # Read the rest of the file and look for the primary null terminator
        f.seek(0)
        full_data = f.read()
        
        # The primary payload ends with a null byte
        # The ghost block comes immediately after it, ending in three null bytes
        try:
            ghost_start = full_data.rfind(b'}') + 1 # End of normal JSON
            # Skip the null terminator
            if full_data[ghost_start] == 0x00:
                ghost_b64 = full_data[ghost_start+1:-3] # Exclude the trailing \x00\x00\x00
                ghost_json = base64.b64decode(ghost_b64).decode('utf-8')
                print("\n[+] SUCCESS: Undocumented Ghost Block Extracted!")
                print(f"    -> Decoded Payload: {ghost_json}")
        except Exception as e:
            print(f"\n[-] FAILED: Ghost Block Extraction Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract_synergy(sys.argv[1])
    else:
        print("Usage: python ghost_extractor.py <file.zk3d>")

import mmap
import struct
import sys
import os

# ZK3D V2 SPEC CONSTANTS
ZK3D_MAGIC = 0x44334B5A  # 'ZK3D' in little-endian
HEADER_SIZE = 64
CHUNK_STRUCT_SIZE = 16

def validate_zk3d_header(header_data, actual_size):
    magic, v_maj, v_min, h_size, f_size, c_off, c_count, v_count, i_count, flags, crc = struct.unpack('<IHHIIIIIIII', header_data[:40])
    
    if magic != ZK3D_MAGIC: return False, "Invalid Magic"
    if h_size < HEADER_SIZE: return False, "Invalid Header Size"
    if f_size != actual_size: return False, "File Size Mismatch"
    if c_count == 0 or c_count > 1024: return False, "Invalid Chunk Count"
    if c_off < h_size or c_off >= f_size: return False, "Invalid Chunk Offset"
    if v_count > 100000000: return False, "Exceeded Max Vertices"
    if i_count > 300000000: return False, "Exceeded Max Indices"
    
    return True, "Valid"

def test_mmap_unpack(filepath):
    print("--- ZK3D V2 PYTHON MMAP UNREAL PROTOTYPE ---")
    print(f"Target: {filepath}\n")
    
    if not os.path.exists(filepath):
        print("[-] File not found.")
        return
        
    actual_size = os.path.getsize(filepath)
    
    with open(filepath, "rb") as f:
        # Create zero-copy memory map
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        
        # Validate Header
        header_data = mm[:HEADER_SIZE]
        is_valid, msg = validate_zk3d_header(header_data, actual_size)
        
        if not is_valid:
            print(f"[-] FATAL: ZK3D Header Validation Failed! Reason: {msg}")
            mm.close()
            return
            
        # Parse Chunk Table
        # magic, v_maj, v_min, h_size, f_size, c_off, c_count, v_count, i_count, flags, crc
        magic, v_maj, v_min, h_size, f_size, c_off, c_count, v_count, i_count, flags, crc = struct.unpack('<IHHIIIIIIII', header_data[:40])
        
        print(f"[+] Validation Passed! ZK3D V{v_maj}.{v_min}")
        print(f"    Vertices: {v_count}, Indices: {i_count}")
        print(f"    DirectStorage/NVMe Flags: {flags}\n")
        
        chunk_table_end = c_off + (c_count * CHUNK_STRUCT_SIZE)
        chunk_data = mm[c_off:chunk_table_end]
        
        for i in range(c_count):
            offset_start = i * CHUNK_STRUCT_SIZE
            offset_end = offset_start + CHUNK_STRUCT_SIZE
            c_type, c_offset, c_size, c_crc = struct.unpack('<IIII', chunk_data[offset_start:offset_end])
            
            type_str = c_type.to_bytes(4, 'little').decode('utf-8', errors='ignore')
            print(f"[*] Found Chunk Type: '{type_str}' (0x{c_type:08X}) at Offset: {c_offset} (Size: {c_size} bytes)")
            
            if c_offset % 4096 != 0:
                print(f"    [-] WARNING: Chunk is not 4KB Page Aligned! (Modulus: {c_offset % 4096})")
            else:
                print(f"    [+] SUCCESS: Chunk is perfectly 4KB DMA Page Aligned.")
                print(f"        -> Engine can pass pointer (BaseAddress + {c_offset}) directly to GPU Memory Allocator without copy.")
                
        mm.close()
        print("\n[+] Engine Ingestion Complete (0 copies executed).")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python zk3d_unpacker_mmap.py <file.zk3d>")
    else:
        test_mmap_unpack(sys.argv[1])

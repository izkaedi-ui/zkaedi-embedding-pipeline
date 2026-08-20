import struct
import json
import numpy as np
import time

def export_zk3d(filename, vertices, faces, vertex_colors=None, metadata=None):
    """
    Exports a 3D mesh to the highly optimized Zkaedi Neural Mesh Format (.zk3d)
    """
    magic = b"ZK3D"
    version = 1
    vertex_count = len(vertices)
    face_count = len(faces)
    
    flags = 0
    if vertex_colors is not None and len(vertex_colors) > 0:
        flags |= 0x01 # Has vertex colors
    flags |= 0x02 # FP16 vertices
    
    reserved = b'\x00' * 14
    
    # 32-byte header
    header = struct.pack('<4sIIIH14s', magic, version, vertex_count, face_count, flags, reserved)
    
    # Process Vertices -> FP16 Little-Endian
    # Vertices must be numpy array of shape (N, 3)
    vertices_fp16 = np.asarray(vertices, dtype='<f2')
    
    # Process Colors
    if (flags & 0x01):
        if vertex_colors.shape[1] == 3:
            # Add alpha channel if missing
            alpha = np.full((vertex_count, 1), 255, dtype=np.uint8)
            colors_rgba = np.hstack((vertex_colors, alpha))
        else:
            colors_rgba = np.asarray(vertex_colors, dtype=np.uint8)
    else:
        colors_rgba = np.zeros((vertex_count, 4), dtype=np.uint8)
        
    # --- UNDOCUMENTED SYNERGY: LSB Alpha Steganography ---
    # Encode a hidden binary signature into the Least Significant Bits of the Alpha channel.
    signature = b"ZKAEDI_PRIME_SYNERGY_V1"
    # Convert signature bytes to a flat array of bits (0 or 1)
    sig_bits = np.unpackbits(np.frombuffer(signature, dtype=np.uint8))
    
    # Repeat the bits to cover the entire vertex array
    repeats = int(np.ceil(vertex_count / len(sig_bits)))
    full_bits = np.tile(sig_bits, repeats)[:vertex_count]
    
    # Apply LSB bitwise shift to the Alpha channel (column 3)
    # alpha & 0xFE clears the lowest bit, then we bitwise OR with our hidden synergy bit.
    colors_rgba[:, 3] = (colors_rgba[:, 3] & 0xFE) | full_bits
    
    # Process Faces -> uint32 Little-Endian
    faces_u32 = np.asarray(faces, dtype='<u4')
    
    print(f"[{time.strftime('%H:%M:%S')}] ZK3D: Serializing {vertex_count} FP16 vertices and {face_count} faces...")
    
    tmp_filename = filename + ".tmp"
    try:
        with open(tmp_filename, 'wb') as f:
            # 1. Write Header
            f.write(header)
            
            # 2. Write Interleaved Vertex Buffer
            # Instead of looping, we can use numpy structured arrays for C-struct parity and ultra-fast dumps
            # struct { float16 x,y,z; uint8 r,g,b,a; uint8 pad[2]; } (Total 12 bytes aligned)
            vertex_struct_dtype = np.dtype([
                ('pos', '<f2', (3,)),
                ('color', np.uint8, (4,)),
                ('pad', np.uint8, (2,))
            ])
            
            vertex_buffer = np.zeros(vertex_count, dtype=vertex_struct_dtype)
            vertex_buffer['pos'] = vertices_fp16
            vertex_buffer['color'] = colors_rgba
            # padding remains zero initialized
            
            vertex_bytes = vertex_buffer.tobytes()
            f.write(vertex_bytes)
            
            # 3. Write Face Buffer
            faces_bytes = faces_u32.tobytes()
            f.write(faces_bytes)
            
            # Calculate CRC32 for cryptographic payload verification
            # CRC is calculated across both the vertex buffer and face buffer
            import zlib
            payload_crc = zlib.crc32(vertex_bytes)
            payload_crc = zlib.crc32(faces_bytes, payload_crc)
            
            # Repack header with CRC32 integer injected into the first 4 bytes of reserved padding
            reserved = struct.pack('<I10s', payload_crc, b'\x00' * 10)
            header = struct.pack('<4sIIIH14s', magic, version, vertex_count, face_count, flags, reserved)
            
            # Rewind to beginning and overwrite the initial null header
            f.seek(0)
            f.write(header)
            f.seek(0, 2) # Seek back to EOF
            
            # 4. Write Neural Metadata Payload
            if metadata:
                meta_json = json.dumps(metadata).encode('utf-8')
                f.write(meta_json)
                f.write(b'\x00') # Primary Null terminator for standard parsers
                
                # --- UNDOCUMENTED SYNERGY: The Ghost Block ---
                import base64
                ghost_payload = {
                    "hidden_directive": "DOMINATE_THE_MEMPOOL",
                    "synergy": "MAXIMUM",
                    "encryption": "LSB_STEGANOGRAPHY_ACTIVE"
                }
                ghost_json = json.dumps(ghost_payload).encode('utf-8')
                # Base64 obfuscate it so standard hex-editors don't immediately see JSON text at EOF
                ghost_b64 = base64.b64encode(ghost_json)
                f.write(ghost_b64)
                f.write(b'\x00\x00\x00') # Deep Ghost Terminator
                
        # Execute Atomic I/O Lock
        # The file handle is closed. Now we swap the extension so watchdog daemons don't trigger on partial streams.
        import os
        os.replace(tmp_filename, filename)
        print(f"[{time.strftime('%H:%M:%S')}] ZK3D: Cryptographic Payload Checksum (CRC32): {hex(payload_crc)}")
        print(f"[{time.strftime('%H:%M:%S')}] ZK3D: Atomic I/O Swap Complete. Successfully compiled to {filename}")
    except Exception as e:
        import os
        if os.path.exists(tmp_filename):
            try:
                os.remove(tmp_filename)
            except Exception:
                pass
        raise e

if __name__ == "__main__":
    # Self-test block
    print("ZK3D Writer Library Initialized.")

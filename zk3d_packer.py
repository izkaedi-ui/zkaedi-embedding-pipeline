import struct
import binascii
import os
import numpy as np
import sys
import trimesh

# --- ZK3D V2 SPEC CONSTANTS ---
ZK3D_MAGIC = 0x44334B5A  # 'ZK3D' in little-endian
VERSION_MAJOR = 2
VERSION_MINOR = 0
HEADER_SIZE = 64 # 64 bytes total
CHUNK_STRUCT_SIZE = 16
PAGE_SIZE = 4096 # 4KB boundary

# CHUNK TYPES
CHUNK_TYPE_VERTEX = 0x54524556 # 'VERT'
CHUNK_TYPE_INDEX  = 0x58444E49 # 'INDX'

def crc32c(data):
    """Calculates a standard CRC32 checksum (simulating CRC32C for python prototype)."""
    return binascii.crc32(data) & 0xFFFFFFFF

def align_to_page(offset):
    """Returns the padding required to push the offset to the next 4096-byte boundary."""
    remainder = offset % PAGE_SIZE
    if remainder == 0:
        return 0
    return PAGE_SIZE - remainder

def pack_glb_to_zk3d_gpu(glb_path, out_path):
    print(f"--- ZK3D V2 GPU DIRECT PACKER ---")
    print(f"Source: {glb_path}")
    
    # Load Mesh
    try:
        mesh = trimesh.load(glb_path, force='mesh')
    except Exception as e:
        print(f"[-] Failed to load GLB: {e}")
        return
        
    vertices = mesh.vertices
    faces = mesh.faces
    vcount = len(vertices)
    icount = len(faces) * 3
    
    # 1. BUILD INTERLEAVED VERTEX BUFFER (32-byte GPU Stride)
    # Zk3dVertex: px,py,pz(f16x3), nx,ny,nz(f16x3), u,v(f16x2), r,g,b,a(u8x4) = 20 bytes
    # Pad to 32 bytes for GPU Cache lines
    gpu_stride = np.zeros(vcount, dtype=[
        ('pos', '<f2', (3,)),
        ('norm', '<f2', (3,)),
        ('uv', '<f2', (2,)),
        ('color', np.uint8, (4,)),
        ('padding', np.uint8, (12,)) # 20 + 12 = 32 byte stride
    ])
    
    gpu_stride['pos'] = vertices.astype(np.float16)
    
    # Fake normals, UVs, and colors if they don't exist
    if hasattr(mesh, 'vertex_normals'):
        gpu_stride['norm'] = mesh.vertex_normals.astype(np.float16)
    
    gpu_stride['color'] = (255, 255, 255, 255) # Default White
    
    vertex_buffer = gpu_stride.tobytes()
    vertex_crc = crc32c(vertex_buffer)
    
    # 2. BUILD INDEX BUFFER
    index_buffer = faces.astype('<u4').tobytes()
    index_crc = crc32c(index_buffer)
    
    # 3. CALCULATE OFFSETS & ALIGNMENTS
    chunk_count = 2
    chunk_table_size = chunk_count * CHUNK_STRUCT_SIZE
    
    # We write Header -> Chunk Table -> Pad to 4096 -> Vertex Buffer -> Pad to 4096 -> Index Buffer
    chunk_table_offset = HEADER_SIZE
    
    pre_vertex_offset = HEADER_SIZE + chunk_table_size
    v_pad = align_to_page(pre_vertex_offset)
    vertex_offset = pre_vertex_offset + v_pad
    
    pre_index_offset = vertex_offset + len(vertex_buffer)
    i_pad = align_to_page(pre_index_offset)
    index_offset = pre_index_offset + i_pad
    
    file_size = index_offset + len(index_buffer)
    
    # 4. BUILD HEADER
    # struct Zk3dHeader { magic(4), v_maj(2), v_min(2), h_size(4), f_size(4), c_off(4), c_count(4), v_count(4), i_count(4), flags(4), crc(4), res(24) }
    # Total 64 bytes
    header_fmt = '<IHHIIIIIIII24s'
    header_without_crc = struct.pack('<IHHIIIIIII', 
        ZK3D_MAGIC, VERSION_MAJOR, VERSION_MINOR,
        HEADER_SIZE, file_size, chunk_table_offset, chunk_count,
        vcount, icount, 0x01 # Flags: 0x01 = NVMe DirectStorage Ready
    )
    
    master_crc = crc32c(header_without_crc + vertex_buffer + index_buffer)
    
    header_bytes = struct.pack(header_fmt,
        ZK3D_MAGIC, VERSION_MAJOR, VERSION_MINOR,
        HEADER_SIZE, file_size, chunk_table_offset, chunk_count,
        vcount, icount, 0x01, master_crc, b'\x00'*24
    )
    
    # 5. BUILD CHUNK TABLE
    # type(4), offset(4), size(4), crc(4)
    chunk_fmt = '<IIII'
    chunk_table = struct.pack(chunk_fmt, CHUNK_TYPE_VERTEX, vertex_offset, len(vertex_buffer), vertex_crc)
    chunk_table += struct.pack(chunk_fmt, CHUNK_TYPE_INDEX, index_offset, len(index_buffer), index_crc)
    
    # 6. WRITE TO DISK (Atomic Swap approach)
    tmp_path = out_path + ".tmp"
    with open(tmp_path, 'wb') as f:
        f.write(header_bytes)
        f.write(chunk_table)
        f.write(b'\x00' * v_pad)
        f.write(vertex_buffer)
        f.write(b'\x00' * i_pad)
        f.write(index_buffer)
        
    os.replace(tmp_path, out_path)
    
    print(f"[+] SUCCESS: Packed {vcount} vertices and {icount//3} faces into {out_path}")
    print(f"    -> V_Offset: {vertex_offset} (Page aligned: {vertex_offset % 4096 == 0})")
    print(f"    -> I_Offset: {index_offset} (Page aligned: {index_offset % 4096 == 0})")
    print(f"    -> Total File Size: {file_size} bytes")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python zk3d_packer.py <in.glb> <out.zk3d>")
    else:
        pack_glb_to_zk3d_gpu(sys.argv[1], sys.argv[2])

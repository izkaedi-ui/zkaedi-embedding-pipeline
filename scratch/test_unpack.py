import numpy as np

class AudioLoadResult(np.ndarray):
    def __new__(cls, input_array, sample_rate):
        obj = np.asarray(input_array).view(cls)
        obj.sample_rate = sample_rate
        return obj

    def __array_finalize__(self, obj):
        if obj is None: return
        self.sample_rate = getattr(obj, 'sample_rate', 22050)

    def __iter__(self):
        yield self
        yield self.sample_rate

# Create an AudioLoadResult
arr = np.array([1.0, 2.0, 3.0])
result = AudioLoadResult(arr, 22050)

print("isinstance ndarray:", isinstance(result, np.ndarray))
print("len:", len(result))

# Try unpacking
audio, sr = result
print("unpacked audio:", audio, type(audio))
print("unpacked sr:", sr, type(sr))

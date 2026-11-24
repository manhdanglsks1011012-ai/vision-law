"""Use real filesystem birth time, never Linux ctime as creation time."""
import ctypes,struct,os

def birth_time(path):
    try:
        st=path.stat()
        if hasattr(st,'st_birthtime'):return st.st_birthtime
        libc=ctypes.CDLL(None,use_errno=True);buffer=ctypes.create_string_buffer(256)
        if libc.statx(-100,os.fsencode(path),0x100,0x800,buffer)==0:
            if struct.unpack_from('I',buffer.raw,0)[0]&0x800:
                seconds,nano=struct.unpack_from('qI',buffer.raw,80);return seconds+nano/1e9
    except (OSError,AttributeError):pass
    return None

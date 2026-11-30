"""Run the editable app against the single daily-use profile and vaults."""
import os

def main():
    # Source use must not silently clone or reopen the retired TEST vaults.
    os.environ.pop('VISION_LAW_TEST_ROOT',None)
    os.environ.pop('VISION_LAW_DESKTOP_XDG',None)
    from app import main as run
    run()

if __name__=='__main__':main()

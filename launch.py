"""Frozen builds run the release; source checkouts run an isolated test profile."""
import sys
if getattr(sys,'frozen',False):
    from app import main
    main()
else:
    import runpy
    runpy.run_module('launch_test',run_name='__main__')

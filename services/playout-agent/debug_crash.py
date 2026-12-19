import traceback
import sys
import os

# Redirect stderr to a file so we can see the traceback
with open('crash_debug.txt', 'w') as f:
    try:
        # Import and run the main app
        import main_qml
        main_qml.main()
    except Exception as e:
        f.write("Caught exception:\n")
        f.write(traceback.format_exc())
        print("Crash caught! See crash_debug.txt")
    except SystemExit as e:
        f.write(f"SystemExit: {e}\n")
        if e.code != 0:
            f.write(traceback.format_exc())


import subprocess, sys, os
root = os.path.dirname(os.path.abspath(__file__))
py = sys.executable
subprocess.run([py, os.path.join(root, "build_encodings.py")])
subprocess.run([py, os.path.join(root, "recognize_and_mark.py")])

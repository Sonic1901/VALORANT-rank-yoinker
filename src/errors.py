import socket
import os.path
import time
import os

class Error:
    def __init__(self, log, acc_manager):
        self.log = log
        self.acc_manager = acc_manager

    def PortError(self, port):
        # Called only after every candidate port failed to bind, so report it
        # instead of re-binding (which used to raise and crash the backend).
        print(f"""vRY could not open a local port for its window (tried {port} and the ports after it).
        - Another program may be using these ports, or Windows may have reserved them.
        - Restart your computer, then start vRY again.
        - If that doesn't work, change "port" in config.json to a number like 23456.
        - If all the above mentioned steps do not work, please join the support server!
        """)
        self.log(f"Could not bind a websocket port starting from {port}")

    def LockfileError(self, path, ignoreLockfile=False):
        #ignoring lockfile is for when lockfile exists but it's not really valid, (local endpoints are not initialized yet)
        if os.path.exists(path) and ignoreLockfile == False:
            return True
        else:
            self.log("Lockfile does not exist, VALORANT is not open")
            self.acc_manager.start_valorant()
            
            while not os.path.exists(path):
                time.sleep(1)
            os.system('cls')
            return True

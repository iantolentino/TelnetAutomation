
# file: telnet_probe.py
import telnetlib, time

HOST = "10.129.14.1"
PORT = 23
TIMEOUT = 10

tn = telnetlib.Telnet(HOST, PORT, TIMEOUT)

# Send a couple of CRLFs to wake banners
tn.write(b"\r\n")
time.sleep(0.5)
print("--- AFTER WAKE ---")
print(tn.read_very_eager())

# Try to read for a few seconds to capture prompts/banners
end = time.time() + 8
while time.time() < end:
    chunk = tn.read_very_eager()
    if chunk:
        print(chunk)
    else:
        time.sleep(0.2)
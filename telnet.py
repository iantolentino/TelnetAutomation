import asyncio
import re
import time
from pathlib import Path
from datetime import datetime

import telnetlib3
from PIL import Image, ImageDraw, ImageFont

# =========================
# BASE PATH
# =========================
BASE_DIR = Path(__file__).resolve().parent

# =========================
# CONFIGURATION
# =========================
CONFIG = {
    "gateway_ip": "10.129.14.1",
    "username": "admin",
    "password": "n@n0x0604",

    "devices_file": BASE_DIR / "devices.txt",
    "command": "show interface status",

    "output_dir": BASE_DIR / "output",
    "img_dir": BASE_DIR / "img",

    "telnet_port": 23,
    "connect_timeout": 20,
    "op_timeout": 45,
    "idle_drain": 1.2,
}

RESTART_EVERY = 5  # ✅ restart gateway session every 5 devices

PROMPT_REGEX = re.compile(r"[>#]|\)\#|\)\>")

# =========================
# DIRECTORIES
# =========================
def ensure_dirs():
    CONFIG["output_dir"].mkdir(parents=True, exist_ok=True)
    CONFIG["img_dir"].mkdir(parents=True, exist_ok=True)

# =========================
# TELNET SESSION
# =========================
class TelnetSession:
    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer

    async def send(self, cmd=""):
        self.writer.write(cmd + "\n")
        await self.writer.drain()

    async def read(self, timeout=1):
        try:
            return await asyncio.wait_for(self.reader.read(4096), timeout)
        except asyncio.TimeoutError:
            return ""

    async def wait_for_prompt(self, timeout=20):
        end = time.time() + timeout
        buf = ""
        while time.time() < end:
            data = await self.read()
            if data:
                buf += data
                if PROMPT_REGEX.search(buf):
                    return True
        return False

    async def login_fresh(self, username, password, timeout=30):
        buf = ""
        end = time.time() + timeout

        # wake terminal
        for _ in range(3):
            await self.send("")
            await asyncio.sleep(0.3)

        while time.time() < end:
            data = await self.read()
            if not data:
                continue

            buf += data
            low = buf.lower()

            if "press" in low and "enter" in low:
                await self.send("")
                buf = ""
                continue

            if "username" in low or "login:" in low:
                await self.send(username)
                buf = ""
                continue

            if "password" in low:
                await self.send(password)
                buf = ""
                continue

            if PROMPT_REGEX.search(buf):
                return True

        return False

    async def disable_paging(self):
        await self.send("terminal length 0")
        await self.wait_for_prompt()

    async def run_command_full(self, cmd):
        await self.send(cmd)

        buf = ""
        seen_prompt = False
        idle_start = None
        end = time.time() + CONFIG["op_timeout"]

        while time.time() < end:
            data = await self.read()
            if data:
                buf += data
                if PROMPT_REGEX.search(buf):
                    seen_prompt = True
                    idle_start = time.time()
            else:
                if seen_prompt and idle_start:
                    if time.time() - idle_start >= CONFIG["idle_drain"]:
                        break

        return buf

    async def exit_to_gateway(self):
        await self.send("exit")
        await self.wait_for_prompt()

# =========================
# IMAGE
# =========================
def text_to_image(text, out):
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    lines = text.replace("\r\n", "\n").splitlines()
    dummy = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(dummy)

    widths = [draw.textbbox((0, 0), l, font=font)[2] for l in lines]
    width = max(widths + [400]) + 40
    height = len(lines) * 18 + 40

    img = Image.new("RGB", (width, height), "#0b0f1a")
    draw = ImageDraw.Draw(img)

    y = 20
    for l in lines:
        draw.text((20, y), l, font=font, fill="#e6e9ef")
        y += 18

    img.save(out)

# =========================
# CONNECT GATEWAY (SAFE)
# =========================
async def connect_gateway():
    reader, writer = await telnetlib3.open_connection(
        CONFIG["gateway_ip"],
        CONFIG["telnet_port"],
        connect_maxwait=CONFIG["connect_timeout"],
    )

    session = TelnetSession(reader, writer)

    # ✅ allow gateway VTY to stabilize
    await asyncio.sleep(2.0)

    # ✅ wake terminal explicitly
    for _ in range(3):
        await session.send("")
        await asyncio.sleep(0.3)

    if not await session.login_fresh(CONFIG["username"], CONFIG["password"]):
        raise RuntimeError("Gateway login failed")

    await session.disable_paging()
    return session, writer

# =========================
# MAIN
# =========================
async def main():
    ensure_dirs()

    devices = [
        d.strip()
        for d in CONFIG["devices_file"].read_text().splitlines()
        if d.strip() and not d.startswith("#")
    ]

    completed_devices = set()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    session, writer = await connect_gateway()

    for idx, ip in enumerate(devices, 1):
        if ip in completed_devices:
            continue

        # ✅ preventive restart every 5 completed devices
        if completed_devices and len(completed_devices) % RESTART_EVERY == 0:
            writer.close()
            await asyncio.sleep(2.5)
            session, writer = await connect_gateway()

        print(f"[{idx}/{len(devices)}] telnet {ip}")

        await session.send(f"telnet {ip}")

        if not await session.login_fresh(CONFIG["username"], CONFIG["password"]):
            print(f"[!] Device login failed on {ip}, restarting gateway")
            writer.close()
            await asyncio.sleep(2.5)
            session, writer = await connect_gateway()
            continue  # ✅ do NOT retry device

        await session.disable_paging()

        raw = await session.run_command_full(CONFIG["command"])
        clean = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw)

        content = (
            f"Device: {ip}\n"
            f"Command: {CONFIG['command']}\n"
            f"Time: {datetime.now()}\n"
            + "-" * 60 + "\n"
            + clean
        )

        out_img = CONFIG["img_dir"] / f"{ip.replace('.', '_')}_{timestamp}.png"
        text_to_image(content, out_img)

        completed_devices.add(ip)
        print(f"[✓] Saved {out_img.name}")

        await session.exit_to_gateway()

    writer.close()
    print(f"[✓] DONE — {len(completed_devices)} devices captured successfully")

# =========================
# ENTRY
# =========================
if __name__ == "__main__":
    asyncio.run(main())

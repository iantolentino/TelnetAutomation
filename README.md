## Telnet Interface Automated Monitor

This Python-based utility automates the process of connecting to multiple network devices through a central gateway. It executes status commands, captures terminal output, and renders the results into high-contrast images for professional documentation and quick visual audits currently use at Nanox Philippines Inc.

---

## Key Functionalities

* **Gateway-Relay Connectivity:** Connects to a primary gateway and initiates secondary Telnet sessions to edge devices.
* **Automated Session Management:** Features a session-recycling mechanism that restarts the gateway connection every five devices to prevent VTY (Virtual Teletype) exhaustion or session hang.
* **Intelligent Prompt Detection:** Uses regex-based matching to navigate login prompts, "Press Enter" screens, and command line interfaces.
* **Terminal Output Cleaning:** Automatically strips ANSI escape codes and paging artifacts to ensure clean data capture.
* **Text-to-Image Rendering:** Converts terminal logs into professional dark-mode PNG images, providing a tamper-proof visual record of interface statuses.

---

## Technical Specifications

### Core Dependencies
* **Python 3.8+**
* `telnetlib3`: For asynchronous Telnet communication.
* `Pillow (PIL)`: For image generation and text rendering.
* `asyncio`: For non-blocking I/O operations.

### Directory Structure
* `output/`: Stores raw captured text data.
* `img/`: Stores the generated PNG status reports.
* `devices.txt`: A plain text file containing the list of target device IP addresses.

---

## Configuration

Settings are managed via the `CONFIG` dictionary within the script.

| Parameter | Description |
| :--- | :--- |
| `gateway_ip` | The IP address of the jump host or gateway. |
| `username / password` | Authentication credentials for the gateway and devices. |
| `command` | The specific command to execute (default: `show interface status`). |
| `RESTART_EVERY` | Frequency of gateway session resets to ensure stability. |
| `idle_drain` | Seconds to wait for data silence before assuming command completion. |

---

## Usage Guide

### For Users
1.  Ensure you have a `devices.txt` file in the same directory as the script.
2.  List target IPs in `devices.txt`, one per line. Lines starting with `#` will be ignored.
3.  Run the script: `python telnet.py`.
4.  Check the `img/` folder for timestamped visual reports of your network status.

### For Developers
* **Extending Commands:** Modify the `run_command_full` logic if your devices use non-standard paging or multi-step confirmation prompts.
* **Font Customization:** The script attempts to use `DejaVuSansMono.ttf` for a professional "terminal" look; it falls back to a default system font if unavailable.
* **Error Handling:** The `connect_gateway` function includes stability delays to allow remote VTY interfaces to stabilize before sending credentials.

---

## Security and Best Practices

* **Credential Handling:** This script currently stores credentials in plain text within the configuration. For production environments, it is recommended to integrate environment variables or a secret manager.
* **Administrator Privileges:** Some optimization or system commands may require elevated permissions on the gateway or target hardware.
* **Network Integrity:** Ensure the execution environment has stable routing to the `gateway_ip` to prevent `asyncio.TimeoutError` during batch processing.


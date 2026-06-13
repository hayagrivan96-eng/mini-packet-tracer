# 🌐 Mini Packet Tracer

A lightweight, educational network simulation and topology design tool built entirely with **Python** and **Tkinter** — inspired by Cisco Packet Tracer.

---

## 🚀 Quick Start

```bash
cd minipackettracer
python main.py
```

**No external dependencies required** — uses only Python standard library.

---

## 📁 Project Structure

```
minipackettracer/
│
├── main.py                    # Entry point
│
├── models/
│   ├── device.py              # Device data model (all network device types)
│   ├── connection.py          # Connection/link model
│   └── packet.py              # Packet model for simulation
│
├── simulation/
│   ├── engine.py              # Packet animation engine (BFS + canvas dots)
│   └── routing.py             # BFS routing, traceroute, validation
│
├── storage/
│   └── json_manager.py        # .ptjson project save/load + JSON export
│
├── ui/
│   ├── app.py                 # Main application window (ties everything together)
│   ├── workspace.py           # Scrollable canvas workspace (device drawing + interaction)
│   ├── palette.py             # Left device palette with mini icons
│   ├── property_panel.py      # Right properties panel (tabs + event log + stats)
│   └── toolbar.py             # Top toolbar with action buttons
│
└── utils/
    ├── theme.py               # Color palette, fonts, size constants
    ├── validators.py          # IP address and subnet validation
    └── helpers.py             # Geometry utils, ID generation, interface templates
```

---

## ✨ Features

### 🖌 Design Mode
| Feature | Description |
|---|---|
| **Device Palette** | 12 device types: Router, Switch, Hub, Firewall, AP, PC, Laptop, Server, Printer, IP Phone, Cloud, ISP Router |
| **Place Devices** | Click a device in the palette → click canvas to place |
| **Cable Types** | 5 cable types: Copper Straight-Through, Crossover, Fiber, Serial, Wireless |
| **Connect Devices** | Click cable type → click source → click destination |
| **Move Devices** | Drag and drop — connections update automatically |
| **Snap to Grid** | Snaps device positions to 20px grid (toggle via Edit menu) |
| **Delete** | Select device, press Delete — confirms before removing connections |
| **Rename** | Right-click → Rename |
| **Zoom** | Ctrl+Scroll or toolbar buttons — supports 30%–300% |

### 🖥 Device Configuration
- Double-click any device to open IP configuration dialog
- Set: Hostname, IP Address, Subnet Mask, Default Gateway, DNS Server, Notes
- Also accessible via the **Network** tab in the right panel

### 📡 Simulation Mode
| Feature | Description |
|---|---|
| **Click-to-Ping** | Click source → click destination → animated ICMP packet travels the path |
| **Send Ping Dialog** | Simulation menu → Send Ping (select source/destination from dropdowns) |
| **Traceroute** | Simulation menu → Trace Route (shows all hops) |
| **BFS Routing** | Finds shortest path through the connection graph |
| **Animated Packets** | Red dot animates along the path in real-time |

### 🔍 Analysis Tools
- **Topology Validation** — checks duplicate IPs, unconnected devices
- **Network Scan** — lists adjacency for all devices
- **Duplicate IP Check** — highlights conflicting IP assignments
- **Search** — live search by device name, type, or IP (highlights on canvas)

### 💾 Project Management
- **Save** as `.ptjson` (JSON format, human-readable)
- **Open** saved projects
- **Export** JSON topology summary report
- Unsaved changes tracking with title bar indicator (`*`)

### 📊 Statistics & Logging
- Live stats panel: devices by type, connections count
- Event log with color-coded severity (info, success, warning, error)
- Bottom status bar: mode, selected device, device count, zoom %

---

## 🗂 Device Types

| Category | Devices |
|---|---|
| **Network** | Router, Switch, Hub, Firewall, Access Point |
| **End Devices** | PC, Laptop, Server, Printer, IP Phone |
| **WAN** | Cloud, ISP Router |

## 🔌 Cable Types

| Cable | Use Case |
|---|---|
| Copper Straight-Through | Switch→PC, Switch→Router |
| Copper Cross-Over | Switch→Switch, PC→PC |
| Fiber Optic | Long-distance backbone |
| Serial | WAN/ISP connections |
| Wireless | AP to client (dashed line) |

---

## ⌨ Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+N` | New Project |
| `Ctrl+O` | Open Project |
| `Ctrl+S` | Save Project |
| `Delete` | Delete Selected Device |
| `Escape` | Cancel / Deselect All |
| `Ctrl++` | Zoom In |
| `Ctrl+-` | Zoom Out |
| `Double-Click` | Open Device Config Dialog |
| `Right-Click` | Context Menu (rename, delete, connect) |
| `Ctrl+Scroll` | Zoom Canvas |

---

## 📋 Sample Workflow

1. **Start** → Launch `python main.py`
2. **Place Router** → Click "Router" in palette → Click canvas
3. **Place Switch** → Click "Switch" → Click canvas
4. **Place 2 PCs** → Click "PC" → Click twice on canvas
5. **Connect** → Click "Copper Straight-Through" → Click Switch → Click Router
6. **Configure** → Double-click Router → Set IP: `192.168.1.1 / 255.255.255.0`
7. **Simulate** → Click "Simulate" button → Click Router → Click PC
8. **Watch** the ICMP packet animate along the path!

---

## 📝 License

MIT — free to use and modify.

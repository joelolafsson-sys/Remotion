# Remotion
### Animations í síma — Remote Desktop Setup

This repository contains scripts to enable remote desktop access to your Linux machine over **RDP** (primary) or **VNC** (fallback), secured through an SSH tunnel.

---

## Quick Start

### Option A — RDP (recommended)

RDP works with built-in clients on Windows and macOS.

```bash
# On the Linux machine you want to access remotely:
sudo bash scripts/setup-xrdp.sh
```

Connect from your client:

| Client OS | Command / App |
|-----------|---------------|
| **Windows** | `Win + R` → `mstsc` → enter `<ip>:3389` |
| **macOS** | [Microsoft Remote Desktop](https://apps.apple.com/app/microsoft-remote-desktop/id1295203466) → Add PC |
| **Linux** | `remmina -c rdp://<ip>:3389` |

Log in with your **Linux username and password**.

---

### Option B — VNC (fallback)

```bash
sudo VNC_USER=youruser bash scripts/setup-vnc.sh
```

Connect with any VNC viewer to `<ip>:5901`.

---

## Secure Tunnel (for internet access)

Never expose RDP/VNC directly to the internet. Use an SSH tunnel instead:

```bash
# RDP tunnel (run on your local machine)
bash scripts/ssh-tunnel.sh rdp user@your-server-ip

# VNC tunnel
bash scripts/ssh-tunnel.sh vnc user@your-server-ip
```

Then connect your RDP/VNC client to `localhost` instead of the server IP.

---

## Configuration

Scripts respect these environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `RDP_PORT` | `3389` | xrdp listening port |
| `VNC_PORT` | `5901` | TigerVNC port (display :1) |
| `VNC_USER` | current user | Linux user for the VNC session |
| `VNC_GEOMETRY` | `1920x1080` | VNC desktop resolution |

Example:
```bash
sudo RDP_PORT=3390 bash scripts/setup-xrdp.sh
```

---

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/setup-xrdp.sh` | Install & configure xrdp (RDP server) |
| `scripts/setup-vnc.sh` | Install & configure TigerVNC |
| `scripts/ssh-tunnel.sh` | Create a secure SSH tunnel for RDP or VNC |

---

## Requirements

- Ubuntu 20.04+ / Debian 11+ / Fedora 36+ / RHEL 8+
- `sudo` access on the target machine
- SSH server running on the target machine (for tunnel)

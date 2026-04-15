#!/usr/bin/env bash
# setup-vnc.sh — Install and configure TigerVNC server as a fallback option
# Use this when RDP (xrdp) is not available or preferred.

set -euo pipefail

VNC_PORT="${VNC_PORT:-5901}"   # display :1
VNC_DISPLAY="${VNC_DISPLAY:-1}"
VNC_GEOMETRY="${VNC_GEOMETRY:-1920x1080}"
VNC_DEPTH="${VNC_DEPTH:-24}"
VNC_USER="${VNC_USER:-$(logname 2>/dev/null || echo "${SUDO_USER:-$USER}")}"

log() { echo "[$(date '+%H:%M:%S')] $*"; }
err() { echo "[ERROR] $*" >&2; exit 1; }

check_root() {
    if [[ $EUID -ne 0 ]]; then
        err "Run this script as root or with sudo."
    fi
}

install_tigervnc_debian() {
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y \
        tigervnc-standalone-server \
        tigervnc-common \
        xfce4 \
        xfce4-goodies \
        dbus-x11
}

install_tigervnc_rhel() {
    yum install -y tigervnc-server xfce4-session || \
    dnf install -y tigervnc-server xfce4-session
}

configure_vnc_for_user() {
    log "Configuring VNC for user: ${VNC_USER}"
    VNC_HOME=$(eval echo "~${VNC_USER}")
    VNC_DIR="${VNC_HOME}/.vnc"

    mkdir -p "${VNC_DIR}"

    # xstartup
    cat > "${VNC_DIR}/xstartup" <<'EOF'
#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
exec /usr/bin/startxfce4
EOF
    chmod +x "${VNC_DIR}/xstartup"

    # config
    cat > "${VNC_DIR}/config" <<EOF
geometry=${VNC_GEOMETRY}
depth=${VNC_DEPTH}
EOF

    chown -R "${VNC_USER}:${VNC_USER}" "${VNC_DIR}"
    log "VNC config written to ${VNC_DIR}"

    # Prompt for password as the target user
    log "Setting VNC password for ${VNC_USER} (you will be prompted)..."
    su - "${VNC_USER}" -c "vncpasswd"
}

create_systemd_service() {
    log "Creating systemd service for VNC display :${VNC_DISPLAY}..."
    cat > "/etc/systemd/system/vncserver@${VNC_DISPLAY}.service" <<EOF
[Unit]
Description=TigerVNC server (display :${VNC_DISPLAY}) for ${VNC_USER}
After=syslog.target network.target

[Service]
Type=forking
User=${VNC_USER}
WorkingDirectory=/home/${VNC_USER}
PIDFile=/home/${VNC_USER}/.vnc/%H:%i.pid
ExecStartPre=/usr/bin/vncserver -kill :%i > /dev/null 2>&1 || true
ExecStart=/usr/bin/vncserver :%i -geometry ${VNC_GEOMETRY} -depth ${VNC_DEPTH}
ExecStop=/usr/bin/vncserver -kill :%i
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

    systemctl daemon-reload
    systemctl enable "vncserver@${VNC_DISPLAY}.service"
    systemctl start "vncserver@${VNC_DISPLAY}.service"

    systemctl is-active --quiet "vncserver@${VNC_DISPLAY}.service" \
        && log "VNC service is running." \
        || err "VNC service failed to start."
}

open_firewall() {
    if command -v ufw &>/dev/null && ufw status | grep -q "active"; then
        ufw allow "${VNC_PORT}/tcp" comment "TigerVNC display :${VNC_DISPLAY}"
    elif command -v firewall-cmd &>/dev/null; then
        firewall-cmd --permanent --add-port="${VNC_PORT}/tcp"
        firewall-cmd --reload
    fi
}

print_summary() {
    LOCAL_IP=$(hostname -I | awk '{print $1}')
    echo ""
    echo "============================================"
    echo "  TigerVNC setup complete"
    echo "============================================"
    echo "  Protocol : VNC"
    echo "  Display  : :${VNC_DISPLAY}  (port ${VNC_PORT})"
    echo "  Address  : ${LOCAL_IP}:${VNC_PORT}"
    echo "  User     : ${VNC_USER}"
    echo "--------------------------------------------"
    echo "  Connect from:"
    echo "    Any OS  : vncviewer ${LOCAL_IP}:${VNC_DISPLAY}"
    echo "    RealVNC / TigerVNC viewer apps"
    echo "============================================"
    echo ""
    echo "Recommended: tunnel VNC over SSH for security:"
    echo "  ssh -L ${VNC_PORT}:localhost:${VNC_PORT} ${VNC_USER}@<server>"
    echo "  then connect your viewer to localhost:${VNC_DISPLAY}"
}

main() {
    check_root

    if command -v apt-get &>/dev/null; then
        install_tigervnc_debian
    else
        install_tigervnc_rhel
    fi

    configure_vnc_for_user
    open_firewall
    create_systemd_service
    print_summary
}

main "$@"

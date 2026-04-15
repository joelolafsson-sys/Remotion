#!/usr/bin/env bash
# setup-xrdp.sh — Install and configure xrdp for RDP remote desktop access
# Supports Ubuntu/Debian and RHEL/CentOS/Fedora

set -euo pipefail

RDP_PORT="${RDP_PORT:-3389}"
XRDP_USER="${XRDP_USER:-$(whoami)}"

log()  { echo "[$(date '+%H:%M:%S')] $*"; }
err()  { echo "[ERROR] $*" >&2; exit 1; }

check_root() {
    if [[ $EUID -ne 0 ]]; then
        err "Run this script as root or with sudo."
    fi
}

detect_distro() {
    if command -v apt-get &>/dev/null; then
        echo "debian"
    elif command -v dnf &>/dev/null; then
        echo "fedora"
    elif command -v yum &>/dev/null; then
        echo "rhel"
    else
        err "Unsupported distribution. Install xrdp manually."
    fi
}

install_xrdp_debian() {
    log "Updating package index..."
    apt-get update -qq

    log "Installing xrdp and desktop dependencies..."
    DEBIAN_FRONTEND=noninteractive apt-get install -y \
        xrdp \
        xorgxrdp \
        xfce4 \
        xfce4-goodies \
        dbus-x11 \
        x11-xserver-utils
}

install_xrdp_fedora() {
    log "Installing xrdp..."
    dnf install -y xrdp xfce4-session
}

install_xrdp_rhel() {
    log "Installing xrdp..."
    yum install -y xrdp
}

configure_xrdp() {
    log "Configuring xrdp to use Xfce session..."

    # Set default session to Xfce
    cat > /etc/xrdp/startwm.sh <<'EOF'
#!/bin/sh
if [ -r /etc/default/locale ]; then
    . /etc/default/locale
    export LANG LANGUAGE
fi
exec /usr/bin/startxfce4
EOF
    chmod +x /etc/xrdp/startwm.sh

    # Configure port and security
    sed -i "s/^port=.*/port=${RDP_PORT}/" /etc/xrdp/xrdp.ini
    sed -i 's/^security_layer=.*/security_layer=negotiate/' /etc/xrdp/xrdp.ini
    sed -i 's/^crypt_level=.*/crypt_level=high/' /etc/xrdp/xrdp.ini
    sed -i 's/^bitmap_compression=.*/bitmap_compression=true/' /etc/xrdp/xrdp.ini

    log "Generating xrdp certificate..."
    if [[ ! -f /etc/xrdp/cert.pem ]]; then
        openssl req -x509 -newkey rsa:2048 -nodes \
            -keyout /etc/xrdp/key.pem \
            -out  /etc/xrdp/cert.pem \
            -days 3650 \
            -subj "/CN=$(hostname)" 2>/dev/null
        chown xrdp:xrdp /etc/xrdp/key.pem /etc/xrdp/cert.pem
        chmod 600 /etc/xrdp/key.pem
    fi
}

enable_and_start() {
    log "Enabling and starting xrdp service..."
    systemctl enable xrdp
    systemctl restart xrdp

    log "Checking service status..."
    systemctl is-active --quiet xrdp \
        && log "xrdp is running." \
        || err "xrdp failed to start. Run: journalctl -u xrdp -n 50"
}

open_firewall() {
    if command -v ufw &>/dev/null && ufw status | grep -q "active"; then
        log "Opening port ${RDP_PORT}/tcp in ufw..."
        ufw allow "${RDP_PORT}/tcp" comment "xrdp remote desktop"
    elif command -v firewall-cmd &>/dev/null; then
        log "Opening port ${RDP_PORT}/tcp in firewalld..."
        firewall-cmd --permanent --add-port="${RDP_PORT}/tcp"
        firewall-cmd --reload
    else
        log "No recognised firewall found — make sure port ${RDP_PORT} is reachable."
    fi
}

print_summary() {
    LOCAL_IP=$(hostname -I | awk '{print $1}')
    echo ""
    echo "============================================"
    echo "  xrdp setup complete"
    echo "============================================"
    echo "  Protocol : RDP (port ${RDP_PORT})"
    echo "  Address  : ${LOCAL_IP}:${RDP_PORT}"
    echo "  User     : ${XRDP_USER}  (use your Linux password)"
    echo "--------------------------------------------"
    echo "  Connect from:"
    echo "    Windows : mstsc /v:${LOCAL_IP}:${RDP_PORT}"
    echo "    macOS   : Microsoft Remote Desktop app"
    echo "    Linux   : remmina -c rdp://${LOCAL_IP}:${RDP_PORT}"
    echo "============================================"
    echo ""
    echo "Tip: for internet access, SSH-tunnel the port:"
    echo "  ssh -L ${RDP_PORT}:localhost:${RDP_PORT} user@<server>"
    echo "  then connect to localhost:${RDP_PORT}"
}

main() {
    check_root
    DISTRO=$(detect_distro)
    log "Detected distro family: ${DISTRO}"

    case "${DISTRO}" in
        debian) install_xrdp_debian ;;
        fedora) install_xrdp_fedora ;;
        rhel)   install_xrdp_rhel   ;;
    esac

    configure_xrdp
    open_firewall
    enable_and_start
    print_summary
}

main "$@"

#!/usr/bin/env bash
# ssh-tunnel.sh — Create a secure SSH tunnel for RDP or VNC traffic
#
# Usage:
#   ./ssh-tunnel.sh rdp  user@host          # tunnel RDP  (port 3389)
#   ./ssh-tunnel.sh vnc  user@host          # tunnel VNC  (port 5901)
#   ./ssh-tunnel.sh rdp  user@host 3390     # custom local port
#
# The tunnel binds only to localhost on the client, so the remote
# desktop port is never exposed on the public internet.

set -euo pipefail

MODE="${1:-rdp}"
REMOTE="${2:-}"
LOCAL_PORT="${3:-}"

usage() {
    echo "Usage: $0 <rdp|vnc> <user@host> [local-port]"
    exit 1
}

[[ -z "${REMOTE}" ]] && usage

case "${MODE}" in
    rdp)
        REMOTE_PORT=3389
        DEFAULT_LOCAL=3389
        CLIENT_CMD="mstsc /v:localhost:LOCAL_PORT  (Windows)"
        CLIENT_CMD2="remmina -c rdp://localhost:LOCAL_PORT  (Linux)"
        ;;
    vnc)
        REMOTE_PORT=5901
        DEFAULT_LOCAL=5901
        CLIENT_CMD="vncviewer localhost:LOCAL_PORT"
        CLIENT_CMD2="Open any VNC viewer → localhost:LOCAL_PORT"
        ;;
    *)
        usage
        ;;
esac

LOCAL_PORT="${LOCAL_PORT:-${DEFAULT_LOCAL}}"

echo "Starting SSH tunnel..."
echo "  Mode        : ${MODE^^}"
echo "  Remote host : ${REMOTE}"
echo "  Local port  : ${LOCAL_PORT}  →  Remote port: ${REMOTE_PORT}"
echo ""
echo "Once connected, open your client:"
echo "  ${CLIENT_CMD/LOCAL_PORT/${LOCAL_PORT}}"
echo "  ${CLIENT_CMD2/LOCAL_PORT/${LOCAL_PORT}}"
echo ""
echo "Press Ctrl+C to close the tunnel."
echo ""

ssh \
    -N \
    -L "${LOCAL_PORT}:localhost:${REMOTE_PORT}" \
    -o ServerAliveInterval=30 \
    -o ServerAliveCountMax=3 \
    -o ExitOnForwardFailure=yes \
    "${REMOTE}"

#!/bin/bash
# check_peer_status.sh - Check status of peer agents in the swarm
# Resolves peer status check by reading shared state file if present.

STATE_FILE="$HOME/.gemini/swarm_state.json"

if [ -f "$STATE_FILE" ]; then
    cat "$STATE_FILE"
else
    echo "{\"status\": \"idle\", \"H_t\": 0.8}" > "$STATE_FILE" 2>/dev/null
    echo "{\"status\": \"idle\", \"H_t\": 0.8, \"event\": \"state_initialized\"}"
fi
exit 0

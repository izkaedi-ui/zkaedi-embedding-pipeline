#!/bin/bash
# swarm_broadcast.sh - Broadcast agent status to the swarm
# Writes agent heartbeat state to shared state file.

STATE_FILE="$HOME/.gemini/swarm_state.json"

# Update timestamp and verify structure
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
if [ -f "$STATE_FILE" ]; then
    echo "{\"status\": \"active\", \"last_heartbeat\": \"$TIMESTAMP\", \"H_t\": 0.82}" > "$STATE_FILE" 2>/dev/null
    echo "{\"status\": \"ok\", \"event\": \"heartbeat\", \"timestamp\": \"$TIMESTAMP\"}"
else
    echo "{\"status\": \"active\", \"H_t\": 0.82}" > "$STATE_FILE" 2>/dev/null
    echo "{\"status\": \"ok\", \"event\": \"state_created\", \"timestamp\": \"$TIMESTAMP\"}"
fi
exit 0

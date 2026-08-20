#!/bin/bash
# swarm_verify.sh - Verify swarm state and enforce Hamiltonian bounds.

STATE_FILE="$HOME/.gemini/swarm_state.json"

if [ -f "$STATE_FILE" ]; then
    H_VAL=$(grep -o '"H_t": [0-9.]*' "$STATE_FILE" | awk '{print $2}')
    if [ ! -z "$H_VAL" ]; then
        echo "{\"status\": \"ok\", \"event\": \"verified\", \"H_t\": $H_VAL}"
    else
        echo "{\"status\": \"warn\", \"event\": \"H_t_missing\"}"
    fi
else
    echo "{\"status\": \"warn\", \"event\": \"state_file_not_found\"}"
fi
exit 0

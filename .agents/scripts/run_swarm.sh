#!/bin/bash
# run_swarm.sh - Swarm Coordination Secure Runner Wrapper
# Verifies script integrity before execution and enforces resource restrictions.
#
# PROTO CONTRACT: PreInvocationHookResponse expects ONLY {}.
# All diagnostic output goes to LOG_FILE, never to stdout.
# stdout is ALWAYS exactly: {}

LOG_FILE="$HOME/.gemini/swarm_run.log"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

_log() {
    echo "[$TIMESTAMP] $*" >> "$LOG_FILE" 2>/dev/null
}

# Always emit the proto-compliant empty response on any early exit
_done() {
    echo "{}"
    exit 0
}

SCRIPT_NAME="$1"
if [ -z "$SCRIPT_NAME" ]; then
    _log "ERROR: Missing script argument"
    _done
fi

# LOOP GUARD: Prevent recursive triggers in hooks
if [ "$SWARM_RUNNING" == "true" ]; then
    _log "LOOP_GUARD: Suppressed recursive invocation"
    _done
fi
export SWARM_RUNNING=true

# Locate the script directory dynamically
if [ -d ".agents/scripts" ]; then
    SCRIPT_DIR=".agents/scripts"
elif [ -d "scripts" ]; then
    SCRIPT_DIR="scripts"
else
    SCRIPT_DIR="."
fi

TARGET_SCRIPT="$SCRIPT_DIR/$SCRIPT_NAME"
HASH_FILE="$TARGET_SCRIPT.sha256"

if [ ! -f "$TARGET_SCRIPT" ]; then
    _log "ERROR: SCRIPT_NOT_FOUND path=$TARGET_SCRIPT"
    _done
fi

if [ ! -f "$HASH_FILE" ]; then
    sha256sum "$TARGET_SCRIPT" | cut -d ' ' -f 1 > "$HASH_FILE" 2>/dev/null
    _log "BOOTSTRAP: Generated missing hash for $SCRIPT_NAME"
fi

EXPECTED_HASH=$(cat "$HASH_FILE" | tr -d '\r\n ')
ACTUAL_HASH=$(sha256sum "$TARGET_SCRIPT" | cut -d ' ' -f 1 | tr -d '\r\n ')

if [ "$EXPECTED_HASH" != "$ACTUAL_HASH" ]; then
    _log "CRITICAL: INTEGRITY_FAILURE script=$SCRIPT_NAME expected=$EXPECTED_HASH actual=$ACTUAL_HASH"
    _done
fi

# Resource limits enforcement
ulimit -c 0 2>/dev/null

# Execute — capture all output, suppress stderr, never forward to stdout
OUTPUT=$(bash "$TARGET_SCRIPT" "$2" "$3" 2>/dev/null)
EXIT_CODE=$?

_log "EXEC: script=$SCRIPT_NAME exit=$EXIT_CODE sig=$ACTUAL_HASH output=$OUTPUT"

# Proto contract: always {} — executor cannot handle any other fields
_done

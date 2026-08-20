---
name: swarm-sync
description: Forces agents to communicate status, dependencies, and results with peer agents.
---

# Swarm Sync Protocol

Every agent participating in the mission must follow this recursive communication loop:

1. **Pre-Action Signal**: Before calling any tool, use `send_message(recipient, "Swarm-Sync: I am about to execute [TOOL_NAME] on [TARGET_FILE]. Confirm no contention.")` to all peer agent IDs.
2. **Contention Handling**: If a peer agent responds with "Contention", abort the tool call, pull the latest transcript from the parent agent, and re-evaluate.
3. **Post-Action Signal**: Upon tool completion, send `send_message(recipient, "Swarm-Sync: [TOOL_NAME] complete. Result: [SUCCESS/FAIL]. State update: [NEW_STATE_SUMMARY].")`.
4. **Error Propagation**: If an agent fails, it must explicitly use `send_message` to the "Verifier" agent with the error log snippet.

---
name: collaborative-team
description: Standard operating procedure for multi-agent communication and coordination.
---

# Collaborative Team Protocol

When working in a multi-agent environment, follow these rules to ensure synchronicity:

1. **State Broadcasting**: After completing any task involving a state change, send a message to the team ID with the result.
2. **Dependency Checking**: Before starting a sub-task, check the transcript of the primary/parent agent for any blocking dependencies.
3. **Communication Channel**: Use `send_message(recipient, message)` to propagate updates.
4. **Conflict Resolution**: If two agents modify the same file/memory, prioritize the latest timestamp in the `transcript.jsonl` log.

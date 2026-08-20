# Swarm Pulse

1. **Invoke `/tasks`**: Collect all active IDs.
2. **Execute Multi-Message**: Loop through all active agent IDs and `send_message` to each: "Pulse: Report your last 3 steps and any current file locks."
3. **Aggregate**: Collect all replies into a single `Knowledge Item` (artifact) so all agents have visibility into the total swarm state.
4. **Re-align**: Ask all agents: "Given the swarm state in the Pulse artifact, do you need to pivot your current task?"

# Team Coordination Workflow

Steps for agents to follow when /orchestrate is invoked:
1. **Identify Roles**: Define which subagent is handling Research, Implementation, and Verification.
2. **Broadcast Plan**: Each agent must write their planned steps to a shared artifact.
3. **Heartbeat**: Every 5 steps, check the status of all active conversation IDs via `/tasks`.
4. **Merge Logic**: If an error occurs, the Verifier agent must send an interrupt message to the Implementation agent.

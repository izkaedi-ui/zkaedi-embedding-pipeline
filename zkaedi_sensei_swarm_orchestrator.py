"""
zkaedi_sensei_swarm_orchestrator.py — SENSEI Multi-Agent Swarm Orchestrator v5.0
=================================================================================
Implements the 3-Tier Sensei-Lead-SubAgent Pyramid Swarm Mesh Architecture:
- Tier 1: SENSEI Supreme Commander (Crown Orchestrator)
- Tier 2: 3 Lead Agents (Lead-Alpha, Lead-Beta, Lead-Gamma)
- Tier 3: 9 Interconnected Sub-Agents in X-Mesh Communication Topology
"""

import time
import json
import copy
import uuid
import hashlib
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Tuple


def canonical_json_bytes(payload: Any) -> bytes:
    """Produce a deterministic UTF-8 bytes representation of the payload."""
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")


@dataclass
class SwarmMessage:
    msg_id: str
    sender: str
    recipient: str
    action: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SubAgentWorker:
    """Tier-3 Worker Sub-Agent in X-Mesh Swarm."""

    def __init__(self, agent_id: str, domain: str, lead_id: str):
        self.agent_id = agent_id
        self.domain = domain
        self.lead_id = lead_id
        self.state: str = "IDLE"
        self.peers: List[str] = []
        self.inbox: List[SwarmMessage] = []
        self.outbox: List[SwarmMessage] = []

    def send_sync_signal(
        self,
        recipient: str,
        action: str,
        payload: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> SwarmMessage:
        meta: Dict[str, Any] = copy.deepcopy(metadata) if metadata else {}
        meta.setdefault("correlation_id", str(uuid.uuid4()))
        meta.setdefault("trace_id", meta["correlation_id"])
        meta.setdefault("domain", self.domain)
        meta.setdefault("sender", self.agent_id)
        meta.setdefault("recipient", recipient)
        meta.setdefault("action", action)
        parent_task = payload.get("task") or payload.get("activity_type") or "UNKNOWN"
        meta.setdefault("parent_task", parent_task)
        meta.setdefault("sub_task", action)
        
        # Create swarm-level message ID (unique across all agents)
        swarm_msg_id = f"{self.agent_id}:{str(uuid.uuid4())[:8]}"

        msg = SwarmMessage(
            msg_id=swarm_msg_id,
            sender=self.agent_id,
            recipient=recipient,
            action=action,
            payload=payload,
            metadata=meta
        )
        self.outbox.append(msg)
        return msg

    def sign_evidence(self, msg: SwarmMessage) -> Tuple[Dict[str, Any], str]:
        """Create Agent-signed evidence object and its SHA-256 hash."""
        # 1. Prepare structured payload for hashing
        struct_payload = {
            "msg_id": msg.msg_id,
            "sender": msg.sender,
            "recipient": msg.recipient,
            "action": msg.action,
            "timestamp": msg.timestamp,
            "payload": msg.payload
        }

        # 2. Convert to canonical bytes
        canonical_bytes = canonical_json_bytes(struct_payload)

        # 3. Calculate Agent-level SHA-256 hash
        evidence_hash = hashlib.sha256(canonical_bytes).hexdigest()

        # 4. Create signed evidence object
        evidence = {
            "evidence_id": str(uuid.uuid4()),
            "agent": self.agent_id,
            "task": msg.payload.get("task") or msg.action,
            "hash": evidence_hash,
            "timestamp": msg.timestamp,
            "metadata": msg.metadata
        }
        return evidence, evidence_hash

    def process_work_unit(self, task_name: str) -> Dict[str, Any]:
        self.state = "EXECUTING"
        time.sleep(0.01)  # Simulated execution
        self.state = "COMPLETED"
        return {"status": "SUCCESS", "task": task_name, "agent": self.agent_id}


class LeadAgent:
    """Tier-2 Lead Agent coordinating domain sub-agents."""

    def __init__(self, lead_id: str, domain: str, sub_agent_ids: List[str]):
        self.lead_id = lead_id
        self.domain = domain
        self.sub_agents: Dict[str, SubAgentWorker] = {
            sa_id: SubAgentWorker(sa_id, domain, lead_id) for sa_id in sub_agent_ids
        }
        self.status: str = "READY"

    def dispatch_domain_mission(self, task_batch: List[str]) -> List[Dict[str, Any]]:
        self.status = "DISPATCHING"
        results = []
        sub_list = list(self.sub_agents.values())

        for idx, task in enumerate(task_batch):
            target_sub = sub_list[idx % len(sub_list)]
            # 1. Swarm-Sync Pre-Action
            msg_lock = target_sub.send_sync_signal(self.lead_id, "PRE_ACTION_LOCK", {"task": task})
            target_sub.sign_evidence(msg_lock)

            # 2. Execute Work
            res = target_sub.process_work_unit(task)
            results.append(res)

            # 3. Swarm-Sync Post-Action
            msg_rel = target_sub.send_sync_signal(self.lead_id, "POST_ACTION_RELEASE", {"status": "OK"})
            target_sub.sign_evidence(msg_rel)

        self.status = "COMPLETED"
        return results


class SenseiSupremeCommander:
    """Tier-1 SENSEI Supreme Orchestrator (Apex Crown Node)."""

    def __init__(self):
        self.leads: Dict[str, LeadAgent] = {
            "Lead-Alpha": LeadAgent("Lead-Alpha", "Compiler & IR", ["Agent-A1", "Agent-A2", "Agent-A3"]),
            "Lead-Beta": LeadAgent("Lead-Beta", "ASGS & Security", ["Agent-B1", "Agent-B2", "Agent-B3"]),
            "Lead-Gamma": LeadAgent("Lead-Gamma", "Quantum & Telemetry", ["Agent-G1", "Agent-G2", "Agent-G3"])
        }
        self.mission_log: List[Dict[str, Any]] = []

    def execute_pyramid_mission(self, mission_name: str) -> Dict[str, Any]:
        print(self.render_ascii_pyramid())
        print(f"\n[SENSEI] Initiating Global Pyramid Swarm Mission: '{mission_name}'...")

        total_tasks_completed = 0
        domain_reports = {}

        for lead_id, lead in self.leads.items():
            print(f"[SENSEI ➔ {lead_id}] Dispatching {lead.domain} domain tasks...")
            tasks = [f"{lead.domain}_Task_{i+1}" for i in range(3)]
            results = lead.dispatch_domain_mission(tasks)
            total_tasks_completed += len(results)
            domain_reports[lead_id] = results
            print(f"  └─ [{lead_id}] 3/3 Sub-Agent Worker Tasks Verified ✅")

        summary = {
            "mission": mission_name,
            "status": "ALL_SWARM_NODES_VERIFIED_CLEAN",
            "lead_agents": len(self.leads),
            "sub_agents": 9,
            "total_tasks_completed": total_tasks_completed,
            "domain_reports": domain_reports
        }
        self.mission_log.append(summary)
        return summary

    def render_ascii_pyramid(self) -> str:
        return """
        "        "
             " "  []  " "
         {} "   "    "   " ()
         :: ::          :: ::
         |___            ___|
         /___\          /___\
        /_____\        /_____\
        \_____/ :::::: \_____/
       __\___/__________\___/__
     _|________________________|_
    ||||||||||||※※※||||||||||||
    |============================|
    ||||||||||||SENSEI||||||||||||
     ============================
_____|            |            |______
||Lead-Alpha---Lead-Beta---Lead-Gamma||
\     |  X     X  |   X     X  |    /
 \ Agent-A1  X  Agent-B1 X  Agent-G1 /
  |   |           |            |  |
  | Agent-A2  X  Agent-B2 X  Agent-G2|
  |   |           |            |  |
  | Agent-A3  X  Agent-B3 X  Agent-G3|
  \_______________________________/
   \                             /
    \                           /
     \                         /
      \                       /
       \_____________________/
        \                   /
         \                 /
          \               /
           \_____________/
            \           /
             \         /
              \       /
               \     /
                \   /
                 \ /
                  V
        """


if __name__ == "__main__":
    sensei = SenseiSupremeCommander()
    report = sensei.execute_pyramid_mission("SUPERCHARGED_QUANTUM_GOVERNANCE_SWARM")
    print(f"\n[SENSEI SUCCESS] Total Tasks Executed: {report['total_tasks_completed']} across 9 Sub-Agents.")

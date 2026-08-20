"""
zkaedi_nomenclature_taxonomy.py — Canonical 54-Tier System Nomenclature Matrix
=================================================================================
Maps the complete 54-tier [Pre | Core Tier | Post] nomenclature taxonomy for all
ASGS governance modules, monetization runtimes, quantum engines, and visual interfaces.
"""

from dataclasses import dataclass
from typing import List, Dict, Tuple


@dataclass(frozen=True)
class NomenclatureTier:
    index: int
    prefix: str
    core_tier: str
    postfix: str

    @property
    def canonical_name(self) -> str:
        return f"{self.prefix} {self.core_tier} {self.postfix}"

    @property
    def identifier(self) -> str:
        return f"{self.prefix.upper()}_{self.postfix.upper()}".replace("-", "_").replace(" ", "_")


NOMENCLATURE_TAXONOMY: List[NomenclatureTier] = [
    NomenclatureTier(1, "Foundational", "Basic", "Edition"),
    NomenclatureTier(2, "Essential", "Standard", "Framework"),
    NomenclatureTier(3, "Enhanced", "Improved", "Suite"),
    NomenclatureTier(4, "Advanced", "Professional", "Platform"),
    NomenclatureTier(5, "Elite", "Premium", "Collection"),
    NomenclatureTier(6, "Epic", "Powerful", "Experience"),
    NomenclatureTier(7, "Legendary", "Complete", "System"),
    NomenclatureTier(8, "Insane", "Advanced", "Engine"),
    NomenclatureTier(9, "Mythic", "Ultimate", "Architecture"),
    NomenclatureTier(10, "Supreme", "Enterprise", "Stack"),
    NomenclatureTier(11, "Divine", "Production", "Pipeline"),
    NomenclatureTier(12, "Infinite", "Intelligent", "Framework"),
    NomenclatureTier(13, "Quantum", "Adaptive", "Runtime"),
    NomenclatureTier(14, "Autonomous", "Cognitive", "Core"),
    NomenclatureTier(15, "Hyper", "Accelerated", "Engine"),
    NomenclatureTier(16, "Ultra", "Optimized", "Toolkit"),
    NomenclatureTier(17, "Mega", "Modular", "Workspace"),
    NomenclatureTier(18, "Giga", "Unified", "Ecosystem"),
    NomenclatureTier(19, "Tera", "Distributed", "Infrastructure"),
    NomenclatureTier(20, "Peta", "Cloud-Native", "Platform"),
    NomenclatureTier(21, "Exa", "AI-Native", "Solution"),
    NomenclatureTier(22, "Omega", "Battle-Tested", "Runtime"),
    NomenclatureTier(23, "Alpha", "Mission-Critical", "System"),
    NomenclatureTier(24, "Apex", "Enterprise-Grade", "Architecture"),
    NomenclatureTier(25, "Prime", "Verified", "Framework"),
    NomenclatureTier(26, "Sovereign", "Hardened", "Engine"),
    NomenclatureTier(27, "Eternal", "Resilient", "Platform"),
    NomenclatureTier(28, "Celestial", "Fault-Tolerant", "Stack"),
    NomenclatureTier(29, "Titan", "Scalable", "Pipeline"),
    NomenclatureTier(30, "Leviathan", "Observable", "Ecosystem"),
    NomenclatureTier(31, "Dominion", "Instrumented", "Runtime"),
    NomenclatureTier(32, "Ascendant", "Deterministic", "Core"),
    NomenclatureTier(33, "Transcendent", "Replayable", "Framework"),
    NomenclatureTier(34, "Omniscient", "Self-Healing", "Architecture"),
    NomenclatureTier(35, "Omnipotent", "Self-Optimizing", "Platform"),
    NomenclatureTier(36, "Radiant", "GPU-Accelerated", "Engine"),
    NomenclatureTier(37, "Stellar", "High-Performance", "Runtime"),
    NomenclatureTier(38, "Cosmic", "Low-Latency", "Stack"),
    NomenclatureTier(39, "Astral", "Zero-Downtime", "Infrastructure"),
    NomenclatureTier(40, "Arcane", "Secure", "Framework"),
    NomenclatureTier(41, "Holographic", "Interactive", "Experience"),
    NomenclatureTier(42, "Cinematic", "Immersive", "Dashboard"),
    NomenclatureTier(43, "Crystal", "Responsive", "Interface"),
    NomenclatureTier(44, "Elegant", "Modern", "Design"),
    NomenclatureTier(45, "Visionary", "Revolutionary", "Solution"),
    NomenclatureTier(46, "Monumental", "Groundbreaking", "Project"),
    NomenclatureTier(47, "Historic", "Flagship", "Repository"),
    NomenclatureTier(48, "Masterpiece", "Reference", "Implementation"),
    NomenclatureTier(49, "Canonical", "Fully-Sourced", "Documentation"),
    NomenclatureTier(50, "Living", "Versioned", "Knowledgebase"),
    NomenclatureTier(51, "Future", "Next-Generation", "SDK"),
    NomenclatureTier(52, "Galaxy-Class", "Open-Source", "Initiative"),
    NomenclatureTier(53, "Universe-Class", "Community", "Edition"),
    NomenclatureTier(54, "Infinity-Class", "Research", "Laboratory"),
]


def get_taxonomy_by_prefix(prefix: str) -> NomenclatureTier:
    """Find taxonomy entry by prefix string (case-insensitive)."""
    p_lower = prefix.lower()
    for tier in NOMENCLATURE_TAXONOMY:
        if tier.prefix.lower() == p_lower:
            return tier
    raise ValueError(f"Unknown prefix '{prefix}' in Nomenclature Taxonomy.")


def print_taxonomy_table() -> None:
    print("=" * 80)
    print(" 🏛️ CANONICAL 54-TIER SYSTEM NOMENCLATURE TAXONOMY REGISTRY")
    print("=" * 80)
    print(f"{'Idx':<4} | {'Pre':<16} | {'Core Tier':<18} | {'Post':<18} | {'Canonical Full Title'}")
    print("-" * 80)
    for t in NOMENCLATURE_TAXONOMY:
        print(f"{t.index:<4} | {t.prefix:<16} | {t.core_tier:<18} | {t.postfix:<18} | {t.canonical_name}")
    print("=" * 80)


if __name__ == "__main__":
    print_taxonomy_table()

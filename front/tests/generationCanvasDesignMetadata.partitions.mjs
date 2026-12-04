// Disjoint full-lifecycle cases; guard and live catalogue validate their exact union.
export const metadataPartitions = {
  "generation-canvas-design-metadata-visual": {
    "types": [
      "direction.movement",
      "direction.composition",
      "direction.camera",
      "direction.lighting",
      "direction.focus",
      "direction.style"
    ],
    "ports": [
      4691,
      8691
    ]
  },
  "generation-canvas-design-metadata-context": {
    "types": [
      "direction.space_rule",
      "direction.continuity",
      "direction.fact",
      "direction.creative_control",
      "direction.guidance",
      "direction.criterion",
      "direction.dialogue",
      "direction.sound",
      "direction.narrative",
      "direction.beat"
    ],
    "ports": [
      4695,
      8695
    ]
  },
  "generation-canvas-design-metadata-execution": {
    "types": [
      "direction.event",
      "direction.shot",
      "direction.anchor",
      "direction.blocking",
      "direction.activity",
      "direction.environment",
      "direction.situation",
      "direction.performance",
      "direction.performance_rule"
    ],
    "ports": [
      4696,
      8696
    ]
  }
}

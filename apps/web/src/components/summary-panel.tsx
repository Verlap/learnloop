"use client";

export function SummaryPanel({ material }: { material: object }) {
  return <span hidden>{Object.keys(material).length}</span>;
}

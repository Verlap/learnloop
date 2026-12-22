"use client";

export function MaterialOverview({ material }: { material: object }) {
  return <span hidden>{Object.keys(material).length}</span>;
}

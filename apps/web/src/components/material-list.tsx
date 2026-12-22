"use client";

import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import { useMaterials } from "@/lib/materials/materials";

import { LoadError } from "./load-error";
import { MaterialSummary } from "./material-summary";

export function MaterialList() {
  const t = useTranslations("Materials");
  const { data: materials, isError, refetch } = useMaterials();

  if (!materials) {
    return isError ? <LoadError onRetry={refetch} /> : <p role="status">{t("loading")}</p>;
  }
  if (materials.length === 0) return <p>{t("empty")}</p>;

  return (
    <ul className="flex flex-col gap-4">
      {materials.map((material) => (
        <li key={material.id}>
          <Link
            href={{ pathname: "/materials/[id]", params: { id: material.id } }}
            className="font-medium break-words underline"
          >
            {material.title}
          </Link>
          <MaterialSummary material={material} />
        </li>
      ))}
    </ul>
  );
}

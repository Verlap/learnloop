"use client";

import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import { useMaterials } from "@/lib/materials/materials";

import { LoadError } from "./load-error";
import { MaterialSummary } from "./material-summary";
import { usePanels } from "./panels";
import { MUTED } from "./styles";

/** The studies of the person: each one has a material. */
export function MaterialList() {
  const t = useTranslations("Materials");
  const { data: materials, isError, refetch } = useMaterials();
  const { id: current } = useParams<{ id?: string }>();
  const { close } = usePanels();

  function content() {
    if (!materials) {
      return isError ? <LoadError onRetry={refetch} /> : <p role="status">{t("loading")}</p>;
    }
    if (materials.length === 0) return <p className={MUTED}>{t("empty")}</p>;
    return (
      <ul className="-mx-3 flex flex-col gap-0.5">
        {materials.map((material) => (
          <li
            key={material.id}
            className="relative rounded-xl px-3 py-2 transition-colors hover:bg-track has-aria-[current=page]:bg-card"
          >
            <Link
              href={{ pathname: "/materials/[id]", params: { id: material.id } }}
              aria-current={material.id === current ? "page" : undefined}
              onClick={close}
              // The whole row can be clicked.
              className="line-clamp-2 break-words after:absolute after:inset-0 after:rounded-xl aria-[current=page]:font-semibold"
            >
              {material.title}
            </Link>
            <MaterialSummary material={material} />
          </li>
        ))}
      </ul>
    );
  }

  return (
    <div className="flex flex-col gap-2 px-3">
      <h2 className="font-sans text-sm text-muted">{t("listTitle")}</h2>
      {content()}
    </div>
  );
}

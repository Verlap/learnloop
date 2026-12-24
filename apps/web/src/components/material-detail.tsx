"use client";

import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { getPathname, Link } from "@/i18n/navigation";
import { ApiError } from "@/lib/api/client";
import { useDeleteMaterial, useMaterial } from "@/lib/materials/materials";

import { LoadError } from "./load-error";
import { MaterialOverview } from "./material-overview";
import { MaterialSummary } from "./material-summary";
import { useSectionName } from "./section-link";
import { SummaryPanel } from "./summary-panel";

export function MaterialDetail({ id }: { id: string }) {
  const t = useTranslations("Materials");
  const sectionName = useSectionName();
  const { data: material, error, refetch } = useMaterial(id);

  const back = (
    <Link href="/materials" className="self-start underline">
      {t("back")}
    </Link>
  );

  if (!material) {
    if (!error) return <p role="status">{t("loading")}</p>;
    // 422: the address does not even have the form of an id.
    if (error instanceof ApiError && [404, 422].includes(error.status)) {
      return (
        <>
          {back}
          <p>{t("notFound")}</p>
        </>
      );
    }
    return <LoadError onRetry={refetch} />;
  }

  return (
    <>
      {back}
      <h1 className="text-3xl font-bold tracking-tight break-words">{material.title}</h1>
      <MaterialSummary material={material} />
      {material.truncated && <p>{t("truncated")}</p>}
      <DeleteMaterial id={id} />
      <MaterialOverview material={material} />
      <SummaryPanel material={material} />
      {material.sections.map((section) => (
        <section
          key={section.id}
          id={`section-${section.id}`}
          aria-labelledby={`heading-${section.id}`}
          className="flex flex-col gap-2"
        >
          <h2 id={`heading-${section.id}`} className="text-lg font-semibold">
            {sectionName(section)}
          </h2>
          <p className="break-words whitespace-pre-wrap">{section.text}</p>
        </section>
      ))}
    </>
  );
}

function DeleteMaterial({ id }: { id: string }) {
  const t = useTranslations("Materials");
  const locale = useLocale();
  const router = useRouter();
  const [confirming, setConfirming] = useState(false);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const remove = useDeleteMaterial(id, () =>
    router.replace(getPathname({ href: "/materials", locale })),
  );

  // Keep the keyboard here, on the safe option.
  useEffect(() => {
    if (confirming) cancelRef.current?.focus();
  }, [confirming]);

  if (!confirming) {
    return (
      <button type="button" onClick={() => setConfirming(true)} className="self-start underline">
        {t("delete")}
      </button>
    );
  }

  return (
    <div
      role="group"
      aria-labelledby="delete-question"
      className="flex flex-col gap-3 rounded-md border border-red-700 p-4 dark:border-red-400"
    >
      <p id="delete-question">{t("deleteConfirm")}</p>
      <div className="flex gap-4">
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => remove.mutate()}
          className="font-medium text-red-700 underline dark:text-red-400"
        >
          {remove.isPending ? t("deleting") : t("deleteYes")}
        </button>
        <button
          type="button"
          ref={cancelRef}
          disabled={remove.isPending}
          onClick={() => setConfirming(false)}
          className="underline"
        >
          {t("deleteNo")}
        </button>
      </div>
      {remove.isError && <p role="alert">{t("errors.unexpected")}</p>}
    </div>
  );
}

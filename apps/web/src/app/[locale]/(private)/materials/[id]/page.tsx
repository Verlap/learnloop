import { Suspense } from "react";

import { MaterialDetail } from "@/components/material-detail";

export default function MaterialPage({ params }: PageProps<"/[locale]/materials/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-5 px-6 py-8">
      {/* The id is only known when the request arrives. */}
      <Suspense>{params.then(({ id }) => <MaterialDetail id={id} />)}</Suspense>
    </main>
  );
}

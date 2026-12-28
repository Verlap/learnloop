import { Suspense } from "react";

import { MaterialDetail } from "@/components/material-detail";

export default function MaterialPage({ params }: PageProps<"/[locale]/materials/[id]">) {
  // The id is only known when the request arrives.
  return <Suspense>{params.then(({ id }) => <MaterialDetail id={id} />)}</Suspense>;
}

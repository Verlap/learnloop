import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { materialKey, type MaterialWithSections } from "@/lib/materials/materials";
import { USAGE_KEY } from "@/lib/usage/usage";

export type Generation = components["schemas"]["GenerationResponse"];
export type GenerationDetail = components["schemas"]["GenerationDetailResponse"];
export type SummaryBlock = components["schemas"]["SummaryBlock"];
export type Citation = components["schemas"]["SourceCitation"];
export type Style = components["schemas"]["SummaryOptions"]["style"];

export const STYLES: Style[] = ["brief", "detailed", "simple", "study_guide"];

const POLL_MS = 2000;

export function useGeneration(id: string | undefined) {
  const queryClient = useQueryClient();

  return useQuery({
    queryKey: ["generation", id],
    queryFn: async () => {
      const generation = await api.get<GenerationDetail>(`/generations/${id}`);
      // When it ends, the material changes too: the first one finds what it is about.
      const key = materialKey(generation.material_id);
      const known = queryClient
        .getQueryData<MaterialWithSections>(key)
        ?.generations.find((other) => other.id === id);
      if (generation.status !== "pending" && generation.status !== known?.status) {
        queryClient.invalidateQueries({ queryKey: key });
        // What was reserved for it is replaced by the calls it really made.
        queryClient.invalidateQueries({ queryKey: USAGE_KEY });
      }
      return generation;
    },
    enabled: id !== undefined,
    // Once it ends it never changes.
    staleTime: (query) => (query.state.data?.status === "pending" ? 0 : Infinity),
    refetchInterval: (query) => (query.state.data?.status === "pending" ? POLL_MS : false),
  });
}

export function useRequestSummary(materialId: string, onRequested: (g: Generation) => void) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ style, regenerate }: { style: Style; regenerate: boolean }) =>
      api.post<Generation>(`/materials/${materialId}/generations`, {
        kind: "summary",
        options: { style },
        regenerate,
      }),
    onSuccess: onRequested,
    // Also when it is refused: what is left is not what the page was showing.
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: USAGE_KEY });
    },
  });
}

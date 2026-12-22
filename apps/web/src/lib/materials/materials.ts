import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type Material = components["schemas"]["MaterialResponse"];
export type MaterialWithSections = components["schemas"]["MaterialDetailResponse"];

const LIST_KEY = ["materials"];
export const materialKey = (id: string) => ["material", id];
const detailPath = (id: string) => `/materials/${encodeURIComponent(id)}`;

export function useMaterials() {
  return useQuery({ queryKey: LIST_KEY, queryFn: () => api.get<Material[]>("/materials") });
}

export function useMaterial(id: string) {
  return useQuery({
    queryKey: materialKey(id),
    queryFn: () => api.get<MaterialWithSections>(detailPath(id)),
  });
}

export function useCreateMaterial(onCreated: (material: Material) => void) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (input: File | { title: string; text: string }) => {
      if (!(input instanceof File)) return api.post<Material>("/materials", input);
      const form = new FormData();
      form.append("file", input);
      return api.post<Material>("/materials", form);
    },
    onSuccess: (material) => {
      queryClient.invalidateQueries({ queryKey: LIST_KEY });
      onCreated(material);
    },
  });
}

export function useDeleteMaterial(id: string, onDeleted: () => void) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => api.delete(detailPath(id)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: LIST_KEY });
      onDeleted();
    },
  });
}

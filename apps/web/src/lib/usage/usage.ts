import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type Usage = components["schemas"]["UsageResponse"];

export const USAGE_KEY = ["usage"];

export function useUsage() {
  return useQuery({ queryKey: USAGE_KEY, queryFn: () => api.get<Usage>("/usage") });
}

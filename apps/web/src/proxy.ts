import createMiddleware from "next-intl/middleware";

import { routing } from "./i18n/routing";

export default createMiddleware(routing);

export const config = {
  // Skip the API rewrite (/backend), Next.js internals and files with an extension.
  matcher: "/((?!backend|_next|_vercel|.*\\..*).*)",
};

import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Keep client hydration reliable for the interactive city recap.
  // The installed app-shell configuration stalled client effects in both dev and production.
  cacheComponents: false,
  partialPrefetching: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;

import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Produces a minimal server bundle used by the Docker image.
  output: "standalone",
};

export default nextConfig;

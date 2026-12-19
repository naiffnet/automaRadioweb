/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: false,
  // Self-contained server bundle for the Docker image (apps/web/Dockerfile).
  output: 'standalone',
  images: {
    unoptimized: true,
  },
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreBuildErrors: true,
  },
}

export default nextConfig

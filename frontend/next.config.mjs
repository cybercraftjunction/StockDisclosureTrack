/** @type {import('next').NextConfig} */
const backendUrl =
  process.env.API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";

const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [
      {
        source: "/api/proxy/:path*",
        destination: `${backendUrl}/:path*`,
      },
    ];
  },
};

export default nextConfig;

const config = {
  devIndicators: false,
  allowedDevOrigins: ["127.0.0.1"],
  output: process.env.WIN_PACKAGE ? "standalone" : undefined,
  distDir: process.env.E2E ? ".next-e2e" : ".next",
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination:
          (process.env.API_ORIGIN || "http://127.0.0.1:8000") + "/api/:path*",
      },
    ];
  },
  experimental: { proxyClientMaxBodySize: "12mb", proxyTimeout: 120000 },
};
export default config;

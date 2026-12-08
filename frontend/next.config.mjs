export default {
  output: process.env.DOCKER_BUILD === "1" ? "standalone" : undefined,
  async rewrites() {
    if (process.env.DOCKER_BUILD === "1") return [];
    const api = process.env.API_ORIGIN || "http://127.0.0.1:8080";
    return [{ source: "/api/:path*", destination: api + "/api/:path*" }];
  },
};

if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(process.env.ARCHMENTOR_TEST_URL ?? "")) {
  throw new Error("Start the isolated test installation first");
}
module.exports = {
  testDir: "../apps/web/e2e",
  testMatch: ["compare.spec.ts", "account.spec.ts"],
  timeout: 60000,
  workers: 1,
  outputDir: "../tmp/installer/browser-results",
  use: {
    baseURL: process.env.ARCHMENTOR_TEST_URL,
    reducedMotion: "reduce",
    screenshot: "only-on-failure",
  },
};

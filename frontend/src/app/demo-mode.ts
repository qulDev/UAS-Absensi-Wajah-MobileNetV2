export function demoEnabled() {
  return process.env.APP_ENV !== "server" && process.env.REGISTRATION_DEMO === "1";
}
